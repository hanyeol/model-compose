from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from threading import Thread
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceTextGenerationModelActionConfig
from mindor.dsl.schema.action.impl.model.tasks.text_generation.impl.common import ResponseFormatType
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import LlamaCppModelTaskDriver, ComponentActionContext, ModelTaskDriver
from .common import TextGenerationTaskAction
import asyncio, codecs, json, re

if TYPE_CHECKING:
    from llama_cpp import Llama, LlamaGrammar
    from llama_cpp._internals import LlamaSampler
    from mindor.core.component.base import ComponentService

class BatchedSequenceStream:
    """Per-sequence async stream bridged from the batched decode worker thread.

    One ``_generate_batch`` streaming call drives a single decode loop for every
    (prompt, sequence) pair; each pair owns a stream and receives its own text chunks.
    Push/close run on the worker thread and are forwarded onto the caller's loop so
    asynchronous iteration can drain them with backpressure.

    The worker terminates each stream with ``close()``, or with ``fail(error)`` to raise
    ``error`` out of the iteration once the chunks pushed before it have been consumed.
    """
    _END = object()

    def __init__(self, loop: asyncio.AbstractEventLoop):
        # The queue is created inline because _generate_batch instantiates streams on the
        # loop thread; forwarding through run_coroutine_threadsafe from the same thread would
        # deadlock. Pushes from the decode worker thread go through run_coroutine_threadsafe.
        self._loop = loop
        self._queue: asyncio.Queue = asyncio.Queue()
        self._exhausted = False

    def __aiter__(self) -> AsyncIterator[str]:
        return self

    async def __anext__(self) -> str:
        if self._exhausted:
            raise StopAsyncIteration

        item = await self._queue.get()

        if item is self._END:
            self._exhausted = True

            raise StopAsyncIteration

        if isinstance(item, BaseException):
            self._exhausted = True

            raise item

        return item

    def push(self, chunk: str) -> None:
        asyncio.run_coroutine_threadsafe(self._queue.put(chunk), self._loop).result()

    def close(self) -> None:
        asyncio.run_coroutine_threadsafe(self._queue.put(self._END), self._loop).result()

    def fail(self, error: BaseException) -> None:
        asyncio.run_coroutine_threadsafe(self._queue.put(error), self._loop).result()

@dataclass
class SequenceState:
    """Mutable per-sequence state threaded through prefill → decode loop → emission."""
    seq_id: int
    prompt_index: int
    sequence_index: int
    prompt_tokens: List[int]
    sampler: LlamaSampler
    stream: Optional[BatchedSequenceStream] = None
    completion_tokens: List[int] = field(default_factory=list)
    completion_text: str = ""
    emitted_chars: int = 0
    decoder: Any = None
    batch_index: int = -1
    next_pos: int = 0
    done: bool = False

class LlamaCppTextGenerationTaskAction(TextGenerationTaskAction):
    config: HuggingfaceTextGenerationModelActionConfig
    driver: LlamaCppTextGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceTextGenerationModelActionConfig,
        driver: LlamaCppTextGenerationTaskDriver,
        model: Llama
    ):
        super().__init__(owner, config, driver)

        self.model: Llama = model

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        num_return_sequences = await context.render_variable(self.config.num_return_sequences)
        stop_sequences       = await context.render_variable(self.config.stop_sequences)
        do_sample            = await context.render_variable(self.config.params.do_sample)
        temperature          = await context.render_variable(self.config.params.temperature) if do_sample else None
        top_k                = await context.render_variable(self.config.params.top_k) if do_sample else None
        top_p                = await context.render_variable(self.config.params.top_p) if do_sample else None
        min_p                = await context.render_variable(self.config.params.min_p) if do_sample else None
        response_format      = await context.render_variable(self.config.response_format)

        if params["max_input_length"] is not None:
            logging.warning("llama.cpp backend does not support max_input_length; ignoring configured value %r.", params["max_input_length"])

        if params["min_output_length"] and params["min_output_length"] > 1:
            logging.warning("llama.cpp backend does not support min_output_length; ignoring configured value %r.", params["min_output_length"])

        generation_params: Dict[str, Any] = {
            "max_tokens": params["max_output_length"],
        }

        if do_sample:
            if temperature is not None:
                generation_params["temperature"] = temperature

            if top_k is not None:
                generation_params["top_k"] = top_k

            if top_p is not None:
                generation_params["top_p"] = top_p

            if min_p is not None:
                generation_params["min_p"] = min_p
        else:
            generation_params["temperature"] = 0.0

        if stop_sequences:
            generation_params["stop"] = stop_sequences if isinstance(stop_sequences, list) else [stop_sequences]

        params.update({
            "num_return_sequences": num_return_sequences,
            "response_format":      response_format,
            "generation":           generation_params,
        })

        return params

    async def _generate_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[List[str]], List[List[AsyncIterator[str]]]]:
        num_return_sequences = params["num_return_sequences"] or 1
        generation_params = params["generation"]
        response_format = params["response_format"]
        grammar: Optional[LlamaGrammar] = None

        # Grammar compilation (LlamaGrammar.from_json_schema / from_string) is CPU-bound,
        # so build once off the event loop and reuse across every sequence in this batch.
        if response_format["type"] != ResponseFormatType.TEXT:
            grammar = await self._run_in_executor(self._build_grammar, response_format)

        if streaming:
            loop = asyncio.get_running_loop()
            streams: List[List[BatchedSequenceStream]] = [
                [ BatchedSequenceStream(loop) for _ in range(num_return_sequences) ]
                for _ in texts
            ]

            def _run() -> None:
                try:
                    self._generate_sequences(
                        texts,
                        num_return_sequences,
                        generation_params,
                        grammar,
                        params.get("grammar_triggers"),
                        streams,
                        cancellation_token,
                    )
                except BaseException as e:
                    logging.exception("llamacpp batched decode worker failed")

                    for streams_ in streams:
                        for stream in streams_:
                            stream.fail(e)
                else:
                    for streams_ in streams:
                        for stream in streams_:
                            stream.close()

            Thread(target=_run, daemon=True).start()

            return streams

        def _generate() -> List[List[str]]:
            return self._generate_sequences(
                texts,
                num_return_sequences,
                generation_params,
                grammar,
                params.get("grammar_triggers"),
                None,
                cancellation_token,
            )

        return await self._run_in_executor(_generate)

    def _generate_sequences(
        self,
        texts: List[str],
        num_return_sequences: int,
        generation_params: Dict[str, Any],
        grammar: Optional[LlamaGrammar],
        grammar_triggers: Optional[List[Dict[str, Any]]],
        streams: Optional[List[List[BatchedSequenceStream]]],
        cancellation_token: Optional[CancellationToken],
    ) -> List[List[str]]:
        import llama_cpp
        from llama_cpp._internals import LlamaBatch

        max_tokens = generation_params.get("max_tokens")
        stop_sequences: List[str] = list(generation_params.get("stop") or [])
        max_stop_prefix = max((len(stop) for stop in stop_sequences), default=0)
        add_bos = self.model._model.add_bos_token()

        states: List[SequenceState] = []

        for prompt_index, text in enumerate(texts):
            prompt_tokens = self.model.tokenize(text.encode("utf-8"), add_bos=add_bos, special=True)

            for sequence_index in range(num_return_sequences):
                # Seeds must differ across siblings so num_return_sequences>1 produces distinct
                # samples from the same prompt; the sampler itself owns the RNG state.
                seed = ((prompt_index * num_return_sequences) + sequence_index + 1) & 0xFFFFFFFF
                states.append(SequenceState(
                    seq_id=len(states),
                    prompt_index=prompt_index,
                    sequence_index=sequence_index,
                    prompt_tokens=prompt_tokens,
                    sampler=self._build_sampler(generation_params, grammar, grammar_triggers, seed),
                    stream=streams[prompt_index][sequence_index] if streams is not None else None,
                    decoder=codecs.getincrementaldecoder("utf-8")(errors="replace"),
                ))

        for state in states:
            self.model._ctx.kv_cache_seq_rm(state.seq_id, -1, -1)

        prefill_capacity = sum(len(state.prompt_tokens) for state in states)
        batch_capacity = max(prefill_capacity, len(states), 1)
        batch = LlamaBatch(n_tokens=batch_capacity, embd=0, n_seq_max=1, verbose=False)

        try:
            for state in states:
                batch.add_sequence(state.prompt_tokens, state.seq_id, logits_all=False)

                # add_sequence flags the last token of each sequence as the sampling point.
                state.batch_index = batch.batch.n_tokens - 1
                state.next_pos = len(state.prompt_tokens)

            if batch.batch.n_tokens > 0:
                self.model._ctx.decode(batch)

            while True:
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                active = [ state for state in states if not state.done ]

                if not active:
                    break

                for state in active:
                    next_token = state.sampler.sample(self.model._ctx, state.batch_index)
                    state.sampler.accept(next_token)

                    if llama_cpp.llama_vocab_is_eog(self.model._model.vocab, next_token):
                        state.done = True
                        self._finalize_completion(state)

                        continue

                    state.completion_tokens.append(next_token)
                    piece = self.model.detokenize(
                        [ next_token ],
                        prev_tokens=state.prompt_tokens + state.completion_tokens[:-1],
                    )
                    state.completion_text += state.decoder.decode(piece, final=False)

                    hit = self._earliest_stop_index(state.completion_text, stop_sequences)

                    if hit >= 0:
                        if state.stream is not None and hit > state.emitted_chars:
                            state.stream.push(state.completion_text[state.emitted_chars:hit])
                            state.emitted_chars = hit

                        state.completion_text = state.completion_text[:hit]
                        state.done = True

                        continue

                    if max_tokens is not None and len(state.completion_tokens) >= max_tokens:
                        state.done = True
                        self._finalize_completion(state)

                        continue

                    if state.stream is not None:
                        safe_end = max(state.emitted_chars, len(state.completion_text) - max(0, max_stop_prefix - 1))

                        if safe_end > state.emitted_chars:
                            state.stream.push(state.completion_text[state.emitted_chars:safe_end])
                            state.emitted_chars = safe_end

                batch.reset()

                for state in states:
                    if state.done:
                        continue

                    self._append_decode_token(
                        batch,
                        state.completion_tokens[-1],
                        state.seq_id,
                        state.next_pos,
                    )
                    state.batch_index = batch.batch.n_tokens - 1
                    state.next_pos += 1

                if batch.batch.n_tokens == 0:
                    break

                self.model._ctx.decode(batch)
        finally:
            batch.close()

            for state in states:
                self.model._ctx.kv_cache_seq_rm(state.seq_id, -1, -1)

            # Decoding wrote seq 0 KV at absolute positions chosen here, bypassing
            # Llama.eval. Llama still tracks _n_tokens / _input_ids from any prior
            # high-level call; leaving that view stale would make a subsequent
            # create_completion / generate skip tokens it thinks are cached but
            # whose KV we overwrote. Drop the Python-side view so mixed callers
            # start clean.
            self.model.reset()

        results: List[List[str]] = [ [ "" ] * num_return_sequences for _ in texts ]

        for state in states:
            results[state.prompt_index][state.sequence_index] = state.completion_text

        return results

    def _build_sampler(
        self,
        generation_params: Dict[str, Any],
        grammar: Optional[LlamaGrammar],
        grammar_triggers: Optional[List[Dict[str, Any]]],
        seed: int,
    ) -> LlamaSampler:
        from llama_cpp._internals import LlamaSampler

        sampler = LlamaSampler()
        sampler.add_penalties(
            penalty_last_n=self.model.last_n_tokens_size,
            penalty_repeat=1.0,
            penalty_freq=0.0,
            penalty_present=0.0,
        )

        if grammar is not None:
            if grammar_triggers:
                patterns, tokens = self._unpack_grammar_triggers(grammar_triggers)
                sampler.add_grammar_lazy_patterns(self.model._model, grammar, patterns, tokens)
            else:
                sampler.add_grammar(self.model._model, grammar)

        temperature = generation_params.get("temperature")

        if temperature is not None and temperature <= 0.0:
            sampler.add_greedy()

            return sampler

        top_k = generation_params.get("top_k")

        if top_k is not None:
            sampler.add_top_k(top_k)

        top_p = generation_params.get("top_p")

        if top_p is not None:
            sampler.add_top_p(top_p, 1)

        min_p = generation_params.get("min_p")

        if min_p is not None:
            sampler.add_min_p(min_p, 1)

        if temperature is not None:
            sampler.add_temp(temperature)

        sampler.add_dist(seed)

        return sampler

    def _build_grammar(self, response_format: Dict[str, Any]) -> LlamaGrammar:
        from llama_cpp import LlamaGrammar

        if response_format["type"] == ResponseFormatType.JSON_OBJECT:
            return LlamaGrammar.from_json_schema(json.dumps({ "type": "object" }))

        if response_format["type"] == ResponseFormatType.JSON_SCHEMA:
            return LlamaGrammar.from_json_schema(json.dumps(response_format["schema"]))

        if response_format["type"] == ResponseFormatType.GRAMMAR:
            return LlamaGrammar.from_string(response_format["grammar"])

        raise ValueError(f"Unsupported response_format type: {response_format['type']}")

    def _finalize_completion(self, state: SequenceState) -> None:
        tail = state.decoder.decode(b"", final=True)

        if tail:
            state.completion_text += tail

        if state.stream is not None and state.emitted_chars < len(state.completion_text):
            state.stream.push(state.completion_text[state.emitted_chars:])
            state.emitted_chars = len(state.completion_text)

    @staticmethod
    def _append_decode_token(batch: Any, token: int, seq_id: int, pos: int) -> None:
        # LlamaBatch.add_sequence always starts pos at 0, so single-token decode-step appends
        # with an absolute position must write the batch slots by hand.
        index = batch.batch.n_tokens
        batch.batch.token[index] = token
        batch.batch.pos[index] = pos
        batch.batch.seq_id[index][0] = seq_id
        batch.batch.n_seq_id[index] = 1
        batch.batch.logits[index] = True
        batch.batch.n_tokens = index + 1

    @staticmethod
    def _earliest_stop_index(text: str, stop_sequences: List[str]) -> int:
        earliest = -1

        for stop in stop_sequences:
            hit = text.find(stop)

            if hit < 0:
                continue

            if earliest < 0 or hit < earliest:
                earliest = hit

        return earliest

    @staticmethod
    def _unpack_grammar_triggers(grammar_triggers: List[Dict[str, Any]]) -> tuple[List[str], List[int]]:
        patterns: List[str] = []
        tokens: List[int] = []

        for trigger in grammar_triggers:
            kind = trigger.get("type")

            if kind == "word":
                patterns.append(re.escape(trigger["word"]))

                continue

            if kind == "pattern":
                patterns.append(trigger["pattern"])

                continue

            if kind == "token":
                tokens.append(int(trigger["token"]))

                continue

            raise ValueError(f"Unsupported grammar trigger type: {kind!r}")

        return patterns, tokens

@register_model_task_driver(ModelTaskType.TEXT_GENERATION, ModelDriverType.LLAMACPP)
class LlamaCppTextGenerationTaskDriver(LlamaCppModelTaskDriver):
    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await LlamaCppTextGenerationTaskAction(
            self.owner,
            action,
            self,
            self.model
        ).run(context)

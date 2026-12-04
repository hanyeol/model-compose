from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Iterator, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceTextGenerationModelActionConfig
from mindor.dsl.schema.action.impl.model.tasks.text_generation.impl.common import ResponseFormatType
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.streamer import SyncGeneratorStreamer
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import LlamaCppModelTaskDriver, ComponentActionContext
from .common import TextGenerationTaskAction
import asyncio, json

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from llama_cpp import Llama, LlamaGrammar

class LlamaCppTextGenerationTaskAction(TextGenerationTaskAction):
    config: HuggingfaceTextGenerationModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceTextGenerationModelActionConfig,
        model: Llama,
    ):
        super().__init__(owner, config)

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
        # llama.cpp has no native `n`; get num_return_sequences by looping.
        num_return_sequences = params["num_return_sequences"] or 1

        # Grammar compilation (LlamaGrammar.from_json_schema / from_string) is CPU-bound and
        # would block the event loop if run in _resolve_params. Build it once here, off the
        # loop, and reuse it across all (prompt, sequence) pairs in this batch.
        generation_params = params["generation"]
        response_format = params["response_format"]

        if response_format is not None and response_format.type != ResponseFormatType.TEXT:
            grammar = await self._run_in_executor(self._build_grammar, response_format)
            generation_params = { **generation_params, "grammar": grammar }

            if "grammar_triggers" in params:
                generation_params["grammar_triggers"] = params["grammar_triggers"]
                generation_params["grammar_lazy"] = True

        if streaming:
            loop = asyncio.get_running_loop()
            return [
                [
                    SyncGeneratorStreamer(self._stream_text(prompt, generation_params, cancellation_token), loop)
                    for _ in range(num_return_sequences)
                ]
                for prompt in texts
            ]

        def _generate() -> List[List[str]]:
            return [
                [
                    self._generate_text(prompt, generation_params, cancellation_token)
                    for _ in range(num_return_sequences)
                ]
                for prompt in texts
            ]

        return await self._run_in_executor(_generate)

    def _generate_text(
        self,
        prompt: str,
        generation_params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> str:
        if cancellation_token is not None:
            chunks: List[str] = []

            for token in self._stream_text(prompt, generation_params, cancellation_token):
                chunks.append(token)

            return "".join(chunks)

        return self.model(prompt, stream=False, **generation_params)["choices"][0]["text"]

    def _stream_text(
        self,
        prompt: str,
        generation_params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Iterator[str]:
        for chunk in self.model(prompt, stream=True, **generation_params):
            if cancellation_token is not None and cancellation_token.is_cancelled():
                break

            text = chunk["choices"][0].get("text", "")

            if text:
                yield text

    def _build_grammar(self, response_format: Any) -> LlamaGrammar:
        from llama_cpp import LlamaGrammar

        if response_format.type == ResponseFormatType.JSON_OBJECT:
            return LlamaGrammar.from_json_schema(json.dumps({ "type": "object" }))

        if response_format.type == ResponseFormatType.JSON_SCHEMA:
            return LlamaGrammar.from_json_schema(json.dumps(response_format.schema_))

        if response_format.type == ResponseFormatType.GRAMMAR:
            return LlamaGrammar.from_string(response_format.grammar)

        raise ValueError(f"Unsupported response_format type: {response_format.type}")

@register_model_task_driver(ModelTaskType.TEXT_GENERATION, ModelDriverType.LLAMACPP)
class LlamaCppTextGenerationTaskDriver(LlamaCppModelTaskDriver):
    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await LlamaCppTextGenerationTaskAction(
            self.owner,
            action,
            self.model
        ).run(context)

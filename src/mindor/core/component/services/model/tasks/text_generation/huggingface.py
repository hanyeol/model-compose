from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Tuple, Union, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceTextGenerationModelActionConfig
from mindor.dsl.schema.action.impl.model.tasks.text_generation.impl.common import ResponseFormatType
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.streamer import SyncGeneratorStreamer
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext, ModelTaskDriver
from ...base.huggingface.language import HuggingfaceLanguageModelTaskDriver
from ...base.huggingface.streamer import BatchTextIteratorStreamer
from ...base.huggingface.cancellation import create_cancellation_criteria
from .common import TextGenerationTaskAction
from threading import Thread
import asyncio

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, PreTrainedTokenizer, GenerationMixin, StoppingCriteriaList
    from torch import Tensor
    import torch

class HuggingfaceTextGenerationTaskAction(TextGenerationTaskAction):
    config: HuggingfaceTextGenerationModelActionConfig
    driver: HuggingfaceTextGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceTextGenerationModelActionConfig,
        driver: HuggingfaceTextGenerationTaskDriver,
        model: PreTrainedModel,
        tokenizer: PreTrainedTokenizer,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: Union[PreTrainedModel, GenerationMixin] = model
        self.tokenizer: PreTrainedTokenizer = tokenizer
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        num_return_sequences = await context.render_variable(self.config.num_return_sequences)
        stop_sequences       = await context.render_variable(self.config.stop_sequences)
        do_sample            = await context.render_variable(self.config.params.do_sample)
        temperature          = await context.render_variable(self.config.params.temperature) if do_sample else None
        top_k                = await context.render_variable(self.config.params.top_k) if do_sample else None
        top_p                = await context.render_variable(self.config.params.top_p) if do_sample else None
        min_p                = await context.render_variable(self.config.params.min_p) if do_sample else None
        num_beams            = await context.render_variable(self.config.params.num_beams)
        length_penalty       = await context.render_variable(self.config.params.length_penalty) if num_beams > 1 else None
        early_stopping       = await context.render_variable(self.config.params.early_stopping) if num_beams > 1 else False
        response_format      = await context.render_variable(self.config.response_format)

        tokenizer_params: Dict[str, Any] = {
            "return_tensors": "pt",
            "padding": True,
            "truncation": False,
        }

        if params["max_input_length"] is not None:
            tokenizer_params["max_length"] = params["max_input_length"]
            tokenizer_params["truncation"] = True

        generation_params: Dict[str, Any] = {
            "min_length": params["min_output_length"],
            "num_return_sequences": num_return_sequences,
            "do_sample": do_sample,
            "num_beams": num_beams,
        }

        if params["max_output_length"] is not None:
            generation_params["max_new_tokens"] = params["max_output_length"]

        for token in [ "pad_token_id", "eos_token_id", "bos_token_id" ]:
            token_id = getattr(self.tokenizer, token, None)

            if token_id is not None:
                generation_params[token] = token_id

        if do_sample:
            if temperature is not None:
                generation_params["temperature"] = temperature

            if top_k is not None:
                generation_params["top_k"] = top_k

            if top_p is not None:
                generation_params["top_p"] = top_p

            if min_p is not None:
                generation_params["min_p"] = min_p

        if num_beams > 1:
            if length_penalty is not None:
                generation_params["length_penalty"] = length_penalty

            generation_params["early_stopping"] = early_stopping

        params.update({
            "num_return_sequences": num_return_sequences,
            "stop_sequences":       stop_sequences,
            "tokenizer":            tokenizer_params,
            "generation":           generation_params,
            "response_format":      response_format,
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

        def _generate() -> Union[List[List[str]], List[Any]]:
            from transformers import GenerationConfig
            import torch

            inputs: Dict[str, Tensor] = self.tokenizer(texts, **params["tokenizer"])
            inputs = { key: value.to(self.device) for key, value in inputs.items() }

            stopping_criteria = self._build_stopping_criteria(params["stop_sequences"], cancellation_token)
            response_format = params["response_format"]

            if response_format["type"] != ResponseFormatType.TEXT:
                logits_processor = self._build_logits_processor(response_format, params.get("grammar_trigger"))
            else:
                logits_processor = None

            if streaming:
                # generate() flattens (prompt, sequence) into the batch dim, so
                # allocate one streamer per (prompt, sequence) pair.
                streamer = BatchTextIteratorStreamer(
                    self.tokenizer,
                    batch_size=len(texts) * num_return_sequences,
                    skip_prompt=True,
                    skip_special_tokens=True,
                )

                def _run():
                    try:
                        with torch.inference_mode():
                            self.model.generate(
                                **inputs,
                                generation_config=GenerationConfig(**params["generation"]),
                                stopping_criteria=stopping_criteria,
                                logits_processor=logits_processor,
                                streamer=streamer,
                            )
                    except BaseException as e:
                        logging.error("Streaming generation failed: %s", e, exc_info=e)
                        streamer.fail(e)
                    else:
                        streamer.end()

                Thread(target=_run, daemon=True).start()

                return [
                    [
                        streamer[index * num_return_sequences + sequence]
                        for sequence in range(num_return_sequences)
                    ]
                    for index in range(len(texts))
                ]

            with torch.inference_mode():
                outputs = self.model.generate(
                    **inputs,
                    generation_config=GenerationConfig(**params["generation"]),
                    stopping_criteria=stopping_criteria,
                    logits_processor=logits_processor,
                )

            outputs = outputs[:, inputs["input_ids"].shape[1]:]
            outputs = self.tokenizer.batch_decode(outputs, skip_special_tokens=True)

            return [
                [
                    outputs[index * num_return_sequences + sequence]
                    for sequence in range(num_return_sequences)
                ]
                for index in range(len(texts))
            ]

        results = await self._run_in_executor(_generate)

        if streaming:
            loop = asyncio.get_running_loop()
            return [
                [ SyncGeneratorStreamer(streamer, loop) for streamer in sequences ]
                for sequences in results
            ]

        return results

    def _build_stopping_criteria(
        self,
        stop_sequences: Optional[List[str]],
        cancellation_token: Optional[CancellationToken]
    ) -> Optional[StoppingCriteriaList]:
        from transformers import StopStringCriteria, StoppingCriteriaList

        criteria = []

        if stop_sequences:
            criteria.append(StopStringCriteria(self.tokenizer, stop_sequences))

        if cancellation_token:
            criteria.append(create_cancellation_criteria(cancellation_token))

        return StoppingCriteriaList(criteria) if criteria else None

    def _build_logits_processor(self, response_format: Dict[str, Any], grammar_trigger: Optional[str]) -> Any:
        from transformers import LogitsProcessorList
        import xgrammar as xgr

        compiler = xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(self.tokenizer))

        if grammar_trigger is not None:
            grammar = compiler.compile_structural_tag(self._build_structural_tag(response_format, grammar_trigger))
        elif response_format["type"] == ResponseFormatType.JSON_OBJECT:
            grammar = compiler.compile_builtin_json_grammar()
        elif response_format["type"] == ResponseFormatType.JSON_SCHEMA:
            grammar = compiler.compile_json_schema(response_format["schema"])
        elif response_format["type"] == ResponseFormatType.GRAMMAR:
            grammar = compiler.compile_grammar(response_format["grammar"])
        else:
            raise ValueError(f"Unsupported response_format type: {response_format['type']}")

        return LogitsProcessorList([ xgr.contrib.hf.LogitsProcessor(grammar) ])

    def _build_structural_tag(self, response_format: Dict[str, Any], grammar_trigger: str) -> Dict[str, Any]:
        if response_format["type"] == ResponseFormatType.JSON_OBJECT:
            response_element: Dict[str, Any] = { "type": "json_schema", "json_schema": {} }
        elif response_format["type"] == ResponseFormatType.JSON_SCHEMA:
            response_element = { "type": "json_schema", "json_schema": response_format["schema"] }
        elif response_format["type"] == ResponseFormatType.GRAMMAR:
            response_element = { "type": "grammar", "grammar": response_format["grammar"] }
        else:
            raise ValueError(f"Unsupported response_format type: {response_format['type']}")

        return {
            "type": "structural_tag",
            "format": {
                "type": "sequence",
                "elements": [
                    { "type": "tag", "begin": "", "content": { "type": "any_text" }, "end": grammar_trigger },
                    response_element,
                ],
            },
        }

@register_model_task_driver(ModelTaskType.TEXT_GENERATION, ModelDriverType.HUGGINGFACE)
class HuggingfaceTextGenerationTaskDriver(HuggingfaceLanguageModelTaskDriver):
    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            "xgrammar>=0.2.7",
        ]

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import AutoModelForCausalLM
        return AutoModelForCausalLM

    def _get_tokenizer_class(self) -> Type[PreTrainedTokenizer]:
        from transformers import AutoTokenizer
        return AutoTokenizer

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceTextGenerationTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.tokenizer,
            self.device
        ).run(context)

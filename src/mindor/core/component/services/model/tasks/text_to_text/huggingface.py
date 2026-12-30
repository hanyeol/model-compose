from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.action import ModelActionConfig, TextToTextModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.streamer import SyncGeneratorStreamer
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext, ModelTaskDriver
from ...base.huggingface.language import HuggingfaceLanguageModelTaskDriver
from ...base.huggingface.streamer import BatchTextIteratorStreamer
from .common import TextToTextTaskAction
from threading import Thread
import asyncio

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, PreTrainedTokenizer, GenerationMixin
    from torch import Tensor
    import torch

class HuggingfaceTextToTextTaskAction(TextToTextTaskAction):
    config: TextToTextModelActionConfig
    driver: HuggingfaceTextToTextTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TextToTextModelActionConfig,
        driver: HuggingfaceTextToTextTaskDriver,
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

        min_output_length = await context.render_variable(self.config.min_output_length)
        num_beams         = await context.render_variable(self.config.params.num_beams)
        length_penalty    = await context.render_variable(self.config.params.length_penalty) if num_beams > 1 else None
        early_stopping    = await context.render_variable(self.config.params.early_stopping) if num_beams > 1 else False
        forced_bos_token  = await context.render_variable(self.config.params.forced_bos_token)

        tokenizer_params: Dict[str, Any] = {
            "return_tensors": "pt",
            "padding": True,
            "truncation": False,
        }

        if params["max_input_length"] is not None:
            tokenizer_params["max_length"] = params["max_input_length"]
            tokenizer_params["truncation"] = True

        generation_params: Dict[str, Any] = {
            "min_length": min_output_length,
            "num_return_sequences": params["num_return_sequences"],
            "do_sample": params["do_sample"],
            "num_beams": num_beams,
        }

        if params["max_output_length"] is not None:
            generation_params["max_new_tokens"] = params["max_output_length"]

        for token in [ "pad_token_id", "eos_token_id", "bos_token_id" ]:
            token_id = getattr(self.tokenizer, token, None)
            if token_id is not None:
                generation_params[token] = token_id

        if params["do_sample"]:
            if params["temperature"] is not None:
                generation_params["temperature"] = params["temperature"]

            if params["top_k"] is not None:
                generation_params["top_k"] = params["top_k"]

            if params["top_p"] is not None:
                generation_params["top_p"] = params["top_p"]

        if num_beams > 1:
            if length_penalty is not None:
                generation_params["length_penalty"] = length_penalty
            generation_params["early_stopping"] = early_stopping

        if forced_bos_token is not None:
            token_id = self.tokenizer.convert_tokens_to_ids(forced_bos_token)

            if token_id is None or token_id == self.tokenizer.unk_token_id:
                raise ValueError(f"`forced_bos_token` {forced_bos_token!r} is not a known token in this model's tokenizer.")

            generation_params["forced_bos_token_id"] = token_id

        params["tokenizer"] = tokenizer_params
        params["generation"] = generation_params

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
            from transformers import StopStringCriteria, GenerationConfig
            import torch

            stopping_criteria = [ StopStringCriteria(self.tokenizer, params["stop_sequences"]) ] if params["stop_sequences"] else None

            inputs: Dict[str, Tensor] = self.tokenizer(texts, **params["tokenizer"])
            inputs = { key: value.to(self.device) for key, value in inputs.items() }

            if streaming:
                # generate() flattens (input, sequence) into the batch dim, so
                # allocate one streamer per (input, sequence) pair.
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
                )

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

@register_model_task_driver(ModelTaskType.TEXT_TO_TEXT, ModelDriverType.HUGGINGFACE)
class HuggingfaceTextToTextTaskDriver(HuggingfaceLanguageModelTaskDriver):
    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import AutoModelForSeq2SeqLM
        return AutoModelForSeq2SeqLM

    def _get_tokenizer_class(self) -> Type[PreTrainedTokenizer]:
        from transformers import AutoTokenizer
        return AutoTokenizer

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceTextToTextTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.tokenizer,
            self.device
        ).run(context)

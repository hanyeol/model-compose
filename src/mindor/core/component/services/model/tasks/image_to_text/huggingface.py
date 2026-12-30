from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Optional, Dict, List, Protocol, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import HuggingfaceImageToTextModelArchitecture
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceImageToTextModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.streamer import SyncGeneratorStreamer
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext, ModelTaskDriver
from ...base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from ...base.huggingface.streamer import BatchTextIteratorStreamer
from ...utils.device import move_tensors_to_device
from ...base.huggingface.cancellation import create_cancellation_criteria
from .common import ImageToTextTaskAction
from PIL import Image as PILImage
from threading import Thread
import asyncio

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, PreTrainedTokenizer, ProcessorMixin, GenerationMixin, StoppingCriteriaList
    from torch import Tensor
    import torch

class WithTokenizer(Protocol):
    tokenizer: PreTrainedTokenizer

class HuggingfaceImageToTextTaskAction(ImageToTextTaskAction):
    config: HuggingfaceImageToTextModelActionConfig
    driver: HuggingfaceImageToTextTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceImageToTextModelActionConfig,
        driver: HuggingfaceImageToTextTaskDriver,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: Union[PreTrainedModel, GenerationMixin] = model
        self.processor: Union[ProcessorMixin, WithTokenizer] = processor
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        max_input_length     = await context.render_variable(self.config.max_input_length)
        max_output_length    = await context.render_variable(self.config.max_output_length)
        num_return_sequences = await context.render_variable(self.config.num_return_sequences)
        do_sample            = await context.render_variable(self.config.params.do_sample)
        temperature          = await context.render_variable(self.config.params.temperature) if do_sample else None
        top_k                = await context.render_variable(self.config.params.top_k) if do_sample else None
        top_p                = await context.render_variable(self.config.params.top_p) if do_sample else None
        stop_sequences       = await context.render_variable(self.config.stop_sequences)

        processor_params: Dict[str, Any] = await self._resolve_processor_params()

        if max_input_length is not None:
            processor_params["max_length"] = max_input_length
            processor_params["truncation"] = True

        generation_params: Dict[str, Any] = await self._resolve_generation_params(context)
        generation_params["num_return_sequences"] = num_return_sequences
        generation_params["do_sample"] = do_sample

        if max_output_length is not None:
            generation_params["max_new_tokens"] = max_output_length

        if do_sample:
            if temperature is not None:
                generation_params["temperature"] = temperature

            if top_k is not None:
                generation_params["top_k"] = top_k

            if top_p is not None:
                generation_params["top_p"] = top_p

        params.update({
            "num_return_sequences": num_return_sequences,
            "stop_sequences":       stop_sequences,
            "processor":            processor_params,
            "generation":           generation_params,
        })

        return params

    async def _resolve_processor_params(self) -> Dict[str, Any]:
        return {
            "return_tensors": "pt",
            "padding": True,
            "truncation": False,
        }

    async def _resolve_generation_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        min_output_length = await context.render_variable(self.config.min_output_length)
        num_beams         = await context.render_variable(self.config.params.num_beams)
        length_penalty    = await context.render_variable(self.config.params.length_penalty) if num_beams > 1 else None
        early_stopping    = await context.render_variable(self.config.params.early_stopping) if num_beams > 1 else False

        params: Dict[str, Any] = {
            "min_length": min_output_length,
            "num_beams": num_beams,
            "pad_token_id": getattr(self.processor.tokenizer, "pad_token_id", None),
            "eos_token_id": getattr(self.processor.tokenizer, "eos_token_id", None),
        }

        if num_beams > 1:
            if length_penalty is not None:
                params["length_penalty"] = length_penalty

            params["early_stopping"] = early_stopping

        return params

    async def _generate_batch(
        self,
        images: List[PILImage.Image],
        prompts: Optional[List[str]],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[List[str]], List[List[AsyncIterator[str]]]]:
        num_return_sequences = params["num_return_sequences"] or 1

        def _generate() -> Union[List[List[str]], List[Any]]:
            from transformers import GenerationConfig
            import torch

            inputs: Dict[str, Tensor] = self.processor(images=images, text=prompts, **params["processor"])
            inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

            stopping_criteria = self._build_stopping_criteria(params["stop_sequences"], cancellation_token)

            if streaming:
                # generate() flattens (image, sequence) into the batch dim, so
                # allocate one streamer per (image, sequence) pair.
                streamer = BatchTextIteratorStreamer(
                    self.processor.tokenizer,
                    batch_size=len(images) * num_return_sequences,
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
                    for index in range(len(images))
                ]

            with torch.inference_mode():
                outputs = self.model.generate(
                    **inputs,
                    generation_config=GenerationConfig(**params["generation"]),
                    stopping_criteria=stopping_criteria,
                )

            outputs = self.processor.tokenizer.batch_decode(outputs, skip_special_tokens=True)

            return [
                [
                    outputs[index * num_return_sequences + sequence]
                    for sequence in range(num_return_sequences)
                ]
                for index in range(len(images))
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
            criteria.append(StopStringCriteria(self.processor.tokenizer, stop_sequences))
    
        if cancellation_token:
            criteria.append(create_cancellation_criteria(cancellation_token))

        return StoppingCriteriaList(criteria) if criteria else None

@register_model_task_driver(ModelTaskType.IMAGE_TO_TEXT, ModelDriverType.HUGGINGFACE)
class HuggingfaceImageToTextTaskDriver(HuggingfaceMultimodalModelTaskDriver):
    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.AUTO:
            from transformers import AutoModelForVision2Seq
            return AutoModelForVision2Seq

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.BLIP:
            from transformers import BlipForConditionalGeneration
            return BlipForConditionalGeneration

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.BLIP2:
            from transformers import Blip2ForConditionalGeneration
            return Blip2ForConditionalGeneration

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.GIT:
            from transformers import GitForCausalLM
            return GitForCausalLM

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.PIX2STRUCT:
            from transformers import Pix2StructForConditionalGeneration
            return Pix2StructForConditionalGeneration

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.DONUT:
            from transformers import VisionEncoderDecoderModel # Donut uses this
            return VisionEncoderDecoderModel

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.KOSMOS2:
            from transformers import Kosmos2ForConditionalGeneration
            return Kosmos2ForConditionalGeneration

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.AUTO:
            from transformers import AutoProcessor
            return AutoProcessor

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.BLIP:
            from transformers import BlipProcessor
            return BlipProcessor

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.BLIP2:
            from transformers import Blip2Processor
            return Blip2Processor

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.GIT:
            from transformers import GitProcessor
            return GitProcessor

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.PIX2STRUCT:
            from transformers import Pix2StructProcessor
            return Pix2StructProcessor

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.DONUT:
            from transformers import DonutProcessor
            return DonutProcessor

        if self.config.architecture == HuggingfaceImageToTextModelArchitecture.KOSMOS2:
            from transformers import Kosmos2Processor
            return Kosmos2Processor

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceImageToTextTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Optional, Dict, List, Protocol, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import HuggingfaceImageTextToTextModelArchitecture
from mindor.dsl.schema.action import ModelActionConfig, ImageTextToTextModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.variable.image import ImageArrayValue, collect_images
from mindor.core.foundation.package.installer import remove_requirement
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.utils.streamer import SyncGeneratorStreamer
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext
from ...base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from ...base.huggingface.streamer import BatchTextIteratorStreamer
from ...utils.device import move_tensors_to_device
from ...base.huggingface.cancellation import create_cancellation_criteria
from .common import ImageTextToTextTaskAction
from threading import Thread
import asyncio

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, PreTrainedTokenizer, ProcessorMixin, GenerationMixin, StoppingCriteriaList
    from torch import Tensor
    import torch

class WithTokenizer(Protocol):
    tokenizer: PreTrainedTokenizer

class HuggingfaceImageTextToTextTaskAction(ImageTextToTextTaskAction):
    config: ImageTextToTextModelActionConfig
    driver: HuggingfaceImageTextToTextTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: ImageTextToTextModelActionConfig,
        driver: HuggingfaceImageTextToTextTaskDriver,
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

        processor_params: Dict[str, Any] = await self._resolve_processor_params()

        if params["max_input_length"] is not None:
            processor_params["max_length"] = params["max_input_length"]
            processor_params["truncation"] = True

        generation_params: Dict[str, Any] = await self._resolve_generation_params(context)

        generation_params["num_return_sequences"] = params["num_return_sequences"]
        generation_params["do_sample"] = params["do_sample"]

        if params["max_output_length"] is not None:
            generation_params["max_new_tokens"] = params["max_output_length"]

        if params["do_sample"]:
            if params["temperature"] is not None:
                generation_params["temperature"] = params["temperature"]

            if params["top_k"] is not None:
                generation_params["top_k"] = params["top_k"]

            if params["top_p"] is not None:
                generation_params["top_p"] = params["top_p"]

        params["processor"]  = processor_params
        params["generation"] = generation_params

        return params

    async def _resolve_processor_params(self) -> Dict[str, Any]:
        return {
            "return_tensors": "pt",
            "padding": True,
            "truncation": False,
        }

    async def _resolve_generation_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        min_output_length    = await context.render_variable(self.config.min_output_length)
        num_beams            = await context.render_variable(self.config.params.num_beams)
        length_penalty       = await context.render_variable(self.config.params.length_penalty) if num_beams > 1 else None
        early_stopping       = await context.render_variable(self.config.params.early_stopping) if num_beams > 1 else False
        repetition_penalty   = await context.render_variable(self.config.params.repetition_penalty)
        no_repeat_ngram_size = await context.render_variable(self.config.params.no_repeat_ngram_size)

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

        if repetition_penalty is not None:
            params["repetition_penalty"] = repetition_penalty

        if no_repeat_ngram_size is not None:
            params["no_repeat_ngram_size"] = no_repeat_ngram_size

        return params

    async def _generate_batch(
        self,
        prompts: List[str],
        images: List[Optional[ImageArrayValue]],
        system_prompt: Optional[str],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[List[str]], List[List[AsyncIterator[str]]]]:
        images = await collect_images(images)
        num_return_sequences = params["num_return_sequences"] or 1

        def _generate() -> Union[List[List[str]], List[Any]]:
            from transformers import GenerationConfig
            import torch

            stopping_criteria = self._build_stopping_criteria(params["stop_sequences"], cancellation_token)
            text = [
                self.processor.apply_chat_template(
                    self._build_messages(prompts[index], len(images[index]), system_prompt),
                    tokenize=False,
                    add_generation_prompt=True,
                )
                for index in range(len(prompts))
            ]

            inputs: Dict[str, Tensor] = self.processor(images=images, text=text, **params["processor"])
            inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

            if streaming:
                # generate() flattens (prompt, sequence) into the batch dim, so
                # allocate one streamer per (prompt, sequence) pair.
                streamer = BatchTextIteratorStreamer(
                    self.processor.tokenizer,
                    batch_size=len(prompts) * num_return_sequences,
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
                    for index in range(len(prompts))
                ]

            with torch.inference_mode():
                outputs = self.model.generate(
                    **inputs,
                    generation_config=GenerationConfig(**params["generation"]),
                    stopping_criteria=stopping_criteria,
                )

            outputs = outputs[:, inputs["input_ids"].shape[1]:]
            outputs = self.processor.tokenizer.batch_decode(outputs, skip_special_tokens=True)

            return [
                [
                    outputs[index * num_return_sequences + sequence]
                    for sequence in range(num_return_sequences)
                ]
                for index in range(len(prompts))
            ]

        results = await self._run_in_executor(_generate)

        if streaming:
            loop = asyncio.get_running_loop()
            return [
                [ SyncGeneratorStreamer(streamer, loop) for streamer in sequences ]
                for sequences in results
            ]

        return results

    def _build_messages(
        self,
        prompt: Optional[str],
        image_count: int,
        system_prompt: Optional[str]
    ) -> List[Dict[str, Any]]:
        messages: List[Dict[str, Any]] = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": [
                        { "type": "text", "text": system_prompt }
                    ]
                }
            )

        content: List[Dict[str, Any]] = [ { "type": "image" } for _ in range(image_count) ]

        if prompt:
            content.append({ "type": "text", "text": prompt })

        messages.append(
            {
                "role": "user",
                "content": content,
            }
        )

        return messages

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

@register_model_task_driver(ModelTaskType.IMAGE_TEXT_TO_TEXT, ModelDriverType.HUGGINGFACE)
class HuggingfaceImageTextToTextTaskDriver(HuggingfaceMultimodalModelTaskDriver):
    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        requirements = super()._get_setup_requirements() or []

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LIGHTON_OCR:
            # LightOnOcr* classes ship in transformers v5+; drop the base pin so
            # the stricter one wins instead of racing two specs at install time.
            remove_requirement(requirements, "transformers")
            requirements.append("transformers>=5.0.0")

        return requirements

    def _get_torch_requirements(self) -> List[str]:
        # The Qwen-VL and InternVL processors fail to load without torchvision, and AUTO can resolve to them.
        if self.config.architecture in (
            HuggingfaceImageTextToTextModelArchitecture.AUTO,
            HuggingfaceImageTextToTextModelArchitecture.QWEN2_VL,
            HuggingfaceImageTextToTextModelArchitecture.QWEN2_5_VL,
            HuggingfaceImageTextToTextModelArchitecture.INTERNVL,
        ):
            return torch_requirements("torch", "torchvision")

        return super()._get_torch_requirements()

    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.AUTO:
            from transformers import AutoModelForImageTextToText
            return AutoModelForImageTextToText

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.QWEN2_VL:
            from transformers import Qwen2VLForConditionalGeneration
            return Qwen2VLForConditionalGeneration

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.QWEN2_5_VL:
            from transformers import Qwen2_5_VLForConditionalGeneration
            return Qwen2_5_VLForConditionalGeneration

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LLAVA:
            from transformers import LlavaForConditionalGeneration
            return LlavaForConditionalGeneration

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LLAVA_NEXT:
            from transformers import LlavaNextForConditionalGeneration
            return LlavaNextForConditionalGeneration

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.IDEFICS3:
            from transformers import Idefics3ForConditionalGeneration
            return Idefics3ForConditionalGeneration

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.INTERNVL:
            from transformers import InternVLForConditionalGeneration
            return InternVLForConditionalGeneration

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LIGHTON_OCR:
            from transformers import LightOnOcrForConditionalGeneration
            return LightOnOcrForConditionalGeneration

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.AUTO:
            from transformers import AutoProcessor
            return AutoProcessor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.QWEN2_VL:
            from transformers import Qwen2VLProcessor
            return Qwen2VLProcessor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.QWEN2_5_VL:
            from transformers import Qwen2_5_VLProcessor
            return Qwen2_5_VLProcessor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LLAVA:
            from transformers import LlavaProcessor
            return LlavaProcessor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LLAVA_NEXT:
            from transformers import LlavaNextProcessor
            return LlavaNextProcessor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.IDEFICS3:
            from transformers import Idefics3Processor
            return Idefics3Processor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.INTERNVL:
            from transformers import InternVLProcessor
            return InternVLProcessor

        if self.config.architecture == HuggingfaceImageTextToTextModelArchitecture.LIGHTON_OCR:
            from transformers import LightOnOcrProcessor
            return LightOnOcrProcessor

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceImageTextToTextTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Any, Dict, List, Optional, Type
from mindor.dsl.schema.action import ModelActionConfig, QwenImageHuggingfaceVisionTextEncodingModelActionConfig
from mindor.dsl.schema.component import QwenImageHuggingfaceVisionTextEncodingModelComponentConfig
from mindor.core.foundation.variable.image import ImageArrayValue
from mindor.core.foundation.cancellation import CancellationToken
from .....base import ComponentActionContext
from ..base import HuggingfaceVisionTextEncodingTaskAction, HuggingfaceVisionTextEncodingBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, ProcessorMixin
    import torch

# QwenImagePipeline's default prompt template wraps every user prompt with a
# fixed system/user/assistant chat preamble; the first 34 tokens of the result
# are the preamble itself and are dropped from the conditioning embeddings so
# only the user text drives generation. These constants mirror
# `diffusers.QwenImagePipeline.prompt_template_encode(_start_idx)`.
_QWEN_IMAGE_PROMPT_TEMPLATE = (
    "<|im_start|>system\n"
    "Describe the image by detailing the color, shape, size, texture, quantity, text, "
    "spatial relationships of the objects and background:"
    "<|im_end|>\n"
    "<|im_start|>user\n{}<|im_end|>\n"
    "<|im_start|>assistant\n"
)
_QWEN_IMAGE_PROMPT_TEMPLATE_START_INDEX = 34

class QwenImageHuggingfaceVisionTextEncodingTaskAction(HuggingfaceVisionTextEncodingTaskAction):
    config: QwenImageHuggingfaceVisionTextEncodingModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: QwenImageHuggingfaceVisionTextEncodingModelActionConfig,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device,
        prompt_template: str,
        prompt_template_start_index: int,
    ):
        super().__init__(owner, config, model, processor, device)

        self.prompt_template: str = prompt_template
        self.prompt_template_start_index: int = prompt_template_start_index

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        max_sequence_length = await context.render_scalar(self.config.params.max_sequence_length, int)
        negative_prompt     = await context.render_variable(self.config.negative_prompt)

        params.update({
            "max_sequence_length": max_sequence_length,
            "negative_prompt":     negative_prompt,
        })

        return params

    async def _encode_batch(
        self,
        texts: List[str],
        images: List[Optional[ImageArrayValue]],
        frames: List[Optional[ImageArrayValue]],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        import torch

        negative_prompts: Optional[List[Optional[str]]] = None

        if params["negative_prompt"] is not None:
            negative_prompts = params["negative_prompt"] if isinstance(params["negative_prompt"], list) else [ params["negative_prompt"] ]
            if len(negative_prompts) != len(texts):
                raise ValueError(
                    f"`negative_prompt` length ({len(negative_prompts)}) must match `text` length ({len(texts)})."
                )

        def _encode() -> List[Dict[str, Any]]:
            prompt_embeds, prompt_embeds_mask = self._encode_prompts(texts, params)

            if negative_prompts is not None:
                negative_prompt_embeds, negative_prompt_embeds_mask = self._encode_prompts(negative_prompts, params)
            else:
                negative_prompt_embeds, negative_prompt_embeds_mask = None, None

            results: List[Dict[str, Any]] = []

            for index in range(len(texts)):
                result: Dict[str, Any] = {
                    "prompt_embeds":      prompt_embeds[index].cpu().contiguous(),
                    "prompt_embeds_mask": prompt_embeds_mask[index].cpu().contiguous(),
                }

                if negative_prompt_embeds is not None:
                    result["negative_prompt_embeds"]      = negative_prompt_embeds[index].cpu().contiguous()
                    result["negative_prompt_embeds_mask"] = negative_prompt_embeds_mask[index].cpu().contiguous()

                results.append(result)

            return results

        return await self._run_in_executor(_encode)

    def _encode_prompts(self, texts: List[str], params: Dict[str, Any]) -> tuple:
        """Mirror of QwenImagePipeline._get_qwen_prompt_embeds, but exposed as a
        task action so multiple downstream image-generation components can
        reuse the same loaded text encoder."""
        import torch

        wrapped = [ self.prompt_template.format(text) for text in texts ]

        tokenizer_params: Dict[str, Any] = {
            "text":             wrapped,
            "return_tensors":   "pt",
            "padding":          True,
            "truncation":       True,
            "max_length":       params["max_sequence_length"] + self.prompt_template_start_index,
            "add_special_tokens": False,
        }
        inputs = self.processor.tokenizer(**tokenizer_params).to(self.device)

        with torch.inference_mode():
            outputs = self.model(
                input_ids=inputs.input_ids,
                attention_mask=inputs.attention_mask,
                output_hidden_states=True,
                return_dict=True,
            )

        hidden_states  = outputs.hidden_states[-1]
        attention_mask = inputs.attention_mask

        sequences = [ sequence[attention_mask[index].bool()][self.prompt_template_start_index:] for index, sequence in enumerate(hidden_states) ]
        sequences = [ sequence[: params["max_sequence_length"]] for sequence in sequences ]

        padded_sequence_length = max(sequence.shape[0] for sequence in sequences)
        prompt_embeds = torch.stack([
            torch.cat([ sequence, sequence.new_zeros(padded_sequence_length - sequence.shape[0], sequence.shape[-1]) ]) for sequence in sequences
        ])
        prompt_embeds_mask = torch.stack([
            torch.cat([
                torch.ones(sequence.shape[0], dtype=torch.long, device=sequence.device),
                torch.zeros(padded_sequence_length - sequence.shape[0], dtype=torch.long, device=sequence.device),
            ]) for sequence in sequences
        ])

        return prompt_embeds, prompt_embeds_mask

class QwenImageHuggingfaceVisionTextEncodingTaskDriver(HuggingfaceVisionTextEncodingBaseDriver):
    config: QwenImageHuggingfaceVisionTextEncodingModelComponentConfig

    def _get_torch_requirements(self) -> List[str]:
        from mindor.core.foundation.package.torch import torch_requirements
        return torch_requirements("torch", "torchvision")

    def _get_transformers_requirements(self) -> List[str]:
        return [ "transformers>=4.49" ]

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import Qwen2_5_VLForConditionalGeneration
        return Qwen2_5_VLForConditionalGeneration

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        from transformers import AutoProcessor
        return AutoProcessor

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        prompt_template             = self.config.prompt_template or _QWEN_IMAGE_PROMPT_TEMPLATE
        prompt_template_start_index = self.config.prompt_template_start_index if self.config.prompt_template_start_index is not None else _QWEN_IMAGE_PROMPT_TEMPLATE_START_INDEX

        return await QwenImageHuggingfaceVisionTextEncodingTaskAction(
            self.owner,
            action,
            self.model,
            self.processor,
            self.device,
            prompt_template,
            prompt_template_start_index,
        ).run(context)

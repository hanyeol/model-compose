from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Any, Dict, List, Optional, Tuple, Type
from mindor.dsl.schema.action import ModelActionConfig, QwenImageHuggingfaceVisionTextEncodingModelActionConfig
from mindor.dsl.schema.component import ModelConfig, QwenImageHuggingfaceVisionTextEncodingModelComponentConfig
from mindor.core.foundation.variable.image import ImageArrayValue, collect_images
from mindor.core.foundation.cancellation import CancellationToken
from .....base import ComponentActionContext
from .....utils.device import move_tensors_to_device
from ..base import HuggingfaceVisionTextEncodingTaskAction, HuggingfaceVisionTextEncodingBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, ProcessorMixin
    import torch

# QwenImage21Pipeline wraps text with a fixed system/user/assistant template
# before encoding and drops the leading system tokens from the resulting hidden
# states. The t2i template skips the vision block; the ti2i template interleaves
# per-image `<image N>...<|vision_end|>` placeholders.
_QWEN_IMAGE_SYSTEM_PROMPT = "Comprehend and analyze the provided prompt."
_QWEN_IMAGE_T2I_TEMPLATE = (
    f"<|im_start|>system\n{_QWEN_IMAGE_SYSTEM_PROMPT}<|im_end|>\n"
    f"<|im_start|>user\n{{}}<|im_end|>\n"
    f"<|im_start|>assistant\n"
)
_QWEN_IMAGE_TI2I_TEMPLATE = (
    f"<|im_start|>system\n{_QWEN_IMAGE_SYSTEM_PROMPT}<|im_end|>\n"
    f"<|im_start|>user\n<image1><|vision_start|><|image_pad|><|vision_end|>{{}}<|im_end|>\n"
    f"<|im_start|>assistant\n"
)
_QWEN_IMAGE_TI2I_IMAGE_PLACEHOLDER = "<image1><|vision_start|><|image_pad|><|vision_end|>"

class QwenImageHuggingfaceVisionTextEncodingTaskAction(HuggingfaceVisionTextEncodingTaskAction):
    config: QwenImageHuggingfaceVisionTextEncodingModelActionConfig
    driver: QwenImageHuggingfaceVisionTextEncodingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: QwenImageHuggingfaceVisionTextEncodingModelActionConfig,
        driver: QwenImageHuggingfaceVisionTextEncodingTaskDriver,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device,
        drop_index: int,
        image_token_id: int
    ):
        super().__init__(owner, config, driver, model, processor, device)

        self.drop_index: int = drop_index
        self.image_token_id: int = image_token_id

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        negative_prompt = await context.render_variable(self.config.negative_prompt)

        params.update({
            "negative_prompt": negative_prompt,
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
        negative_prompts: Optional[List[Optional[str]]] = None

        if params["negative_prompt"] is not None:
            negative_prompts = params["negative_prompt"] if isinstance(params["negative_prompt"], list) else [ params["negative_prompt"] ]

            if len(negative_prompts) != len(texts):
                raise ValueError(
                    f"`negative_prompt` length ({len(negative_prompts)}) must match `text` length ({len(texts)})."
                )

        images = await collect_images(images)

        def _encode() -> List[Dict[str, Any]]:
            prompt_embeds, prompt_embeds_mask = self._encode_prompts(texts, images)

            if negative_prompts is not None:
                # Qwen-Image-2.1's negative pass reuses the same reference images
                # so the embedding-space CFG is comparable with the positive one.
                negative_prompt_embeds, negative_prompt_embeds_mask = self._encode_prompts(negative_prompts, images)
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

    def _encode_prompts(
        self,
        texts: List[str],
        images: List[List[PILImage.Image]],
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """Mirror of QwenImage21Pipeline._get_qwen_prompt_embeds, exposed so
        multiple downstream image-generation components can reuse the same
        loaded Qwen3-VL text encoder.

        Supports per-prompt reference images: when `images[i]` is non-empty the
        ti2i template is used with one `<image N>...<|vision_end|>` block per
        image; otherwise the t2i template is used.
        """
        import torch

        # Qwen has no bos token, so an empty string leaves the encoder with nothing to read.
        texts = [ text if text else " " for text in texts ]
        has_images = bool(images) and all(images_ for images_ in images)

        if not has_images and any(images_ for images_ in images):
            raise ValueError(
                "Qwen-Image-2.1 ti2i encodes all prompts in one batch, so either every prompt "
                "must have reference images or none of them."
            )

        condition_images: List[PILImage.Image] = []

        if has_images:
            prompts: List[str] = []

            for index, text in enumerate(texts):
                image_count = len(images[index])
                replacement = _QWEN_IMAGE_TI2I_IMAGE_PLACEHOLDER

                for picture_index in range(2, image_count + 1):
                    replacement += f" <image{picture_index}><|vision_start|><|image_pad|><|vision_end|>"

                template = _QWEN_IMAGE_TI2I_TEMPLATE.replace(_QWEN_IMAGE_TI2I_IMAGE_PLACEHOLDER, replacement)
                prompts.append(template.format(text))

                # The checkpoint was trained with the alpha composited over white for
                # the vision encoder; only this copy is flattened for conditioning,
                # the VAE still reads all four channels elsewhere.
                for image in images[index]:
                    if image.mode == "RGBA":
                        white = PILImage.new("RGB", image.size, (255, 255, 255))
                        white.paste(image, mask=image.getchannel("A"))
                        image = white
                    condition_images.append(image)
        else:
            prompts = [ _QWEN_IMAGE_T2I_TEMPLATE.format(text) for text in texts ]

        # Left padding, as the checkpoint was trained with. `_extract_masked_hidden`
        # drops the padding either way, but the side decides the positions the
        # encoder sees for a batch of prompts of different lengths.
        processor_params: Dict[str, Any] = {
            "text":           prompts,
            "padding":        True,
            "padding_side":   "left",
            "return_tensors": "pt",
        }

        if has_images:
            processor_params["images"] = condition_images

        inputs = move_tensors_to_device(self.processor(**processor_params), self.device, self.model.dtype)

        forward_params: Dict[str, Any] = {
            "input_ids":            inputs["input_ids"],
            "attention_mask":       inputs["attention_mask"],
            "output_hidden_states": True,
        }

        if has_images and "pixel_values" in inputs:
            forward_params["pixel_values"]   = inputs["pixel_values"]
            forward_params["image_grid_thw"] = inputs["image_grid_thw"]

        if "mm_token_type_ids" in inputs:
            forward_params["mm_token_type_ids"] = inputs["mm_token_type_ids"]

        # `hidden_states[-1]` has to be the last decoder layer's output *before*
        # the text encoder's final RMSNorm: that is what the transformer was
        # trained on. transformers 4.x returned it there, but 5.x ties that entry
        # to `last_hidden_state`, so it comes back normalized — ~1/3 of the signal
        # the transformer reads, visible first in rendered text. A forward hook
        # returning the module's input neutralizes the norm on either version.
        text_model = getattr(self.model.model, "language_model", self.model.model)
        hook = text_model.norm.register_forward_hook(lambda module, args, output: args[0])

        try:
            with torch.inference_mode():
                outputs = self.model(**forward_params)
        finally:
            hook.remove()

        hidden_states = outputs.hidden_states[-1]
        attention_mask = inputs.attention_mask.bool()

        sequences = [ hidden_states[index][attention_mask[index]][self.drop_index:] for index in range(len(prompts)) ]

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

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self._drop_index: Optional[int] = None
        self._image_token_id: Optional[int] = None

    def _get_torch_requirements(self) -> List[str]:
        from mindor.core.foundation.package.torch import torch_requirements
        return torch_requirements("torch", "torchvision")

    def _get_transformers_requirements(self) -> List[str]:
        # Qwen3-VL text encoder requires transformers >= 5.17 per the model card.
        return [ "transformers>=5.17" ]

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import Qwen3VLForConditionalGeneration
        return Qwen3VLForConditionalGeneration

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        from transformers import AutoProcessor
        return AutoProcessor

    def _get_model_params(self, model: ModelConfig) -> Dict[str, Any]:
        # Qwen-Image-2.1 publishes text_encoder, transformer, vae, scheduler in
        # named subfolders of a single repo; `from_pretrained` on the repo root
        # looks for a top-level checkpoint that doesn't exist.
        return { **super()._get_model_params(model), "subfolder": "text_encoder" }

    def _get_processor_params(self, model: ModelConfig) -> Dict[str, Any]:
        return { **super()._get_processor_params(model), "subfolder": "processor" }

    async def _load_model(self) -> None:
        await super()._load_model()

        # Mirror QwenImage21Pipeline.__init__: tokenize the system message once
        # and record its token count as the number of leading tokens to drop
        # from the hidden states. Hardcoding `34` breaks when transformers ships
        # a new system-chat token layout; deriving it here tracks the processor.
        system_message = [
            {
                "role": "system",
                "content": [
                    { "type": "text", "text": _QWEN_IMAGE_SYSTEM_PROMPT }
                ]
            }
        ]

        system_tokens = self.processor.apply_chat_template(
            system_message,
            tokenize=True,
            return_dict=False
        )

        self._drop_index = len(system_tokens[0])
        self._image_token_id = self.processor.tokenizer.encode("<|image_pad|>")[0]

    async def _unload_model(self) -> None:
        self._drop_index = None
        self._image_token_id = None

        await super()._unload_model()

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await QwenImageHuggingfaceVisionTextEncodingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device,
            self._drop_index,
            self._image_token_id,
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Any, Dict, List, Optional, Type
from mindor.dsl.schema.action import ModelActionConfig, MinimaxH3HuggingfaceVisionTextEncodingModelActionConfig
from mindor.dsl.schema.component import MinimaxH3HuggingfaceVisionTextEncodingModelComponentConfig
from mindor.core.foundation.variable.image import ImageArrayValue, collect_images
from mindor.core.foundation.cancellation import CancellationToken
from .....base import ComponentActionContext
from ..base import HuggingfaceVisionTextEncodingTaskAction, HuggingfaceVisionTextEncodingBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from transformers import PreTrainedModel, ProcessorMixin
    import torch

class MinimaxH3HuggingfaceVisionTextEncodingTaskAction(HuggingfaceVisionTextEncodingTaskAction):
    config: MinimaxH3HuggingfaceVisionTextEncodingModelActionConfig
    driver: MinimaxH3HuggingfaceVisionTextEncodingTaskDriver

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        max_sequence_length = await context.render_scalar(self.config.params.max_sequence_length, int)
        text_encoder_layer  = await context.render_scalar(self.config.params.text_encoder_layer, int)
        text_tag            = await context.render_scalar(self.config.params.text_tag, int)
        image_tag           = await context.render_scalar(self.config.params.image_tag, int)

        params.update({
            "max_sequence_length": max_sequence_length,
            "text_encoder_layer":  text_encoder_layer,
            "text_tag":            text_tag,
            "image_tag":           image_tag,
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
        # MiniMax-H3 packs each request into one presentation, so each input text is
        # encoded as its own single-sequence forward pass; reference images (when
        # provided) build a `Picture i:` label + vision block preamble.
        images = await collect_images(images)

        results: List[Dict[str, Any]] = []

        for index, text in enumerate(texts):
            results.append(await self._encode(text, images[index], params))

        return results

    async def _encode(
        self,
        text: str,
        images: List[PILImage.Image],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not text:
            raise ValueError("MiniMax-H3 packs one request into one sequence, so `text` must be non-empty.")

        def _encode() -> Dict[str, Any]:
            import torch

            tokenizer = self.processor.tokenizer

            token_ids: List[int] = []
            token_tags: List[int] = []
            vision_inputs: Dict[str, Any] = {}

            if images:
                vision = self.processor.image_processor(images=images, return_tensors="pt")
                merge_size = self.processor.image_processor.merge_size ** 2

                for picture_index, grid in enumerate(vision["image_grid_thw"]):
                    label_ids = tokenizer(f"Picture {picture_index + 1}: ", add_special_tokens=False)["input_ids"][:params["max_sequence_length"]]
                    vision_ids = (
                        [ tokenizer.convert_tokens_to_ids("<|vision_start|>") ]
                        + [ tokenizer.convert_tokens_to_ids("<|image_pad|>") ] * (int(grid.prod()) // merge_size)
                        + [ tokenizer.convert_tokens_to_ids("<|vision_end|>") ]
                    )
                    token_ids  += label_ids + vision_ids
                    token_tags += [ params["text_tag"] ] * len(label_ids) + [ params["image_tag"] ] * len(vision_ids)

                vision_inputs = { "pixel_values": vision["pixel_values"], "image_grid_thw": vision["image_grid_thw"] }

            prompt_ids = tokenizer(text, add_special_tokens=False)["input_ids"][:params["max_sequence_length"]]
            token_ids  += prompt_ids
            token_tags += [ params["text_tag"] ] * len(prompt_ids)

            hidden_states = self._run_text_encoder(token_ids, vision_inputs, params["text_encoder_layer"])

            return {
                "prompt_embeds":    hidden_states.cpu().contiguous(),
                "text_token_tags":  torch.tensor(token_tags, dtype=torch.long),
            }

        return await self._run_in_executor(_encode)

    def _run_text_encoder(
        self,
        token_ids: List[int],
        vision_inputs: Dict[str, Any],
        text_encoder_layer: int,
    ) -> torch.Tensor:
        """Mirror of diffusers `get_qwen3vl_prompt_embeds`: forwards through
        `text_encoder.model` so MiniMax-H3 reads `hidden_states[layer]` without
        paying for the unused language-model head."""
        import torch

        num_layers = self.model.config.text_config.num_hidden_layers

        if num_layers <= text_encoder_layer:
            raise ValueError(
                f"MiniMax-H3 conditions on `hidden_states[{text_encoder_layer}]` of its Qwen3-VL "
                f"conditioner, which needs more than {text_encoder_layer} decoder layers, but "
                f"`text_encoder` has {num_layers}."
            )

        input_ids = torch.tensor([ token_ids ], dtype=torch.long, device=self.device)
        mm_token_type_ids = torch.tensor(
            self.processor.create_mm_token_type_ids([ token_ids ]),
            dtype=torch.long,
            device=self.device,
        )

        vision_params: Dict[str, Any] = {}

        for name, value in vision_inputs.items():
            vision_params[name] = value.to(self.device, self.model.dtype) if name.startswith("pixel_") else value.to(self.device)

        # accelerate's CPU-offload hook wraps the top-level `forward` only; calling the
        # submodule directly would skip the device move, so fire the pre-forward hook by
        # hand before going through `text_encoder.model`.
        hook = getattr(self.model, "_hf_hook", None)

        if hook is not None and hasattr(hook, "pre_forward"):
            hook.pre_forward(self.model)

        with torch.inference_mode():
            outputs = self.model.model(
                input_ids=input_ids,
                attention_mask=torch.ones_like(input_ids),
                mm_token_type_ids=mm_token_type_ids,
                use_cache=False,
                output_hidden_states=True,
                **vision_params,
            )

        return outputs.hidden_states[text_encoder_layer]

class MinimaxH3HuggingfaceVisionTextEncodingTaskDriver(HuggingfaceVisionTextEncodingBaseDriver):
    config: MinimaxH3HuggingfaceVisionTextEncodingModelComponentConfig

    def _get_torch_requirements(self) -> List[str]:
        from mindor.core.foundation.package.torch import torch_requirements
        return torch_requirements("torch", "torchvision")

    def _get_transformers_requirements(self) -> List[str]:
        # Qwen3-VL conditioner requires transformers >= 5.17 per MiniMax-H3's model card.
        return [ "transformers>=5.17" ]

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import Qwen3VLForConditionalGeneration
        return Qwen3VLForConditionalGeneration

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        from transformers import AutoProcessor
        return AutoProcessor

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await MinimaxH3HuggingfaceVisionTextEncodingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device,
        ).run(context)

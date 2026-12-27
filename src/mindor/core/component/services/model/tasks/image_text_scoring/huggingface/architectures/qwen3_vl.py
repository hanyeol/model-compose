from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Tuple, Type, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig, ImageTextScoringModelActionConfig
from mindor.dsl.schema.component import ModelConfig
from mindor.core.foundation.package.torch import torch_requirements
from .....base import ComponentActionContext
from .....utils.device import move_tensors_to_device
from ..base import HuggingfaceImageTextScoringTaskAction, HuggingfaceImageTextScoringBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor

_DEFAULT_QUESTION = "Does this image show {text}? Answer yes or no."

class Qwen3VlHuggingfaceImageTextScoringTaskAction(HuggingfaceImageTextScoringTaskAction):
    config: ImageTextScoringModelActionConfig
    driver: Qwen3VlHuggingfaceImageTextScoringTaskDriver

    def _forward(self, images: List[PILImage.Image], texts: List[str]) -> Tuple[Tensor, Tensor]:
        """VQAScore forward: per-pair P(yes) under a yes/no question, shaped as N_img × N_text."""
        import torch

        num_images, num_texts = len(images), len(texts)

        # Broadcast the length-1 side so the batch becomes one (image, text) prompt per pair.
        if num_images == 1 and num_texts > 1:
            images = [ images[0] ] * num_texts
        elif num_texts == 1 and num_images > 1:
            texts = [ texts[0] ] * num_images

        question_template = self.driver.config.question or _DEFAULT_QUESTION
        prompts = [
            self.processor.apply_chat_template(
                [
                    {
                        "role": "user",
                        "content": [
                            { "type": "image" },
                            { "type": "text", "text": question_template.format(text=text) },
                        ],
                    }
                ],
                tokenize=False,
                add_generation_prompt=True,
            )
            for text in texts
        ]

        inputs = self.processor(images=images, text=prompts, return_tensors="pt", padding=True)
        inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

        with torch.inference_mode():
            outputs = self.model(**inputs)

            # Gather the next-token logit at each sequence's last real position — robust against
            # whichever side the processor padded on.
            batch_indices = torch.arange(outputs.logits.shape[0], device=outputs.logits.device)
            last_positions = inputs["attention_mask"].sum(dim=1) - 1
            probs = torch.softmax(outputs.logits[batch_indices, last_positions].float(), dim=-1)

            yes_token_ids = torch.tensor(self._get_yes_token_ids(), device=probs.device)
            cosines = probs[:, yes_token_ids].sum(dim=-1)
            logits = torch.log(cosines.clamp(min=1e-12))

        # Reshape to N_img × N_text so the shared result builders read scores from the
        # right slice (diagonal for pairwise, row/column for cross-mode).
        if num_images == num_texts:
            cosines = torch.diag(cosines)
            logits = torch.diag(logits)
        elif num_images == 1:
            cosines = cosines.unsqueeze(0)
            logits = logits.unsqueeze(0)
        else:
            cosines = cosines.unsqueeze(1)
            logits = logits.unsqueeze(1)

        return cosines.detach().cpu(), logits.detach().cpu()

    def _get_yes_token_ids(self) -> List[int]:
        yes_token_ids: List[int] = []

        for variant in ("Yes", "yes"):
            token_ids = self.processor.tokenizer.encode(variant, add_special_tokens=False)
            if len(token_ids) == 1 and token_ids[0] not in yes_token_ids:
                yes_token_ids.append(token_ids[0])

        if not yes_token_ids:
            raise ValueError("Could not resolve tokenizer ids for 'Yes'/'yes'.")

        return yes_token_ids

class Qwen3VlHuggingfaceImageTextScoringTaskDriver(HuggingfaceImageTextScoringBaseDriver):
    def _get_torch_requirements(self) -> List[str]:
        # Qwen3-VL's processor loads Qwen3VLVideoProcessor, which needs torchvision.
        return torch_requirements("torch", "torchvision")

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import AutoModelForImageTextToText
        return AutoModelForImageTextToText

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        from transformers import AutoProcessor
        return AutoProcessor

    def _get_processor_params(self, model: ModelConfig) -> Dict[str, Any]:
        params = super()._get_processor_params(model)

        if self.config.max_pixel_count is not None:
            params["max_pixels"] = self.config.max_pixel_count

        return params

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await Qwen3VlHuggingfaceImageTextScoringTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device,
        ).run(context)

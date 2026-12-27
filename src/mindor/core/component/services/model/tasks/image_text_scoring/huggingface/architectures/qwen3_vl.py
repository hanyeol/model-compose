from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Tuple, Type, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig, ImageTextScoringModelActionConfig
from mindor.dsl.schema.component import ModelConfig
from .....base import ComponentActionContext
from ..base import HuggingfaceImageTextScoringTaskAction, HuggingfaceImageTextScoringBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor

DEFAULT_QUESTION = "Does this image show {text}? Answer yes or no."

class Qwen3VlHuggingfaceImageTextScoringTaskAction(HuggingfaceImageTextScoringTaskAction):
    config: ImageTextScoringModelActionConfig
    driver: Qwen3VlHuggingfaceImageTextScoringTaskDriver

    def _forward(self, images: List[PILImage.Image], texts: List[str]) -> Tuple[Tensor, Tensor]:
        """VQAScore forward: per-pair P(yes) under a yes/no question, shaped as N_img × N_text."""
        import torch

        num_images, num_texts = len(images), len(texts)

        if num_images == num_texts:
            pair_images, pair_texts = list(images), list(texts)
        elif num_images == 1:
            pair_images = [ images[0] ] * num_texts
            pair_texts  = list(texts)
        else:
            pair_images = list(images)
            pair_texts  = [ texts[0] ] * num_images

        question_template = self.driver.config.question or DEFAULT_QUESTION
        prompts = [
            self.processor.apply_chat_template(
                [
                    {
                        "role": "user",
                        "content": [
                            { "type": "image" },
                            { "type": "text", "text": question_template.format(text=pair_text) },
                        ],
                    }
                ],
                tokenize=False,
                add_generation_prompt=True,
            )
            for pair_text in pair_texts
        ]

        inputs = self.processor(images=pair_images, text=prompts, return_tensors="pt", padding=True)
        inputs = { key: value.to(self.device) for key, value in inputs.items() }

        with torch.inference_mode():
            outputs = self.model(**inputs)

        # Gather the next-token logit at each sequence's last real position so this works
        # regardless of which side the processor padded on.
        attention_mask = inputs["attention_mask"]
        last_positions = attention_mask.sum(dim=1) - 1
        batch_indices = torch.arange(outputs.logits.shape[0], device=outputs.logits.device)
        last_logits = outputs.logits[batch_indices, last_positions]

        probs = torch.softmax(last_logits.float(), dim=-1)
        yes_token_ids = torch.tensor(self._get_yes_token_ids(), device=probs.device)
        yes_probs = probs[:, yes_token_ids].sum(dim=-1)
        yes_logits = torch.log(yes_probs.clamp(min=1e-12))

        # Reshape to N_img × N_text so the shared result builders read scores from the
        # right slice (diagonal for pairwise, row/column for cross-mode).
        if num_images == num_texts:
            cosines = torch.diag(yes_probs)
            logits  = torch.diag(yes_logits)
        elif num_images == 1:
            cosines = yes_probs.unsqueeze(0)
            logits  = yes_logits.unsqueeze(0)
        else:
            cosines = yes_probs.unsqueeze(1)
            logits  = yes_logits.unsqueeze(1)

        return cosines.detach().cpu(), logits.detach().cpu()

    def _get_yes_token_ids(self) -> List[int]:
        tokenizer = self.processor.tokenizer
        yes_token_ids: List[int] = []

        for variant in ("Yes", "yes"):
            ids = tokenizer.encode(variant, add_special_tokens=False)
            if len(ids) == 1 and ids[0] not in yes_token_ids:
                yes_token_ids.append(ids[0])

        if not yes_token_ids:
            raise ValueError("Could not resolve tokenizer ids for 'Yes'/'yes'.")

        return yes_token_ids

class Qwen3VlHuggingfaceImageTextScoringTaskDriver(HuggingfaceImageTextScoringBaseDriver):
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

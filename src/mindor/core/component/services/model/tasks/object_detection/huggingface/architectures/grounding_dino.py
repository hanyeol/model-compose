from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Tuple, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig
from .....base import ComponentActionContext
from ..base import HuggingfaceObjectDetectionTaskAction, HuggingfaceObjectDetectionBaseDriver

if TYPE_CHECKING:
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor

class GroundingDinoHuggingfaceObjectDetectionTaskAction(HuggingfaceObjectDetectionTaskAction):
    driver: GroundingDinoHuggingfaceObjectDetectionTaskDriver

    def _build_label_text(self, labels: List[str], batch_size: int) -> Any:
        # Grounding DINO expects a single lower-cased string with each label
        # terminated by '.'; the '.' token also marks the per-label span
        # boundary used to recover integer label indices from the
        # per-query/per-token logits.
        prompt = " ".join(label.lower() + "." for label in labels)

        return [ prompt ] * batch_size

    def _post_process(
        self,
        outputs: Any,
        inputs: Dict[str, Tensor],
        text: Any,
        target_sizes: Tensor,
        params: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        from torchvision.ops import box_convert
        import torch

        # The prompt is identical across the batch (shared label set), so one
        # span table serves every row.
        label_spans = self._build_label_spans(inputs["input_ids"][0], len(params["labels"]))

        # logits: [B, Q, T] per-query per-token classification logits.
        # pred_boxes: [B, Q, 4] in normalised cxcywh.
        probs = outputs.logits.sigmoid()

        # Per-query per-label score: max token probability inside each label's
        # token span, so partial-phrase matches still resolve to the right label.
        label_scores = torch.stack(
            [ probs[..., start:end].amax(dim=-1) for start, end in label_spans ],
            dim=-1,
        )
        best_label_scores, best_label_indices = label_scores.max(dim=-1)

        # A box clears the gate when its best-label score exceeds both
        # min_confidence (box-level) and text_threshold (token-level inside the
        # matched span).
        keep_mask = (best_label_scores > params["min_confidence"]) & (best_label_scores > params["text_threshold"])

        boxes_xyxy = box_convert(outputs.pred_boxes, "cxcywh", "xyxy")
        scale = torch.stack(
            [ target_sizes[:, 1], target_sizes[:, 0], target_sizes[:, 1], target_sizes[:, 0] ],
            dim=-1,
        ).unsqueeze(1)
        boxes_xyxy = boxes_xyxy * scale

        predictions: List[Dict[str, Any]] = []

        for batch_index in range(outputs.logits.shape[0]):
            keep = keep_mask[batch_index]
            predictions.append({
                "boxes":  boxes_xyxy[batch_index][keep],
                "scores": best_label_scores[batch_index][keep],
                "labels": best_label_indices[batch_index][keep],
            })

        return predictions

    def _build_label_spans(self, input_ids: Tensor, label_count: int) -> List[Tuple[int, int]]:
        period_token_id = self.processor.tokenizer.convert_tokens_to_ids(".")

        label_spans: List[Tuple[int, int]] = []
        span_start = 1  # skip the leading [CLS]

        for token_position, token_id in enumerate(input_ids.tolist()):
            if token_id != period_token_id or token_position <= span_start:
                continue

            label_spans.append((span_start, token_position))
            span_start = token_position + 1

            if len(label_spans) == label_count:
                break

        if len(label_spans) != label_count:
            raise ValueError(
                f"Could not resolve {label_count} label token span(s) in the Grounding DINO prompt; got {len(label_spans)}."
            )

        return label_spans

class GroundingDinoHuggingfaceObjectDetectionTaskDriver(HuggingfaceObjectDetectionBaseDriver):
    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import GroundingDinoForObjectDetection
        return GroundingDinoForObjectDetection

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        from transformers import GroundingDinoProcessor
        return GroundingDinoProcessor

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await GroundingDinoHuggingfaceObjectDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig
from mindor.dsl.schema.component import HuggingfaceObjectDetectionModelArchitecture
from .....base import ComponentActionContext
from ..base import HuggingfaceObjectDetectionTaskAction, HuggingfaceObjectDetectionBaseDriver

if TYPE_CHECKING:
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor

class OwlHuggingfaceObjectDetectionTaskAction(HuggingfaceObjectDetectionTaskAction):
    driver: OwlHuggingfaceObjectDetectionTaskDriver

    def _build_label_text(self, labels: List[str], batch_size: int) -> Any:
        return [ labels ] * batch_size

    def _post_process(
        self,
        outputs: Any,
        inputs: Dict[str, Tensor],
        text: Any,
        target_sizes: Tensor,
        params: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        return self.processor.post_process_grounded_object_detection(
            outputs=outputs,
            threshold=params["min_confidence"],
            target_sizes=target_sizes,
            text_labels=text,
        )

class OwlHuggingfaceObjectDetectionTaskDriver(HuggingfaceObjectDetectionBaseDriver):
    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLV2:
            from transformers import Owlv2ForObjectDetection
            return Owlv2ForObjectDetection

        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLVIT:
            from transformers import OwlViTForObjectDetection
            return OwlViTForObjectDetection

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLV2:
            from transformers import Owlv2Processor
            return Owlv2Processor

        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLVIT:
            from transformers import OwlViTProcessor
            return OwlViTProcessor

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await OwlHuggingfaceObjectDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device
        ).run(context)

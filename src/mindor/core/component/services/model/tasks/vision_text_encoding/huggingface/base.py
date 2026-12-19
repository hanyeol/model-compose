from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Any, Dict, Optional, Protocol, Union
from mindor.dsl.schema.action import VisionTextEncodingModelActionConfig
from ....base import ComponentActionContext
from ....base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from ..common import VisionTextEncodingTaskAction

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, PreTrainedTokenizer, ProcessorMixin
    import torch

class WithTokenizer(Protocol):
    tokenizer: PreTrainedTokenizer

class HuggingfaceVisionTextEncodingTaskAction(VisionTextEncodingTaskAction):
    config: VisionTextEncodingModelActionConfig
    driver: HuggingfaceVisionTextEncodingBaseDriver

    def __init__(
        self,
        owner: ComponentService,
        config: VisionTextEncodingModelActionConfig,
        driver: HuggingfaceVisionTextEncodingBaseDriver,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: PreTrainedModel = model
        self.processor: Union[ProcessorMixin, WithTokenizer] = processor
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        add_special_tokens = await context.render_scalar(self.config.params.add_special_tokens, bool)
        max_length         = await context.render_scalar(self.config.params.max_length, int)

        params.update({
            "add_special_tokens": add_special_tokens,
            "max_length":         max_length,
        })

        return params

class HuggingfaceVisionTextEncodingBaseDriver(HuggingfaceMultimodalModelTaskDriver):
    pass

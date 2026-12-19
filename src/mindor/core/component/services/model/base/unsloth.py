from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Literal, Optional, Dict, List, Set, Annotated, Callable, Any
from pydantic import BaseModel
from mindor.dsl.schema.component import ModelComponentConfig, ModelConfig, DeviceMode
from mindor.core.component.base import ComponentService
from mindor.core.foundation.package.torch import torch_requirements
from .common import ModelTaskDriver

if TYPE_CHECKING:
    from transformers import PreTrainedModel, PreTrainedTokenizer

class UnslothModelTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[PreTrainedModel] = None
        self.tokenizer: Optional[PreTrainedTokenizer] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *torch_requirements("torch", "torchvision", "torchcodec"),
            "unsloth",
            "transformers"
        ]

    async def _load_model(self) -> None:
        self.model, self.tokenizer = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.tokenizer = None

    async def _load_pretrained_model(self) -> Tuple[PreTrainedModel, PreTrainedTokenizer]:
        model_path = await self._provision_model(self.config.model)

        def _load() -> Tuple[PreTrainedModel, PreTrainedTokenizer]:
            from unsloth import FastLanguageModel

            params: Dict[str, Any] = {
                **self._get_model_params(self.config.model),
                **self._get_model_options(self.config),
            }

            return FastLanguageModel.from_pretrained(model_path, **params)

        return await self._run_in_executor(_load)

    def _get_model_params(self, model: ModelConfig) -> Dict[str, Any]:
        return {}

    def _get_model_options(self, config: BaseModel) -> Dict[str, Any]:
        options: Dict[str, Any] = {}

        if self.config.device_mode != DeviceMode.SINGLE:
            options["device_map"] = self.config.device_mode.value

        precision = getattr(config, "precision", None)

        if precision is not None:
            options["dtype"] = precision.value

        return options

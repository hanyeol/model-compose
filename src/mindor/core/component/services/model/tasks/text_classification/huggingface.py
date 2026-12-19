from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Optional, Dict, List, Any
from mindor.dsl.schema.component import (
    HuggingfaceTextClassificationModelComponentConfig,
    CommonModelComponentConfig,
    ModelSubmoduleConfig,
)
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TextClassificationModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext, ModelTaskDriver
from ...base.huggingface.language import HuggingfaceLanguageModelTaskDriver
from .common import TextClassificationTaskAction

if TYPE_CHECKING:
    from transformers import PreTrainedModel, PreTrainedTokenizer
    from transformers.modeling_outputs import SequenceClassifierOutput
    from torch import Tensor
    import torch

class HuggingfaceTextClassificationTaskAction(TextClassificationTaskAction):
    config: TextClassificationModelActionConfig
    driver: HuggingfaceTextClassificationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TextClassificationModelActionConfig,
        driver: HuggingfaceTextClassificationTaskDriver,
        model: PreTrainedModel,
        tokenizer: PreTrainedTokenizer,
        device: torch.device,
        labels: Optional[List[str]]
    ):
        super().__init__(owner, config, driver, labels)

        self.model: PreTrainedModel = model
        self.tokenizer: PreTrainedTokenizer = tokenizer
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        tokenizer_params: Dict[str, Any] = {
            "return_tensors": "pt",
            "padding": True,
            "truncation": True,
            "max_length": params["max_input_length"] or self.tokenizer.model_max_length,
        }

        params["tokenizer"] = tokenizer_params

        return params

    async def _predict_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        labels: Optional[List[str]],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        def _predict() -> List[Any]:
            import torch, torch.nn.functional as F

            inputs: Dict[str, Tensor] = self.tokenizer(texts, **params["tokenizer"])
            inputs = { key: value.to(self.device) for key, value in inputs.items() }

            with torch.inference_mode():
                outputs: SequenceClassifierOutput = self.model(**inputs)
                logits = outputs.logits

            predictions = []

            if params["return_probabilities"]:
                probs = F.softmax(logits, dim=-1).cpu()

                for prob in probs:
                    predicted_index = torch.argmax(prob).item()
                    predictions.append({
                        "label":         labels[predicted_index] if labels else None,
                        "label_id":      predicted_index,
                        "probabilities": prob.tolist(),
                    })
            else:
                predicted_indices = torch.argmax(logits, dim=-1).tolist()

                for predicted_index in predicted_indices:
                    predictions.append({
                        "label":    labels[predicted_index] if labels else None,
                        "label_id": predicted_index,
                    })

            return predictions

        return await self._run_in_executor(_predict)

@register_model_task_driver(ModelTaskType.TEXT_CLASSIFICATION, ModelDriverType.HUGGINGFACE)
class HuggingfaceTextClassificationTaskDriver(HuggingfaceLanguageModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.labels: Optional[List[str]] = self.config.labels

    def _get_model_class(self) -> Type[PreTrainedModel]:
        from transformers import AutoModelForSequenceClassification
        return AutoModelForSequenceClassification

    def _get_tokenizer_class(self) -> Type[PreTrainedTokenizer]:
        from transformers import AutoTokenizer
        return AutoTokenizer

    def _get_model_options(
        self,
        config: Union[CommonModelComponentConfig, ModelSubmoduleConfig],
        default_dtype: Optional[torch.dtype] = None,
    ) -> Dict[str, Any]:
        options = super()._get_model_options(config, default_dtype)

        # Base classifier heads default to 2 labels. A PEFT adapter trained on
        # N != 2 classes stores its score head in `modules_to_save`, and loading
        # it over a 2-class base raises a size-mismatch error. Passing num_labels
        # (and label maps) up front keeps the base head aligned with the adapter.
        if self.labels:
            options["num_labels"] = len(self.labels)
            options["id2label"]   = { index: name for index, name in enumerate(self.labels) }
            options["label2id"]   = { name: index for index, name in enumerate(self.labels) }

        return options

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceTextClassificationTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.tokenizer,
            self.device,
            self.labels
        ).run(context)

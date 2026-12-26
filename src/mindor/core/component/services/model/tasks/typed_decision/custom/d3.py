from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import D3TypedDecisionModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TypedDecisionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.variable.image import ImageArrayValue, collect_images
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import TypedDecisionTaskAction

if TYPE_CHECKING:
    import torch

class D3TypedDecisionTaskAction(TypedDecisionTaskAction):
    config: TypedDecisionModelActionConfig
    driver: D3TypedDecisionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TypedDecisionModelActionConfig,
        driver: D3TypedDecisionTaskDriver,
        model: Any,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: Any = model
        self.device: torch.device = device

    async def _score_batch(
        self,
        texts: List[str],
        images: List[Optional[ImageArrayValue]],
        schema: Dict[str, Any],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        images = await collect_images(images)

        def _score() -> List[Dict[str, Any]]:
            # d3's system_one takes one (state, questions, images) request at a time; upstream
            # d3_server.py also serializes behind a lock. Loop here so a workflow batch still
            # gets a batched response without us having to patch upstream.
            results: List[Dict[str, Any]] = []

            for text, images_ in zip(texts, images):
                predict_params: Dict[str, Any] = { "state": text, "questions": schema }

                if images_:
                    predict_params["images"] = images_

                answers = self.model.system_one(**predict_params)
                results.append(self._build_decision_result(answers, schema, params))

            return results

        return await self._run_in_executor(_score)

    def _build_decision_result(self, answers: Dict[str, Any], schema: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        # d3.system_one returns { "answers": { qid: { "answer": ..., "probabilities": { option: p } } } }.
        # Flatten to the typed-decision task's common { decision, fields } contract, and drop d3's
        # own `confidence` (1 - normalised entropy) so switching families keeps `scores` meaning the
        # same thing — Clef also returns softmax probabilities under `fields[qid].scores`.
        answers = answers.get("answers", answers)
        decision: Dict[str, Any] = {}
        fields: Dict[str, Any] = {}

        for question_id, answer in answers.items():
            question_type = (schema.get(question_id) or {}).get("type")
            scores = answer.get("probabilities", {})

            if question_type == "noul":
                probability_true = scores.get("true", scores.get("yes", 0.0))
                decision[question_id] = probability_true >= 0.5
            else:
                decision[question_id] = answer.get("answer")

            if params["return_probabilities"] and scores:
                fields[question_id] = { "scores": scores }

        result: Dict[str, Any] = { "decision": decision }

        if fields:
            result["fields"] = fields

        return result

class D3TypedDecisionTaskDriver(ModelTaskDriver):
    config: D3TypedDecisionModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        # The model card pins transformers==5.17.0; relaxing to >= breaks the upstream module's
        # expectations, so match it exactly. causal_conv1d / flash-linear-attention are optional
        # performance paths — d3 falls back to a pure-PyTorch implementation with a warning when
        # they're missing, so we skip them here and let users install manually if wanted.
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "transformers==5.17.0",
            "accelerate",
            "safetensors",
            "pillow",
        ]

    async def _load_model(self) -> None:
        from transformers import AutoModel

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)
        torch_dtype = self._resolve_torch_dtype(self.config.precision) if self.config.precision else None

        def _load() -> Any:
            load_params: Dict[str, Any] = { "trust_remote_code": True }

            if torch_dtype is not None:
                load_params["torch_dtype"] = torch_dtype

            loaded_model = AutoModel.from_pretrained(model_path, **load_params)
            return loaded_model.to(device)

        self.model = await self._run_in_executor(_load)
        self.device = device

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await D3TypedDecisionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
        ).run(context)

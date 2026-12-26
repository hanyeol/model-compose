from __future__ import annotations

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import KevTypedDecisionModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TypedDecisionModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.variable.image import ImageArrayValue
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import TypedDecisionTaskAction
import os, sys, platform

class KevTypedDecisionTaskAction(TypedDecisionTaskAction):
    config: TypedDecisionModelActionConfig
    driver: KevTypedDecisionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TypedDecisionModelActionConfig,
        driver: KevTypedDecisionTaskDriver,
        tokenizer: Any,
        model: Any,
        max_state_length: int,
        max_branch_length: int
    ):
        super().__init__(owner, config, driver)

        self.tokenizer: Any = tokenizer
        self.model: Any = model
        self.max_state_length: int = max_state_length
        self.max_branch_length: int = max_branch_length

    async def _score_batch(
        self,
        texts: List[str],
        images: List[Optional[ImageArrayValue]],
        schema: Dict[str, Any],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _score() -> List[Dict[str, Any]]:
            from kev.api import SystemOneRequest, to_record, to_answers

            results: List[Dict[str, Any]] = []

            for text in texts:
                request = SystemOneRequest(state=text, model="kev", questions=schema)
                record, meta = to_record(request)
                encoding = self.model.encode(self.tokenizer, record, max_state=self.max_state_length, max_branch=self.max_branch_length)
                probs = self.model.probs(encoding)
                answers = to_answers([ prob.tolist() for prob in probs ], meta)
                results.append(self._build_decision_result(answers, params))

            return results

        return await self._run_in_executor(_score)

    def _build_decision_result(self, answers: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        # kev.api.to_answers already returns per-question dicts shaped like
        # { "type": "noul", "noul": p } / { "type": "choice", "choice": name, "probabilities": {...}, "confidence": c }
        # / { "type": "score", "score": expected, "probabilities": {...}, "legend": {...}, "confidence": c }.
        # Flatten to the typed-decision task's common { decision, fields } contract.
        decision: Dict[str, Any] = {}
        fields: Dict[str, Any] = {}

        for question_id, answer in answers.items():
            question_type = answer.get("type")

            if question_type == "noul":
                probability_true = answer["noul"]
                decision[question_id] = probability_true >= 0.5

                if params["return_probabilities"]:
                    fields[question_id] = {
                        "scores": {
                            "true": probability_true,
                            "false": 1.0 - probability_true
                        }
                    }
            elif question_type == "choice":
                decision[question_id] = answer["choice"]

                if params["return_probabilities"]:
                    fields[question_id] = {
                        "scores": answer.get("probabilities", {})
                    }
            elif question_type == "score":
                decision[question_id] = answer["score"]

                if params["return_probabilities"]:
                    fields[question_id] = {
                        "scores": answer.get("probabilities", {})
                    }
            else:
                decision[question_id] = answer

        result: Dict[str, Any] = { "decision": decision }

        if fields:
            result["fields"] = fields

        return result

class KevTypedDecisionTaskDriver(ModelTaskDriver):
    config: KevTypedDecisionModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.tokenizer: Optional[Any] = None
        self.model: Optional[Any] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        # Mirror kev's own inference-only pins from pyproject.toml.
        requirements: List[str] = [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch>=2.6,<2.9"),
            "accelerate>=1.15",
            "peft>=0.21",
            "pydantic>=2.9",
            "transformers>=5.17,<6",
            "numpy>=2.5.3",
            "scikit-learn>=1.9.1",
        ]

        # kev's MLX fast path is Apple Silicon only.
        if sys.platform == "darwin" and platform.machine() == "arm64":
            requirements.append("mlx-lm>=0.31.3,<0.32")

        return requirements

    async def _setup(self) -> None:
        # kev ships a proper pyproject.toml; install it as a normal package.
        # Revision pinned to jaredpalmer/kev@main as of 2026-09-24.
        if not is_package_installed("kev", revision="c9c1f8555053"):
            await install_package_from_github(
                "kev",
                "https://github.com/jaredpalmer/kev.git",
                revision="c9c1f8555053",
                source_path=".",
            )

    async def _load_model(self) -> None:
        from kev.checkpoint import Checkpoint, LoadOptions
        from kev.device import default_device

        model_path = await self._provision_model(self.config.model, prefetch=True)
        backend = self.config.backend.value

        def _load():
            options = LoadOptions.from_env()

            if backend != "auto" and hasattr(options, "model_copy"):
                options = options.model_copy(update={ "backend": backend })

            return Checkpoint(model_path).load(default_device(), options)

        self.tokenizer, self.model = await self._run_in_executor(_load)

    async def _unload_model(self) -> None:
        self.tokenizer = None
        self.model = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await KevTypedDecisionTaskAction(
            self.owner,
            action,
            self,
            self.tokenizer,
            self.model,
            self.config.max_state_length,
            self.config.max_branch_length,
        ).run(context)

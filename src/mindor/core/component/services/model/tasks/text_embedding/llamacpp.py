from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from mindor.dsl.schema.action import ModelActionConfig, TextEmbeddingModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import LlamaCppModelTaskDriver, ComponentActionContext, ModelTaskDriver
from .common import TextEmbedding, TextEmbeddingTaskAction

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from llama_cpp import Llama

class LlamaCppTextEmbeddingTaskAction(TextEmbeddingTaskAction):
    config: TextEmbeddingModelActionConfig
    driver: LlamaCppTextEmbeddingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TextEmbeddingModelActionConfig,
        driver: LlamaCppTextEmbeddingTaskDriver,
        model: Llama
    ):
        super().__init__(owner, config, driver)

        self.model: Llama = model

    async def _embed_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[TextEmbedding]:
        def _embed() -> List[TextEmbedding]:
            import math

            embeddings = self.model.embed(texts)

            if params["normalize"]:
                normalized_embeddings = []

                for embedding in embeddings:
                    norm = math.sqrt(sum(x * x for x in embedding))

                    if norm > 1e-12:
                        normalized_embeddings.append([x / norm for x in embedding])
                    else:
                        normalized_embeddings.append(embedding)

                embeddings = normalized_embeddings

            return [ TextEmbedding(vector) for vector in embeddings ]

        return await self._run_in_executor(_embed)

@register_model_task_driver(ModelTaskType.TEXT_EMBEDDING, ModelDriverType.LLAMACPP)
class LlamaCppTextEmbeddingTaskDriver(LlamaCppModelTaskDriver):
    async def _load_model(self) -> None:
        model_path = await self._provision_model(self.config.model, prefetch=True)

        logging.info(f"Component '{self.id}': loading llama.cpp embedding model from '{model_path}'")

        def _load() -> Llama:
            from llama_cpp import Llama

            params: Dict[str, Any] = {
                **self._get_model_params(self.config.model),
                **self._get_model_options(self.config),
                "embedding": True,
            }

            return Llama(model_path=model_path, **params)

        self.model = await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await LlamaCppTextEmbeddingTaskAction(
            self.owner,
            action,
            self,
            self.model
        ).run(context)

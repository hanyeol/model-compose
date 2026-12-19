from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from mindor.dsl.schema.action import ModelActionConfig, TextEmbeddingModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import VllmModelTaskDriver, ComponentActionContext, ModelTaskDriver
from .common import TextEmbedding, TextEmbeddingTaskAction
import math, ulid

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from vllm import AsyncLLMEngine

class VllmTextEmbeddingTaskAction(TextEmbeddingTaskAction):
    config: TextEmbeddingModelActionConfig
    driver: VllmTextEmbeddingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TextEmbeddingModelActionConfig,
        driver: VllmTextEmbeddingTaskDriver,
        engine: AsyncLLMEngine
    ):
        super().__init__(owner, config, driver)

        self.engine: AsyncLLMEngine = engine

    async def _embed_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[TextEmbedding]:
        from vllm import PoolingParams

        pooling_params = PoolingParams()
        embeddings: List[List[float]] = []

        for text in texts:
            request_id = f"request-{ulid.ulid()}"
            final_pooled = None

            async for pooled in self.engine.encode(text, pooling_params, request_id=request_id):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    await self.engine.abort(request_id)
                    return [ TextEmbedding(vector) for vector in embeddings ]
                final_pooled = pooled

            if final_pooled is None:
                embeddings.append([])
                continue

            embeddings.append(list(final_pooled.outputs.embedding))

        if params["normalize"]:
            normalized: List[List[float]] = []
            for embedding in embeddings:
                norm = math.sqrt(sum(x * x for x in embedding))
                if norm > 1e-12:
                    normalized.append([ x / norm for x in embedding ])
                else:
                    normalized.append(embedding)
            embeddings = normalized

        return [ TextEmbedding(vector) for vector in embeddings ]

@register_model_task_driver(ModelTaskType.TEXT_EMBEDDING, ModelDriverType.VLLM)
class VllmTextEmbeddingTaskDriver(VllmModelTaskDriver):
    async def _load_model(self) -> None:
        model_path = await self._provision_model(self.config.model)

        logging.info(f"Component '{self.id}': loading vLLM embedding model from '{model_path}'")

        def _load():
            from vllm import AsyncEngineArgs, AsyncLLMEngine
            from transformers import AutoTokenizer

            params: Dict[str, Any] = {
                "task": "embed",
                **self._get_model_params(self.config.model),
                **self._get_model_options(self.config),
            }

            engine_args = AsyncEngineArgs(model=model_path, **params)
            engine = AsyncLLMEngine.from_engine_args(engine_args)

            self._load_tokenizer(AutoTokenizer, model_path, params)

            return engine

        self.engine = await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await VllmTextEmbeddingTaskAction(
            self.owner,
            action,
            self,
            self.engine
        ).run(context)

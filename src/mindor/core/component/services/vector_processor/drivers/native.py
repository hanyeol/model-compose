from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import VectorProcessorComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import VectorProcessorActionConfig, SimilarityMetric, DistanceMetric, RankingMetric
from mindor.core.foundation.variable.vector import VectorValue, VectorArrayValue
from ..base import VectorProcessorDriver, VectorProcessorDriverType, register_vector_processor_driver
from ..base import ComponentActionContext
from .common import VectorProcessorAction

if TYPE_CHECKING:
    import numpy as np

class NativeVectorProcessorAction(VectorProcessorAction):
    async def _similarity(self, vectors: List[VectorValue], others: List[VectorValue], params: Dict[str, Any]) -> List[Any]:
        def _similarity() -> List[Any]:
            import numpy as np

            fn = self._similarity_fn(params["metric"])
            return [ fn(self._as_array(v), self._as_array(o)) for v, o in zip(vectors, others) ]

        return await self._run_in_executor(_similarity)

    async def _distance(self, vectors: List[VectorValue], others: List[VectorValue], params: Dict[str, Any]) -> List[Any]:
        def _distance() -> List[Any]:
            import numpy as np

            fn = self._distance_fn(params["metric"])
            return [ fn(self._as_array(v), self._as_array(o)) for v, o in zip(vectors, others) ]

        return await self._run_in_executor(_distance)

    async def _dot_product(self, vectors: List[VectorValue], others: List[VectorValue], params: Dict[str, Any]) -> List[Any]:
        def _dot_product() -> List[Any]:
            import numpy as np

            return [ float(np.dot(self._as_array(v), self._as_array(o))) for v, o in zip(vectors, others) ]

        return await self._run_in_executor(_dot_product)

    async def _top_k(self, queries: List[VectorValue], candidates: List[VectorArrayValue], params: Dict[str, Any]) -> List[Any]:
        candidates = [ await candidate.collect() for candidate in candidates ]

        def _top_k() -> List[Any]:
            import numpy as np

            k: int = params["k"]
            metric = params["metric"]

            results: List[Any] = []

            for query, candidate in zip(queries, candidates):
                if not candidate:
                    results.append([])
                    continue

                vectors = self._as_array_list(candidate)
                scores = self._score(self._as_array(query), vectors, metric)
                order = np.argsort(scores)

                if isinstance(metric, SimilarityMetric):
                    order = order[::-1]

                results.append([ { "index": int(index), "score": float(scores[index]) } for index in order[:k] ])

            return results

        return await self._run_in_executor(_top_k)

    async def _threshold_filter(self, queries: List[VectorValue], candidates: List[VectorArrayValue], params: Dict[str, Any]) -> List[Any]:
        candidates = [ await candidate.collect() for candidate in candidates ]

        def _threshold_filter() -> List[Any]:
            threshold: float = params["threshold"]
            metric = params["metric"]
            keep_higher = isinstance(metric, SimilarityMetric)

            results: List[Any] = []

            for query, candidate in zip(queries, candidates):
                if not candidate:
                    results.append([])
                    continue

                vectors = self._as_array_list(candidate)
                scores = self._score(self._as_array(query), vectors, metric)

                matches: List[Dict[str, Any]] = []

                for index, score in enumerate(scores):
                    if (score >= threshold if keep_higher else score <= threshold):
                        matches.append({ "index": index, "score": float(score) })

                results.append(matches)

            return results

        return await self._run_in_executor(_threshold_filter)

    async def _normalize(self, vectors: List[VectorValue], params: Dict[str, Any]) -> List[Any]:
        def _normalize() -> List[Any]:
            import numpy as np

            results: List[Any] = []

            for vector in vectors:
                v = self._as_array(vector)
                n = float(np.linalg.norm(v))
                results.append((v / n if n > 0 else v).tolist())

            return results

        return await self._run_in_executor(_normalize)

    async def _mean(self, batches: List[VectorArrayValue], params: Dict[str, Any]) -> List[Any]:
        batches = [ await batch.collect() for batch in batches ]

        def _mean() -> List[Any]:
            import numpy as np

            return [ self._as_native(np.mean(self._as_matrix(batch), axis=params["axis"])) for batch in batches ]

        return await self._run_in_executor(_mean)

    async def _sum(self, batches: List[VectorArrayValue], params: Dict[str, Any]) -> List[Any]:
        batches = [ await batch.collect() for batch in batches ]

        def _sum() -> List[Any]:
            import numpy as np

            return [ self._as_native(np.sum(self._as_matrix(batch), axis=params["axis"])) for batch in batches ]

        return await self._run_in_executor(_sum)

    @staticmethod
    def _as_array(value: VectorValue) -> np.ndarray:
        import numpy as np

        return np.asarray(value.values, dtype=np.float64)

    @staticmethod
    def _as_array_list(value: List[VectorValue]) -> List[np.ndarray]:
        import numpy as np

        return [ np.asarray(v.values, dtype=np.float64) for v in value ]

    @staticmethod
    def _as_matrix(value: List[VectorValue]) -> np.ndarray:
        import numpy as np

        return np.asarray([ v.values for v in value ], dtype=np.float64)

    @staticmethod
    def _as_native(value: Any) -> Any:
        import numpy as np

        if isinstance(value, np.ndarray):
            return value.tolist()

        if isinstance(value, (np.floating, np.integer)):
            return value.item()

        return value

    @staticmethod
    def _cosine(a: np.ndarray, b: np.ndarray) -> float:
        import numpy as np

        na = float(np.linalg.norm(a))
        nb = float(np.linalg.norm(b))

        if na == 0.0 or nb == 0.0:
            return 0.0

        return float(np.dot(a, b) / (na * nb))

    @staticmethod
    def _euclidean(a: np.ndarray, b: np.ndarray) -> float:
        import numpy as np

        return float(np.linalg.norm(a - b))

    @staticmethod
    def _similarity_fn(metric: SimilarityMetric):
        if metric == SimilarityMetric.COSINE:
            return NativeVectorProcessorAction._cosine
        raise ValueError(f"Unsupported similarity metric: {metric}")

    @staticmethod
    def _distance_fn(metric: DistanceMetric):
        if metric == DistanceMetric.EUCLIDEAN:
            return NativeVectorProcessorAction._euclidean
        raise ValueError(f"Unsupported distance metric: {metric}")

    @staticmethod
    def _score(query: np.ndarray, candidates: List[np.ndarray], metric: RankingMetric) -> np.ndarray:
        import numpy as np

        stacked = np.stack(candidates, axis=0)  # shape: (N, D)

        if metric == SimilarityMetric.COSINE:
            qn = np.linalg.norm(query)
            cn = np.linalg.norm(stacked, axis=1)
            denom = cn * qn
            denom[denom == 0] = 1.0
            scores = (stacked @ query) / denom
            scores[cn == 0] = 0.0

            if qn == 0:
                scores[:] = 0.0

            return scores

        if metric == DistanceMetric.EUCLIDEAN:
            return np.linalg.norm(stacked - query, axis=1)

        raise ValueError(f"Unsupported ranking metric: {metric}")

@register_vector_processor_driver(VectorProcessorDriverType.NATIVE)
class NativeVectorProcessorDriver(VectorProcessorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "numpy" ]

    async def _run(self, action: VectorProcessorActionConfig, context: ComponentActionContext) -> Any:
        return await NativeVectorProcessorAction(
            self.owner,
            action
        ).run(context)

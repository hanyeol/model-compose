from __future__ import annotations

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import Model3DAnalyzerActionConfig, Model3DAnalyzerMetric
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ....action.base import ComponentAction
from ..base import ComponentActionContext
import asyncio

class Model3DAnalyzerAction(ComponentAction):
    config: Model3DAnalyzerActionConfig

    """Driver-agnostic skeleton for model-3d-analyzer actions.

    Dispatch on `metric` is centralized here: subclasses implement each
    per-metric `_analyze_*` hook and never see the enum directly.
    """
    async def run(self, context: ComponentActionContext) -> Any:
        model_3d   = await context.render_model_3d(self.config.model_3d)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(self.config.metric, context)

        is_single_input  = not isinstance(model_3d, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(model_3d, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_models in BatchSourceIterator(model_3d, batch_size=batch_size or 1):
                    batch_results = await self._analyze_batch(batch_models, self.config.metric, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(model_3d, StreamChunkIterator) and model_3d.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Dict[str, Any]] = []
            async for batch_models in BatchSourceIterator(model_3d, batch_size=batch_size or 1):
                batch_results = await self._analyze_batch(batch_models, self.config.metric, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _analyze_batch(
        self,
        models: List[MediaSource],
        metric: Model3DAnalyzerMetric,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        return await asyncio.gather(*[
            self._analyze(metric, model, params, cancellation_token) for model in models
        ])

    async def _analyze(
        self,
        metric: Model3DAnalyzerMetric,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Dict[str, Any]:
        if metric == Model3DAnalyzerMetric.MASS_CENTER:
            return await self._analyze_mass_center(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.BOUNDS:
            return await self._analyze_bounds(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.VOLUME:
            return await self._analyze_volume(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.SURFACE_AREA:
            return await self._analyze_surface_area(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.TOPOLOGY:
            return await self._analyze_topology(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.CONNECTED_COMPONENTS:
            return await self._analyze_connected_components(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.CONVEX_HULL:
            return await self._analyze_convex_hull(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.ORIENTED_BOUNDING_BOX:
            return await self._analyze_oriented_bounding_box(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.INERTIA:
            return await self._analyze_inertia(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.MESH_QUALITY:
            return await self._analyze_mesh_quality(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.HOLE_DETECTION:
            return await self._analyze_hole_detection(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.PRINCIPAL_AXES:
            return await self._analyze_principal_axes(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.CURVATURE:
            return await self._analyze_curvature(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.POINT_DENSITY:
            return await self._analyze_point_density(source, params, cancellation_token)

        if metric == Model3DAnalyzerMetric.COLOR_STATS:
            return await self._analyze_color_stats(source, params, cancellation_token)

        raise ValueError(f"Unsupported 3D model metric: {metric}")

    async def _resolve_params(self, metric: Model3DAnalyzerMetric, context: ComponentActionContext) -> Dict[str, Any]:
        if metric == Model3DAnalyzerMetric.CURVATURE:
            radius = await context.render_scalar(self.config.radius, float)

            if radius is not None and radius <= 0.0:
                raise ValueError(f"'radius' must be > 0 when provided, got {radius}")

            return {
                "radius": radius,
            }

        if metric == Model3DAnalyzerMetric.POINT_DENSITY:
            k = await context.render_scalar(self.config.k, int)

            if k < 1:
                raise ValueError(f"'k' must be >= 1, got {k}")

            return {
                "k": k,
            }

        return {}

    @abstractmethod
    async def _analyze_mass_center(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_bounds(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_volume(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_surface_area(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_topology(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_connected_components(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_convex_hull(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_oriented_bounding_box(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_inertia(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_mesh_quality(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_hole_detection(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_principal_axes(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_curvature(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_point_density(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _analyze_color_stats(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        pass

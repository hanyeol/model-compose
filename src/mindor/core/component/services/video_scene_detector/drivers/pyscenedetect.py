from __future__ import annotations

from typing import Optional, Dict, List, Union, Callable, Any, Tuple
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import VideoSceneDetectorComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import VideoSceneDetectorActionConfig, VideoSceneDetectorType
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.logger import logging
from ....action.media import MediaInputPathResolver
from ..base import VideoSceneDetectorDriver, VideoSceneDetectorDriverType, register_video_scene_detector_driver
from ..base import ComponentActionContext
from .common import VideoSceneDetectorAction
import os

class PySceneVideoSceneDetectorAction(VideoSceneDetectorAction):
    async def _detect_batch(
        self,
        videos: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]]:
        results: List[Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]] = []

        for video in videos:
            results.append(await self._detect(
                video,
                params["detector"],
                params["threshold"],
                params["start_time"],
                params["end_time"],
                streaming,
                cancellation_token,
            ))

        return results

    async def _detect(
        self,
        video: MediaSource,
        detector: Optional[str],
        threshold: Optional[float],
        start_time: Optional[float],
        end_time: Optional[float],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]:
        input_path, spooled = await MediaInputPathResolver().resolve(video)

        def _cleanup() -> None:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

        if streaming:
            return self._stream_scenes(input_path, detector, threshold, start_time, end_time, _cleanup, cancellation_token)

        return await self._collect_scenes(input_path, detector, threshold, start_time, end_time, _cleanup, cancellation_token)

    async def _collect_scenes(
        self,
        input_path: str,
        detector: Optional[str],
        threshold: Optional[float],
        start_time: Optional[float],
        end_time: Optional[float],
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        try:
            scenes = await self._run_in_executor(
                self._detect_scenes, input_path, detector, threshold, start_time, end_time,
            )
            results: List[Dict[str, Any]] = []

            for index, (start, end) in enumerate(scenes):
                results.append({
                    "index": index,
                    "start_time": start.get_timecode(),
                    "end_time": end.get_timecode(),
                    "start_frame": start.get_frames(),
                    "end_frame": end.get_frames(),
                    "duration": (end - start).get_timecode()
                })

            return results
        finally:
            cleanup()

    async def _stream_scenes(
        self,
        input_path: str,
        detector: Optional[str],
        threshold: Optional[float],
        start_time: Optional[float],
        end_time: Optional[float],
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        try:
            scenes = await self._run_in_executor(
                self._detect_scenes, input_path, detector, threshold, start_time, end_time,
            )

            for index, (start, end) in enumerate(scenes):
                yield {
                    "index": index,
                    "start_time": start.get_timecode(),
                    "end_time": end.get_timecode(),
                    "start_frame": start.get_frames(),
                    "end_frame": end.get_frames(),
                    "duration": (end - start).get_timecode(),
                }
        finally:
            cleanup()

    def _detect_scenes(
        self,
        video: str,
        detector: Optional[str],
        threshold: Optional[float],
        start_time: Optional[float],
        end_time: Optional[float]
    ) -> List:
        from scenedetect import detect

        scene_detector = self._create_detector(detector, threshold)

        params: Dict[str, Any] = {}

        if start_time:
            params["start_time"] = start_time

        if end_time:
            params["end_time"] = end_time

        logging.debug(f"Detecting scenes in '{video}' with {type(scene_detector).__name__}")

        return detect(video, scene_detector, **params)

    def _create_detector(self, detector: Optional[str], threshold: Optional[float]) -> Any:
        detector = detector or VideoSceneDetectorType.ADAPTIVE

        if detector == VideoSceneDetectorType.CONTENT:
            from scenedetect import ContentDetector
            return ContentDetector(threshold=threshold) if threshold is not None else ContentDetector()

        if detector == VideoSceneDetectorType.ADAPTIVE:
            from scenedetect import AdaptiveDetector
            return AdaptiveDetector(adaptive_threshold=threshold) if threshold is not None else AdaptiveDetector()

        if detector == VideoSceneDetectorType.THRESHOLD:
            from scenedetect import ThresholdDetector
            return ThresholdDetector(threshold=threshold) if threshold is not None else ThresholdDetector()

        if detector == VideoSceneDetectorType.HISTOGRAM:
            from scenedetect import HistogramDetector
            return HistogramDetector(threshold=threshold) if threshold is not None else HistogramDetector()

        if detector == VideoSceneDetectorType.HASH:
            from scenedetect import HashDetector
            return HashDetector(threshold=threshold) if threshold is not None else HashDetector()

        raise ValueError(f"Unsupported detector type: {detector}")

@register_video_scene_detector_driver(VideoSceneDetectorDriverType.PYSCENEDETECT)
class PySceneVideoSceneDetectorDriver(VideoSceneDetectorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "scenedetect[opencv]" ]

    async def _run(self, action: VideoSceneDetectorActionConfig, context: ComponentActionContext) -> Any:
        return await PySceneVideoSceneDetectorAction(
            self.owner,
            action
        ).run(context)

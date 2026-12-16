from __future__ import annotations

from typing import Optional, Dict, List, Union, Callable, Any, Tuple
from collections.abc import AsyncIterator, Iterator
from mindor.dsl.schema.component import VideoFrameExtractorComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import VideoFrameExtractorActionConfig, VideoScaleMode
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.media.filename import format_filename
from mindor.core.utils.ffmpeg.codecs import get_alpha_input_decoder
from mindor.core.utils.ffmpeg.probe import probe_video
from mindor.core.utils.streamer import SyncGeneratorStreamer
from mindor.core.logger import logging
from ....action.media import MediaInputPathResolver
from ..base import VideoFrameExtractorDriver, VideoFrameExtractorDriverType, register_video_frame_extractor_driver
from ..base import ComponentActionContext
from .common import VideoFrameExtractorAction
from PIL import Image as PILImage
import asyncio, os, threading

_FRAME_QUEUE_MAXSIZE = 16

class OpenCVVideoFrameExtractorAction(VideoFrameExtractorAction):
    async def _extract_batch(
        self,
        videos: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]]:
        # In non-streaming mode each _extract offloads its cv2 loop to the
        # executor, so the batch can run concurrently on different worker
        # threads. In streaming mode each result is an AsyncIterator; the pump
        # thread starts once the caller iterates, so the batch-level speedup
        # depends on how the consumer drives the iterators.
        return await asyncio.gather(*[
            self._extract(
                video,
                params["frame_interval"],
                params["start_time"],
                params["end_time"],
                params["max_frame_count"],
                params["width"],
                params["height"],
                params["scale_mode"],
                params["filename_format"],
                streaming,
                cancellation_token,
            )
            for video in videos
        ])

    async def _extract(
        self,
        video: MediaSource,
        frame_interval: int,
        start_time: Optional[float],
        end_time: Optional[float],
        max_frame_count: Optional[int],
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
        filename_format: Optional[str],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]:
        input_path, spooled = await MediaInputPathResolver().resolve(video, default_format="mp4")

        # OpenCV's VideoCapture always returns BGR — the alpha channel is
        # dropped no matter what codec/tag the source carries. Warn once so
        # callers know to switch to the ffmpeg driver if they need alpha.
        codec, alpha_mode = await probe_video(input_path, ("codec", "alpha_mode"))

        if get_alpha_input_decoder(codec, alpha_mode) is not None:
            logging.warning(
                "OpenCV extractor drops alpha for '%s' (%s + alpha_mode=1); "
                "use the ffmpeg driver to preserve the alpha channel.",
                input_path, codec,
            )

        def _cleanup() -> None:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

        if streaming:
            return self._stream_frames(
                input_path,
                frame_interval,
                start_time,
                end_time,
                max_frame_count,
                width,
                height,
                scale_mode,
                filename_format,
                _cleanup,
                cancellation_token,
            )

        return await self._collect_frames(
            input_path,
            frame_interval,
            start_time,
            end_time,
            max_frame_count,
            width,
            height,
            scale_mode,
            filename_format,
            _cleanup,
            cancellation_token,
        )

    async def _collect_frames(
        self,
        input_path: str,
        frame_interval: int,
        start_time: Optional[float],
        end_time: Optional[float],
        max_frame_count: Optional[int],
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
        filename_format: Optional[str],
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _collect() -> List[Dict[str, Any]]:
            try:
                return list(self._extract_frames(
                    input_path,
                    frame_interval,
                    start_time,
                    end_time,
                    max_frame_count,
                    width,
                    height,
                    scale_mode,
                    filename_format,
                    None,
                ))
            finally:
                cleanup()

        return await self._run_in_executor(_collect)

    async def _stream_frames(
        self,
        input_path: str,
        frame_interval: int,
        start_time: Optional[float],
        end_time: Optional[float],
        max_frame_count: Optional[int],
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
        filename_format: Optional[str],
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        stop_event = threading.Event()
        streamer = SyncGeneratorStreamer(
            self._extract_frames(
                input_path,
                frame_interval,
                start_time,
                end_time,
                max_frame_count,
                width,
                height,
                scale_mode,
                filename_format,
                stop_event,
            ),
            asyncio.get_running_loop(),
            maxsize=_FRAME_QUEUE_MAXSIZE,
            stop_event=stop_event,
        )

        try:
            async for frame in streamer:
                yield frame
        finally:
            await streamer.aclose()
            cleanup()

    def _extract_frames(
        self,
        input_path: str,
        frame_interval: int,
        start_time: Optional[float],
        end_time: Optional[float],
        max_frame_count: Optional[int],
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
        filename_format: Optional[str],
        stop_event: Optional[threading.Event],
    ) -> Iterator[Dict[str, Any]]:
        import cv2

        capture = cv2.VideoCapture(input_path)

        if not capture.isOpened():
            raise ValueError(f"Failed to open video '{input_path}'")

        try:
            fps = capture.get(cv2.CAP_PROP_FPS) or 0.0
            total_frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

            start_frame = int(start_time * fps) if start_time is not None and fps > 0 else 0
            end_frame   = int(end_time * fps) if end_time is not None and fps > 0 else total_frame_count

            if start_frame > 0:
                capture.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

            current_frame = start_frame
            frame_count = 0

            while current_frame < end_frame:
                if stop_event is not None and stop_event.is_set():
                    break

                success, bgr_frame = capture.read()
                if not success:
                    break

                if (current_frame - start_frame) % frame_interval == 0:
                    rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)

                    if width is not None or height is not None:
                        rgb_frame = self._resize_frame(rgb_frame, width, height, scale_mode)

                    frame_count += 1
                    frame: Dict[str, Any] = {
                        "number": frame_count,
                        "image": PILImage.fromarray(rgb_frame),
                        "timestamp": (current_frame / fps) if fps > 0 else 0.0,
                    }

                    if filename_format is not None:
                        frame["filename"] = format_filename(filename_format, frame_count)

                    yield frame

                    if max_frame_count and frame_count >= max_frame_count:
                        break

                current_frame += 1
        finally:
            capture.release()

    @staticmethod
    def _resize_frame(
        frame,
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
    ):
        import cv2

        src_h, src_w = frame.shape[:2]

        if scale_mode == VideoScaleMode.STRETCH or width is None or height is None:
            target_w = width  if width  is not None else max(1, round(src_w * (height / src_h)))
            target_h = height if height is not None else max(1, round(src_h * (width  / src_w)))

            return cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)

        src_aspect    = src_w / src_h
        target_aspect = width / height

        if scale_mode == VideoScaleMode.FIT:
            # Fit inside the box preserving aspect, then center-pad to exact size.
            if src_aspect > target_aspect:
                scaled_w, scaled_h = width, max(1, round(width / src_aspect))
            else:
                scaled_w, scaled_h = max(1, round(height * src_aspect)), height

            scaled = cv2.resize(frame, (scaled_w, scaled_h), interpolation=cv2.INTER_AREA)
            pad_top    = (height - scaled_h) // 2
            pad_bottom = height - scaled_h - pad_top
            pad_left   = (width  - scaled_w) // 2
            pad_right  = width  - scaled_w - pad_left

            return cv2.copyMakeBorder(
                scaled, pad_top, pad_bottom, pad_left, pad_right,
                cv2.BORDER_CONSTANT, value=(0, 0, 0),
            )

        # FILL: cover the box preserving aspect, then center-crop.
        if src_aspect > target_aspect:
            scaled_w, scaled_h = max(1, round(height * src_aspect)), height
        else:
            scaled_w, scaled_h = width, max(1, round(width / src_aspect))

        scaled = cv2.resize(frame, (scaled_w, scaled_h), interpolation=cv2.INTER_AREA)
        crop_x = (scaled_w - width)  // 2
        crop_y = (scaled_h - height) // 2

        return scaled[crop_y:crop_y + height, crop_x:crop_x + width]

@register_video_frame_extractor_driver(VideoFrameExtractorDriverType.OPENCV)
class OpenCVVideoFrameExtractorDriver(VideoFrameExtractorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "opencv-python" ]

    async def _run(self, action: VideoFrameExtractorActionConfig, context: ComponentActionContext) -> Any:
        return await OpenCVVideoFrameExtractorAction(
            self.owner,
            action
        ).run(context)

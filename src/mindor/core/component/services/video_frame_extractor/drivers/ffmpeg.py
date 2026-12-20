from __future__ import annotations

from typing import Optional, Dict, List, Tuple, Union, Callable, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import VideoFrameExtractorComponentConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import VideoFrameExtractorActionConfig, VideoScaleMode
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.resources import save_stream_to_temporary_file
from mindor.core.foundation.streaming.image import load_image_from_bytes
from mindor.core.foundation.media.filename import format_filename
from mindor.core.utils.ffmpeg.codecs import get_alpha_input_decoder
from mindor.core.utils.ffmpeg.executable import resolve_ffmpeg_executable
from mindor.core.utils.ffmpeg.hwaccel import HWAccel, resolve_hwaccel
from mindor.core.utils.ffmpeg.probe import probe_video
from mindor.core.utils.ffmpeg.compat import resolve_vfr_sync_args
from mindor.core.utils.shell import run_subprocess, stream_subprocess
from mindor.core.logger import logging
from ....action.media import MediaInputPathResolver
from ..base import VideoFrameExtractorDriver, VideoFrameExtractorDriverType, register_video_frame_extractor_driver
from ..base import ComponentActionContext
from .common import VideoFrameExtractorAction
from PIL import Image as PILImage
import asyncio, os, re

_PTS_TIME_PATTERN = re.compile(rb"pts_time:\s*(\d+(?:\.\d+)?)")
_PNG_SIGNATURE    = b"\x89PNG\r\n\x1a\n"
_PNG_IEND_MARKER  = b"IEND\xaeB`\x82"

class FFmpegVideoFrameExtractorAction(VideoFrameExtractorAction):
    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        keyframe_only = await context.render_scalar(self.config.keyframe_only, bool)

        # Schema-level check only fires when `keyframe_only` is a concrete
        # bool; template strings ("${...}") slip past it. Repeat here so a
        # template that resolves to `frame_rate=30, keyframe_only=true` errors
        # instead of silently dropping the keyframe filter.
        if params["frame_rate"] is not None and keyframe_only:
            raise ValueError("'frame_rate' and 'keyframe_only' are mutually exclusive; set one or the other")

        params.update({
            "keyframe_only": keyframe_only,
        })

        return params

    async def _extract_batch(
        self,
        videos: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]]:
        return await asyncio.gather(*[
            self._extract(
                video,
                params["frame_interval"],
                params["frame_rate"],
                params["keyframe_only"],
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
        frame_rate: Optional[float],
        keyframe_only: bool,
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
        sync_args = await resolve_vfr_sync_args()
        input_path, spooled = await MediaInputPathResolver().resolve(video, streamable_media=[ "video" ])

        # webm/mkv can carry VP8/VP9 side-data alpha; the ffprobe check + the
        # `-c:v libvpx*` decoder override both require a file path. Force-spool
        # so alpha isn't lost when the source arrives as a pipe.
        if input_path is None and video.format and video.format.lower() in ("webm", "mkv"):
            input_path = await save_stream_to_temporary_file(video.stream, video.format)
            spooled = True

        # VP8/VP9 side-data alpha is silently dropped by the native decoder;
        # force libvpx*/libvpx-vp9 when the source carries it so extracted
        # frames keep the alpha channel. Only viable with a file input
        # (probing needs a path).
        alpha_decoder: Optional[str] = None

        if input_path is not None:
            codec, alpha_mode = await probe_video(input_path, ("codec", "alpha_mode"))
            alpha_decoder = get_alpha_input_decoder(codec, alpha_mode)

        # The alpha path pins the decoder to libvpx which the HW backends
        # don't accept, so it stays on the CPU path.
        if alpha_decoder is None:
            hwaccel = await self._resolve_hwaccel(self.owner.config.acceleration, input_path)
        else:
            hwaccel = None

        command = self._build_command(
            video=video,
            input_path=input_path,
            start_time=start_time,
            end_time=end_time,
            frame_interval=frame_interval,
            frame_rate=frame_rate,
            keyframe_only=keyframe_only,
            max_frame_count=max_frame_count,
            width=width,
            height=height,
            scale_mode=scale_mode,
            alpha_decoder=alpha_decoder,
            hwaccel=hwaccel,
            sync_args=sync_args,
        )

        logging.debug(
            "Extracting frames with ffmpeg (%s input, streaming=%s, hwaccel=%s)",
            "path" if input_path else "pipe", streaming, hwaccel.name if hwaccel else "cpu",
        )

        def _cleanup() -> None:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

        if streaming:
            return self._stream_frames(
                command, video, input_path, max_frame_count, filename_format, _cleanup, cancellation_token,
            )

        try:
            return await self._collect_frames(
                command, video, input_path, max_frame_count, filename_format, cancellation_token,
            )
        finally:
            _cleanup()

    def _build_command(
        self,
        video: MediaSource,
        input_path: Optional[str],
        start_time: Optional[float],
        end_time: Optional[float],
        frame_interval: int,
        frame_rate: Optional[float],
        keyframe_only: bool,
        max_frame_count: Optional[int],
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
        alpha_decoder: Optional[str],
        hwaccel: Optional[HWAccel],
        sync_args: List[str],
    ) -> List[str]:
        command: List[str] = [ resolve_ffmpeg_executable(), "-hide_banner", "-nostats", "-loglevel", "info" ]

        if hwaccel is not None:
            command.extend(hwaccel.input_args())

        if video.format and input_path is None:
            command.extend([ "-f", video.format ])
        if video.attrs.get("resolution"):
            command.extend([ "-s", str(video.attrs["resolution"]) ])
        if video.attrs.get("frame_rate"):
            command.extend([ "-r", str(video.attrs["frame_rate"]) ])
        if video.attrs.get("pixel_format"):
            command.extend([ "-pix_fmt", str(video.attrs["pixel_format"]) ])

        if start_time is not None:
            command.extend([ "-ss", str(start_time) ])
        if end_time is not None:
            command.extend([ "-to", str(end_time) ])

        if alpha_decoder is not None:
            command.extend([ "-c:v", alpha_decoder ])

        command.extend([ "-i", input_path if input_path is not None else "pipe:0" ])

        filters: List[str] = []

        # All subsequent filters (fps, select, showinfo) run on CPU memory, so
        # the HW-decoded frames must be downloaded first; without this, PNG
        # encoding on stdout fails on unsupported `cuda` pixel format.
        if hwaccel is not None:
            filters.append("hwdownload")
            filters.append("format=nv12")

        if frame_rate is not None:
            # `fps` resamples the source onto a uniform grid — picking the source
            # frame nearest each grid point, dropping or duplicating as needed —
            # so output timestamps are `0, 1/frame_rate, 2/frame_rate, …` regardless of the
            # source's original (possibly variable) frame rate.
            filters.append(f"fps={frame_rate}")

        if keyframe_only:
            # Chain two `select` filters when combining keyframe_only with a stride:
            # the first keeps only I-frames, and the second uses `n` (now numbering
            # the surviving keyframes 0,1,2,...) to keep every Nth. Fusing both into
            # a single `select` doesn't work because `selected_n` inside one select
            # only advances when the whole expression matches.
            filters.append("select='eq(pict_type\\,I)'")

        if frame_interval > 1:
            filters.append(f"select='not(mod(n\\,{frame_interval}))'")

        # Scale after frame selection so only the frames that survive the
        # fps/select/stride filters pay the resample cost; the 100 MB-per-frame
        # 8K problem comes from PNG-encoding full-resolution frames into memory,
        # so this is where we actually win back the memory.
        if width is not None or height is not None:
            filters.append(self._build_scale_filter(width, height, scale_mode))

        filters.append("showinfo")

        command.extend([ "-vf", ",".join(filters), *sync_args ])

        if max_frame_count is not None:
            command.extend([ "-frames:v", str(max_frame_count) ])

        command.extend([ "-f", "image2pipe", "-vcodec", "png", "pipe:1" ])

        return command

    async def _collect_frames(
        self,
        command: List[str],
        video: MediaSource,
        input_path: Optional[str],
        max_frame_count: Optional[int],
        filename_format: Optional[str],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        """Run ffmpeg to completion and return all extracted frames as a list."""
        async def _handle_stdout(reader: asyncio.StreamReader) -> List[PILImage.Image]:
            images: List[PILImage.Image] = []
            buffer = b""

            while True:
                chunk = await reader.read(65536)

                if not chunk:
                    break

                buffer += chunk

                while True:
                    image, buffer = await self._extract_frame_image(buffer)

                    if image is None:
                        break

                    images.append(image)

                    if max_frame_count and len(images) >= max_frame_count:
                        return images

            return images

        async def _handle_stderr(reader: asyncio.StreamReader) -> Tuple[List[float], bytes]:
            timestamps: List[float] = []
            error_lines: List[bytes] = []

            while True:
                line = await reader.readline()

                if not line:
                    break

                match = _PTS_TIME_PATTERN.search(line)

                if match:
                    timestamps.append(float(match.group(1)))
                else:
                    error_lines.append(line)

            return timestamps, b"".join(error_lines)

        # run_subprocess only reacts to asyncio cancellation, but our
        # CancellationToken is a threading.Event that has to be polled.
        # Wrap the ffmpeg run in a task and cancel it when the token fires;
        # run_subprocess then kills the process on its way out.
        process_task = asyncio.create_task(run_subprocess(
            command,
            video.stream if input_path is None else None,
            stdout_handler=_handle_stdout,
            stderr_handler=_handle_stderr,
        ))

        watcher_task: Optional[asyncio.Task] = None

        if cancellation_token is not None:
            async def _watch_cancellation() -> None:
                while not cancellation_token.is_cancelled():
                    if process_task.done():
                        return

                    await asyncio.sleep(0.2)

                process_task.cancel()

            watcher_task = asyncio.create_task(_watch_cancellation())

        try:
            process, images, (timestamps, error) = await process_task

            if process.returncode != 0:
                error_message = error.decode("utf-8", errors="replace") if error else ""
                raise RuntimeError(f"ffmpeg frame extraction failed (exit code {process.returncode}): {error_message}")

            frames = []

            for index, image in enumerate(images):
                frame_count = index + 1
                frame: Dict[str, Any] = {
                    "number": frame_count,
                    "image": image,
                    "timestamp": timestamps[index] if index < len(timestamps) else 0.0,
                }

                if filename_format is not None:
                    frame["filename"] = format_filename(filename_format, frame_count)

                frames.append(frame)

            return frames
        except asyncio.CancelledError:
            logging.info("Frame extraction cancelled")
            raise
        finally:
            if watcher_task is not None and not watcher_task.done():
                watcher_task.cancel()
                try:
                    await watcher_task
                except (asyncio.CancelledError, Exception):
                    pass

    async def _stream_frames(
        self,
        command: List[str],
        video: MediaSource,
        input_path: Optional[str],
        max_frame_count: Optional[int],
        filename_format: Optional[str],
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """Run ffmpeg and yield {image, timestamp} dicts as frames are decoded."""
        timestamps: asyncio.Queue = asyncio.Queue()

        async def _handle_stdout(reader: asyncio.StreamReader) -> AsyncIterator[PILImage.Image]:
            buffer = b""

            while True:
                chunk = await reader.read(65536)

                if not chunk:
                    break

                buffer += chunk

                while True:
                    image, buffer = await self._extract_frame_image(buffer)

                    if image is None:
                        break

                    yield image

        async def _handle_stderr(reader: asyncio.StreamReader) -> bytes:
            error_lines: List[bytes] = []

            while True:
                line = await reader.readline()

                if not line:
                    break

                match = _PTS_TIME_PATTERN.search(line)

                if match:
                    await timestamps.put(float(match.group(1)))
                else:
                    error_lines.append(line)

            await timestamps.put(None)  # sentinel: no more timestamps

            return b"".join(error_lines)

        frame_count = 0
        watcher_task: Optional[asyncio.Task] = None

        try:
            async with stream_subprocess(
                command,
                stdin=video.stream if input_path is None else None,
                stdout_handler=_handle_stdout,
                stderr_handler=_handle_stderr,
            ) as (process, images, error):
                if cancellation_token is not None:
                    async def _watch_cancellation() -> None:
                        while not cancellation_token.is_cancelled():
                            if process.returncode is not None:
                                return

                            await asyncio.sleep(0.2)

                        process.kill()

                    watcher_task = asyncio.create_task(_watch_cancellation())

                async for image in images:
                    timestamp = await timestamps.get()
                    frame_count += 1

                    frame: Dict[str, Any] = {
                        "number": frame_count,
                        "image": image,
                        "timestamp": timestamp if timestamp is not None else 0.0,
                    }

                    if filename_format is not None:
                        frame["filename"] = format_filename(filename_format, frame_count)

                    yield frame

                    if max_frame_count and frame_count >= max_frame_count:
                        return

            if process.returncode is not None and process.returncode != 0 and frame_count == 0:
                error_message = error.result().decode("utf-8", errors="replace") if error else ""
                raise RuntimeError(f"ffmpeg frame extraction failed (exit code {process.returncode}): {error_message}")
        finally:
            if watcher_task is not None and not watcher_task.done():
                watcher_task.cancel()
                try:
                    await watcher_task
                except (asyncio.CancelledError, Exception):
                    pass

            cleanup()

    @staticmethod
    async def _resolve_hwaccel(
        acceleration: Optional[MediaAccelerationConfig],
        input_path: Optional[str],
    ) -> Optional[HWAccel]:
        """Resolve the given acceleration config into an HWAccel plan, or
        None when the action should stay on the CPU path. Pipe inputs
        (input_path is None) skip the rotation probe, so the user takes
        responsibility for not routing rotated sources through HW."""
        if acceleration is not None:
            rotation: Optional[float] = None

            if input_path is not None:
                rotation, = await probe_video(input_path, ("rotation",))

            if rotation is None or rotation == 0.0:
                return await resolve_hwaccel(acceleration.device)

        return None

    async def _extract_frame_image(self, buffer: bytes) -> Tuple[Optional[PILImage.Image], bytes]:
        """Pull one complete PNG out of `buffer`. Returns (image, remaining_buffer).
        Returns (None, buffer) if no complete PNG is in `buffer` yet."""
        start = buffer.find(_PNG_SIGNATURE)

        if start < 0:
            return None, buffer

        end = buffer.find(_PNG_IEND_MARKER, start + len(_PNG_SIGNATURE))

        if end < 0:
            return None, buffer

        end += len(_PNG_IEND_MARKER)

        return await load_image_from_bytes(buffer[start:end]), buffer[end:]

    @staticmethod
    def _build_scale_filter(
        width: Optional[int],
        height: Optional[int],
        scale_mode: VideoScaleMode,
    ) -> str:
        # ffmpeg's `scale` filter uses -2 to mean "preserve aspect from the
        # other axis, rounded to an even number". PNG has no codec-level even
        # constraint, but -2 keeps the output usable for any downstream
        # consumer that reencodes it.
        target_w = str(width)  if width  is not None else "-2"
        target_h = str(height) if height is not None else "-2"

        if scale_mode == VideoScaleMode.STRETCH or width is None or height is None:
            # Both-axes known with STRETCH, or only one axis set: a plain
            # `scale` gives the right result — stretch to exact, or
            # aspect-preserving via -2.
            return f"scale={target_w}:{target_h}"

        if scale_mode == VideoScaleMode.FIT:
            # Fit inside the box preserving aspect, then pad to exact size.
            # `color=black@0` yields transparent pad when the source carries
            # alpha (vp8/vp9 side-data path); for opaque sources ffmpeg
            # collapses it to black, which is the expected "letterbox" look.
            return (
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black@0"
            )

        # FILL: cover the target box preserving aspect, then center-crop.
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height}"
        )

@register_video_frame_extractor_driver(VideoFrameExtractorDriverType.FFMPEG)
class FFmpegVideoFrameExtractorDriver(VideoFrameExtractorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: VideoFrameExtractorActionConfig, context: ComponentActionContext) -> Any:
        return await FFmpegVideoFrameExtractorAction(
            self.owner,
            action
        ).run(context)

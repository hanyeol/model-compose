from __future__ import annotations

from typing import Optional, Dict, List, Tuple, Union, Callable, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import VideoSceneDetectorComponentConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import VideoSceneDetectorActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.ffmpeg.hwaccel import HWAccel, resolve_hwaccel
from mindor.core.utils.ffmpeg.probe import probe_video
from mindor.core.utils.shell import run_subprocess, stream_subprocess
from mindor.core.utils.time import format_timecode
from mindor.core.utils.ffmpeg.executable import resolve_ffmpeg_executable
from mindor.core.logger import logging
from ....action.media import MediaInputPathResolver
from ..base import VideoSceneDetectorDriver, VideoSceneDetectorDriverType, register_video_scene_detector_driver
from ..base import ComponentActionContext
from .common import VideoSceneDetectorAction
import asyncio, os, re

_PTS_TIME_PATTERN = re.compile(rb"pts_time:\s*(\d+(?:\.\d+)?)")

class FFmpegVideoSceneDetectorAction(VideoSceneDetectorAction):
    async def _detect_batch(
        self,
        videos: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Union[List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]]:
        return await asyncio.gather(*[
            self._detect(
                video,
                params["detector"],
                params["threshold"],
                params["start_time"],
                params["end_time"],
                streaming,
                cancellation_token,
            )
            for video in videos
        ])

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
        resolved_threshold = threshold if threshold is not None else 0.3

        duration, frame_rate = await probe_video(input_path, ("duration", "frame_rate"))
        hwaccel = await self._resolve_hwaccel(self.owner.config.acceleration, input_path)

        command: List[str] = [ resolve_ffmpeg_executable(), "-hide_banner" ]

        if hwaccel is not None:
            command.extend(hwaccel.input_args())

        if start_time is not None:
            command.extend([ "-ss", str(start_time) ])
        if end_time is not None:
            command.extend([ "-to", str(end_time) ])

        command.extend([ "-i", input_path ])

        # The `select`+`showinfo` scene filter runs on CPU; HW-decoded frames
        # must be downloaded before them.
        scene_filter = f"select='gt(scene,{resolved_threshold})',showinfo"

        if hwaccel is not None:
            scene_filter = f"hwdownload,format=nv12,{scene_filter}"

        command.extend([ "-vf", scene_filter ])
        command.extend([ "-f", "null", "-" ])

        logging.debug(
            "Detecting scenes with ffmpeg (threshold=%s, streaming=%s, hwaccel=%s)",
            resolved_threshold, streaming, hwaccel.name if hwaccel else "cpu",
        )

        def _cleanup() -> None:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

        if streaming:
            return self._stream_scenes(command, duration, frame_rate, _cleanup, cancellation_token)

        return await self._collect_scenes(command, duration, frame_rate, _cleanup, cancellation_token)

    async def _collect_scenes(
        self,
        command: List[str],
        duration: float,
        frame_rate: float,
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        """Run ffmpeg to completion and assemble the per-video scene result."""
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
            process, _, (timestamps, error) = await process_task

            if process.returncode != 0:
                error_message = error.decode("utf-8", errors="replace") if error else ""
                raise RuntimeError(f"ffmpeg scene detection failed (exit code {process.returncode}): {error_message}")

            scenes: List[Dict[str, Any]] = []
            boundaries = [ 0.0 ] + timestamps + [ duration ]

            for index in range(len(boundaries) - 1):
                start = boundaries[index]
                end = boundaries[index + 1]
                scenes.append({
                    "index": index,
                    "start_time": format_timecode(start),
                    "end_time": format_timecode(end),
                    "start_frame": int(start * frame_rate),
                    "end_frame": int(end * frame_rate),
                    "duration": format_timecode(end - start)
                })

            return scenes
        except asyncio.CancelledError:
            logging.info("Scene detection cancelled")
            raise
        finally:
            if watcher_task is not None and not watcher_task.done():
                watcher_task.cancel()
                try:
                    await watcher_task
                except (asyncio.CancelledError, Exception):
                    pass

            cleanup()

    async def _stream_scenes(
        self,
        command: List[str],
        duration: float,
        frame_rate: float,
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken],
    ) -> AsyncIterator[Dict[str, Any]]:
        """Run ffmpeg and yield scene dicts as boundaries are detected."""
        timestamps: asyncio.Queue = asyncio.Queue()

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

        watcher_task: Optional[asyncio.Task] = None

        try:
            async with stream_subprocess(
                command,
                stderr_handler=_handle_stderr,
            ) as (process, _, error):
                if cancellation_token is not None:
                    async def _watch_cancellation() -> None:
                        while not cancellation_token.is_cancelled():
                            if process.returncode is not None:
                                return

                            await asyncio.sleep(0.2)

                        process.kill()

                    watcher_task = asyncio.create_task(_watch_cancellation())

                index = 0
                prev_boundary = 0.0

                while True:
                    timestamp = await timestamps.get()
                    end = timestamp if timestamp is not None else duration

                    yield {
                        "index": index,
                        "start_time": format_timecode(prev_boundary),
                        "end_time": format_timecode(end),
                        "start_frame": int(prev_boundary * frame_rate),
                        "end_frame": int(end * frame_rate),
                        "duration": format_timecode(end - prev_boundary),
                    }

                    if timestamp is None:
                        break

                    index += 1
                    prev_boundary = timestamp

            if process.returncode is not None and process.returncode != 0:
                error_message = error.result().decode("utf-8", errors="replace") if error else ""
                raise RuntimeError(f"ffmpeg scene detection failed (exit code {process.returncode}): {error_message}")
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

@register_video_scene_detector_driver(VideoSceneDetectorDriverType.FFMPEG)
class FFmpegVideoSceneDetectorDriver(VideoSceneDetectorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: VideoSceneDetectorActionConfig, context: ComponentActionContext) -> Any:
        return await FFmpegVideoSceneDetectorAction(
            self.owner,
            action
        ).run(context)

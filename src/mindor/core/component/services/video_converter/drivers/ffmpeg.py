from __future__ import annotations

from typing import Dict, List, Optional, Callable, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import VideoConverterComponentConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import VideoConverterActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.media.encoding import VideoAudioEncodingParams
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.resources import AsyncIterableStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.utils.ffmpeg.executable import resolve_ffmpeg_executable
from mindor.core.utils.ffmpeg.codecs import get_video_codecs_for_format
from mindor.core.utils.ffmpeg.hwaccel import HWAccel, resolve_hwaccel
from mindor.core.utils.ffmpeg.probe import probe_video
from mindor.core.utils.video import is_streamable_video_format
from mindor.core.utils.files import get_temporary_path
from mindor.core.utils.shell import run_subprocess, stream_subprocess
from mindor.core.logger import logging
from ....action.media import MediaInputPathResolver
from ..base import VideoConverterDriver, VideoConverterDriverType, register_video_converter_driver
from ..base import ComponentActionContext
from .common import VideoConverterAction
import asyncio, os

_DEFAULT_FORMAT = "mp4"

class FFmpegVideoConverterAction(VideoConverterAction):
    async def _convert_batch(
        self,
        videos: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        return await asyncio.gather(*[
            self._convert(video, params["encoding"], cancellation_token) for video in videos
        ])

    async def _convert(
        self,
        source: MediaSource,
        encoding: VideoAudioEncodingParams,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> VideoStreamResource:
        format = self._resolve_container_format(encoding)
        video, audio = encoding.video, encoding.audio
        is_gif_format = (format == "gif")

        input_path, spooled = await MediaInputPathResolver().resolve(source, streamable_media=[ "video" ])
        is_streamable_output = is_streamable_video_format(format.lower())

        video_codec = self._resolve_video_codec(encoding)
        audio_codec = self._resolve_audio_codec(encoding)

        # GIF output is a palettegen filter_complex graph that the HW decoder
        # can't feed into without extra wiring.
        if not is_gif_format:
            hwaccel = await self._resolve_hwaccel(self.owner.config.acceleration, input_path)
        else:
            hwaccel = None

        command = [ resolve_ffmpeg_executable(), "-hide_banner" ]

        if hwaccel is not None:
            command.extend(hwaccel.input_args())

        if source.format and input_path is None:
            command.extend([ "-f", source.format ])
        if source.attrs.get("resolution"):
            command.extend([ "-s", str(source.attrs["resolution"]) ])
        if source.attrs.get("frame_rate"):
            command.extend([ "-r", str(source.attrs["frame_rate"]) ])
        if source.attrs.get("pixel_format"):
            command.extend([ "-pix_fmt", str(source.attrs["pixel_format"]) ])

        command.extend([ "-i", input_path if input_path is not None else "pipe:0" ])

        if not is_gif_format:
            video_filter = self._build_video_filter(video, hwaccel)

            if video_filter is not None:
                command.extend([ "-vf", video_filter ])

        if video_codec:
            command.extend([ "-c:v", video_codec ])
        if video and video.quality is not None and not is_gif_format:
            command.extend([ "-crf", str(video.quality) ])
        elif video and video.bitrate and not is_gif_format:
            command.extend([ "-b:v", str(video.bitrate) ])
        if is_gif_format:
            # GIF has no audio track; palette filtering handles fps/resolution.
            command.extend([ "-an", "-filter_complex", self._build_gif_filter(video) ])
        else:
            if audio_codec:
                command.extend([ "-c:a", audio_codec ])

            if audio and audio.bitrate:
                command.extend([ "-b:a", str(audio.bitrate) ])

            if video and video.frame_rate is not None:
                command.extend([ "-r", str(video.frame_rate) ])

        def _cleanup() -> None:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

        logging.debug(
            "Converting video to '%s' format (%s input, %s output)",
            format,
            "path" if input_path else "pipe",
            "stream" if is_streamable_output else "file",
        )

        if is_streamable_output:
            return await self._convert_to_stream(command, source, input_path, format, _cleanup, cancellation_token)

        return await self._convert_to_file(command, source, input_path, format, _cleanup, cancellation_token)

    async def _convert_to_file(
        self,
        command: List[str],
        source: MediaSource,
        input_path: Optional[str],
        format: str,
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> VideoStreamResource:
        """Run ffmpeg to a temporary file, then return a VideoStreamResource over that file."""
        output_path = get_temporary_path(format)
        is_gif_format = (format == "gif")

        if is_gif_format:
            command = command + [ "-y", output_path ]
        else:
            command = command + [ "-movflags", "+faststart", "-y", output_path ]

        # run_subprocess only reacts to asyncio cancellation, but our
        # CancellationToken is a threading.Event that has to be polled.
        # Wrap the ffmpeg run in a task and cancel it when the token fires;
        # run_subprocess then kills the process on its way out.
        process_task = asyncio.create_task(run_subprocess(
            command,
            source.stream if input_path is None else None,
            stderr_handler=lambda r: r.read(),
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
            process, _, error = await process_task

            if process.returncode != 0:
                error_message = error.decode("utf-8", errors="replace") if error else ""
                raise RuntimeError(f"ffmpeg video conversion failed (exit code {process.returncode}): {error_message}")
        except asyncio.CancelledError:
            logging.info("Video conversion cancelled")
            raise
        finally:
            if watcher_task is not None and not watcher_task.done():
                watcher_task.cancel()
                try:
                    await watcher_task
                except (asyncio.CancelledError, Exception):
                    pass

            cleanup()

        logging.debug("Video conversion completed: '%s'", output_path)

        return VideoStreamResource(FileStreamResource(output_path, auto_delete=True), format=format)

    async def _convert_to_stream(
        self,
        command: List[str],
        source: MediaSource,
        input_path: Optional[str],
        format: str,
        cleanup: Callable[[], None],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> VideoStreamResource:
        """Run ffmpeg writing to stdout and wrap the byte stream as a VideoStreamResource."""
        command = command + [ "-f", format, "pipe:1" ]
        error: List[bytes] = []

        async def _handle_stdout(reader: asyncio.StreamReader) -> AsyncIterator[bytes]:
            while True:
                chunk = await reader.read(65536)

                if not chunk:
                    break

                yield chunk

        async def _handle_stderr(reader: asyncio.StreamReader) -> None:
            while True:
                line = await reader.readline()

                if not line:
                    break

                error.append(line)

        async def _stream() -> AsyncIterator[bytes]:
            watcher_task: Optional[asyncio.Task] = None
            try:
                async with stream_subprocess(
                    command,
                    stdin=source.stream if input_path is None else None,
                    stdout_handler=_handle_stdout,
                    stderr_handler=_handle_stderr,
                ) as (process, chunks, _):
                    if cancellation_token is not None:
                        async def _watch_cancellation() -> None:
                            while not cancellation_token.is_cancelled():
                                if process.returncode is not None:
                                    return

                                await asyncio.sleep(0.2)

                            process.kill()

                        watcher_task = asyncio.create_task(_watch_cancellation())

                    async for chunk in chunks:
                        yield chunk

                if process.returncode is not None and process.returncode != 0:
                    error_message = b"".join(error).decode("utf-8", errors="replace")
                    raise RuntimeError(f"ffmpeg video conversion failed (exit code {process.returncode}): {error_message}")
            finally:
                if watcher_task is not None and not watcher_task.done():
                    watcher_task.cancel()
                    try:
                        await watcher_task
                    except (asyncio.CancelledError, Exception):
                        pass

                cleanup()

        return VideoStreamResource(AsyncIterableStreamResource(_stream()), format=format)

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

    @staticmethod
    def _resolve_container_format(encoding: VideoAudioEncodingParams) -> str:
        if encoding.format:
            return encoding.format.lower()

        return _DEFAULT_FORMAT

    @staticmethod
    def _resolve_video_codec(encoding: VideoAudioEncodingParams) -> Optional[str]:
        if encoding.video and encoding.video.codec:
            return encoding.video.codec

        video_codec, _ = get_video_codecs_for_format(encoding.format or _DEFAULT_FORMAT)

        return video_codec

    @staticmethod
    def _resolve_audio_codec(encoding: VideoAudioEncodingParams) -> Optional[str]:
        if encoding.audio and encoding.audio.codec:
            return encoding.audio.codec

        _, audio_codec = get_video_codecs_for_format(encoding.format or _DEFAULT_FORMAT)

        return audio_codec

    @staticmethod
    def _build_gif_filter(video: Optional[Any]) -> str:
        # palettegen/paletteuse produces a much higher-quality GIF than the default
        # 256-color web palette. fps and scale go in the filter graph so they compose
        # with the palette pass, instead of being applied by ffmpeg's global -r/-s.
        steps: List[str] = []

        if video and video.frame_rate is not None:
            steps.append(f"fps={video.frame_rate}")

        if video and (video.width is not None or video.height is not None):
            # `-2` tells ffmpeg to pick the missing axis so the output stays divisible by 2.
            w = str(video.width)  if video.width  is not None else "-2"
            h = str(video.height) if video.height is not None else "-2"

            steps.append(f"scale={w}:{h}:flags=lanczos")

        prefix = ",".join(steps) + "," if steps else ""

        return f"[0:v]{prefix}split[a][b];[a]palettegen[p];[b][p]paletteuse"

    @staticmethod
    def _build_video_filter(video: Optional[Any], hwaccel: Optional[HWAccel]) -> Optional[str]:
        steps: List[str] = []

        if video and (video.width is not None or video.height is not None):
            # `-2` tells ffmpeg to pick the missing axis so the output stays
            # divisible by 2, which yuv420p encoders require.
            w = str(video.width)  if video.width  is not None else "-2"
            h = str(video.height) if video.height is not None else "-2"
            scale_name = hwaccel.scale_filter() if hwaccel is not None else "scale"
            steps.append(f"{scale_name}={w}:{h}")

        # The encoder in this driver runs on CPU (libx264 etc.), so any HW
        # decode must `hwdownload` back before encoding. Appending after the
        # optional GPU `scale_cuda` keeps the resize on the GPU and only
        # downloads the already-shrunk frame.
        if hwaccel is not None:
            steps.extend([ "hwdownload", "format=nv12" ])

        return ",".join(steps) if steps else None

@register_video_converter_driver(VideoConverterDriverType.FFMPEG)
class FFmpegVideoConverterDriver(VideoConverterDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: VideoConverterActionConfig, context: ComponentActionContext) -> Any:
        return await FFmpegVideoConverterAction(
            self.owner,
            action
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Tuple, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import VideoUpscalingModelActionConfig
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.streaming.image import load_image_from_stream, ImageStreamResource
from mindor.core.foundation.variable.image import ImageArrayValue
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.component.action.media import MediaInputPathResolver
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.utils.image import convert as convert_image
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver
from PIL import Image as PILImage
import os

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

class VideoUpscalingTaskAction(ModelTaskComponentAction):
    config: VideoUpscalingModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: VideoUpscalingModelActionConfig,
        driver: ModelTaskDriver,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver)

        self.device: Optional[torch.device] = device

    async def run(self, context: ComponentActionContext) -> Any:
        input, primary_input, is_single_input, is_streaming_input = await self._prepare_input(context)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_direct_output = not self.config.output or self.config.output == "${result}"

        if is_streaming_input:
            async def _stream_output_generator():
                async for batch_inputs in BatchSourceIterator(input, batch_size=batch_size or 1):
                    batch_results = await self._upscale_batch(batch_inputs, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(primary_input, StreamChunkIterator) and primary_input.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[VideoStreamResource] = []
            async for batch_inputs in BatchSourceIterator(input, batch_size=batch_size or 1):
                batch_results = await self._upscale_batch(batch_inputs, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Tuple[Any, ...], Any, bool, bool]:
        video = await context.render_video(self.config.video) if self.config.video is not None else None
        frames = await context.render_image_array(self.config.frames, single_as_array=True) if self.config.frames is not None else None

        if video is None and frames is None:
            raise ValueError("Either `video` or `frames` must be provided.")

        primary_input = frames if video is None else video

        is_single_input    = not isinstance(primary_input, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(primary_input, (StreamIterator, AsyncIterator))

        return (video, frames), primary_input, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        num_frames = await context.render_scalar(self.config.params.num_frames, int) if self.config.params.num_frames is not None else None
        width      = await context.render_scalar(self.config.width, int) if self.config.width is not None else None
        height     = await context.render_scalar(self.config.height, int) if self.config.height is not None else None
        frame_rate = await context.render_scalar(self.config.frame_rate, float) if self.config.frame_rate is not None else None

        return {
            "num_frames": num_frames,
            "width":      width,
            "height":     height,
            "frame_rate": frame_rate,
        }

    async def _collect_frames_from_source(
        self,
        source: Union[MediaSource, ImageArrayValue],
        num_frames: Optional[int],
        width: Optional[int],
        height: Optional[int],
    ) -> Tuple[List[PILImage.Image], Optional[float]]:
        """Decode frames from a video file or an image-array value.

        Video sources report their native fps via imageio metadata; ImageArrayValue
        inputs can't, so their slot is left None and callers fall back to the
        action's `frame_rate` when encoding.
        """
        if isinstance(source, MediaSource):
            return await self._collect_frames_from_video(source, num_frames, width, height)

        frames = await self._collect_frames_from_image_array(source, num_frames, width, height)
        return frames, None

    async def _collect_frames_from_video(
        self,
        video: MediaSource,
        num_frames: Optional[int],
        width: Optional[int],
        height: Optional[int],
    ) -> Tuple[List[PILImage.Image], Optional[float]]:
        """Return the sampled frames plus the source's native fps (when detectable).

        Callers use the fps hint to preserve the input clip's playback duration
        when the action doesn't specify one explicitly.
        """
        import imageio.v3 as iio

        path, spooled = await MediaInputPathResolver().resolve(video, detect_format=True)

        if path is None:
            raise ValueError("Input video must resolve to a filesystem path.")

        try:
            metadata = iio.immeta(path)
            fps: Optional[float] = metadata.get("fps") if isinstance(metadata, dict) else None
            frames: List[PILImage.Image] = []

            for index, array in enumerate(iio.imiter(path)):
                if num_frames is not None and index >= num_frames:
                    break

                frames.append(self._preprocess_frame(PILImage.fromarray(array), width, height))

            return frames, fps
        finally:
            if spooled and path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

    async def _collect_frames_from_image_array(
        self,
        images: ImageArrayValue,
        num_frames: Optional[int],
        width: Optional[int],
        height: Optional[int],
    ) -> List[PILImage.Image]:
        frames: List[PILImage.Image] = []

        async for image in images:
            if num_frames is not None and len(frames) >= num_frames:
                break

            if image is None:
                continue

            if isinstance(image, ImageStreamResource):
                image = await load_image_from_stream(image)

            frames.append(self._preprocess_frame(image, width, height))

        return frames

    @staticmethod
    def _preprocess_frame(
        image: PILImage.Image,
        width: Optional[int],
        height: Optional[int],
    ) -> PILImage.Image:
        return convert_image(image, width or image.width, height or image.height)

    @abstractmethod
    async def _upscale_batch(
        self,
        inputs: Tuple[Any, ...],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        pass

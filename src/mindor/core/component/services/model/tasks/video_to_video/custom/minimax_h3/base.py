from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Union, Dict, List, Tuple, Any
from mindor.dsl.schema.component import (
    ModelComponentConfig,
    ModelSubmoduleConfig,
    ModelQuantizationConfig,
    ModelQuantizationType,
    PeftAdapterConfig,
    HuggingfaceModelConfig,
)
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, MinimaxH3VideoToVideoModelActionConfig, AppliedPeftAdapterConfig
from mindor.core.foundation.package.torch import torch_requirements, torchao_int4_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.variable.image import ImageArrayValue
from mindor.core.foundation.variable.audio import AudioArrayValue
from mindor.core.foundation.variable.video import VideoArrayValue
from mindor.core.component.action.media import MediaInputPathResolver
from mindor.core.logger import logging
from .....base import ComponentActionContext, ModelTaskDriver
from ...common import VideoToVideoTaskAction
from PIL import Image as PILImage
import io, os

if TYPE_CHECKING:
    from transformers import PreTrainedModel
    import torch

# Checkpoint-specific modules that must stay in bfloat16 to preserve output quality.
# Mirrors the lists in the diffusers MiniMax-H3 docs; update when the upstream recipe changes.
_MINIMAX_H3_TRANSFORMER_SKIP_MODULES: Tuple[str, ...] = (
    "proj_in",
    "audio_proj_in",
    "context_embedder",
    "time_embedder",
    "time_proj",
    "token_refiner",
    "norm_out",
    "proj_out",
    "audio_proj_out",
)

_MINIMAX_H3_TEXT_ENCODER_SKIP_MODULES: Tuple[str, ...] = (
    "model.visual",
    "model.language_model.embed_tokens",
    "model.language_model.norm",
    "lm_head",
)

# `num_frames` constraint shared by every MiniMax-H3 workflow (t2va/fl2va/ref2va):
# the video VAE only decodes frame counts of the form 17*n + 5, and the resulting
# duration must stay between 5 and 15 seconds (124..345 frames at the fixed 24 fps).
_MINIMAX_H3_FRAME_STEP = 17
_MINIMAX_H3_FRAME_OFFSET = 5
_MINIMAX_H3_MIN_FRAMES = 124
_MINIMAX_H3_MAX_FRAMES = 345

class MinimaxH3VideoToVideoTaskAction(VideoToVideoTaskAction):
    config: MinimaxH3VideoToVideoModelActionConfig
    driver: MinimaxH3VideoToVideoBaseDriver

    def __init__(
        self,
        owner: ComponentService,
        config: MinimaxH3VideoToVideoModelActionConfig,
        driver: MinimaxH3VideoToVideoBaseDriver,
        pipeline: Any
    ):
        super().__init__(owner, config, driver)

        self.pipeline: Any = pipeline

    def _support_multiple_video_input(self) -> bool:
        # ref2va treats `video` as a shared references array, not a per-batch
        # driving clip; the batch axis flips to `prompt` upstream.
        return True

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Tuple[Any, ...], Any, bool, bool]:
        (videos, _, prompt), primary_input, is_single_input, is_streaming_input = await super()._prepare_input(context)

        negative_prompt  = await context.render_text(self.config.negative_prompt) if self.config.negative_prompt is not None else None
        reference_images = await context.render_image_array(self.config.reference_image, single_as_array=True) if self.config.reference_image is not None else None
        reference_audios = await context.render_audio_array(self.config.reference_audio, single_as_array=True) if self.config.reference_audio is not None else None

        return (prompt, negative_prompt, videos, reference_images, reference_audios), primary_input, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        num_frames      = await context.render_scalar(self.config.params.num_frames, int)
        inference_steps = await context.render_scalar(self.config.params.inference_steps, int)
        guidance_scale  = await context.render_scalar(self.config.params.guidance_scale, float)
        video_shift     = await context.render_scalar(self.config.params.video_shift, float) if self.config.params.video_shift is not None else None
        audio_shift     = await context.render_scalar(self.config.params.audio_shift, float) if self.config.params.audio_shift is not None else None

        num_frames = self._snap_num_frames(num_frames)

        params.update({
            "num_frames":      num_frames,
            "inference_steps": inference_steps,
            "guidance_scale":  guidance_scale,
            "video_shift":     video_shift,
            "audio_shift":     audio_shift,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Tuple[Any, ...],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        prompts, negative_prompts, videos, reference_images, reference_audios = inputs

        # Each reference slot is a broadcast scalar: BatchSourceIterator fills
        # the batch slot by repeating the same *ArrayValue instance (or None)
        # for every prompt, so the first entry is the whole reference set.
        videos           = videos[0]
        reference_images = reference_images[0]
        reference_audios = reference_audios[0]

        video_paths, spooled_video_paths = await self._resolve_video_paths(videos)

        try:
            references = await self._build_references(video_paths, reference_images, reference_audios)
        except Exception:
            self._cleanup_spooled(spooled_video_paths)

            raise

        def _generate() -> List[VideoStreamResource]:
            import torch

            results: List[VideoStreamResource] = []

            if params["video_shift"] is not None:
                saved_video_shift = self._apply_scheduler_shift("scheduler", params["video_shift"])
            else:
                saved_video_shift = None

            if params["audio_shift"] is not None:
                saved_audio_shift = self._apply_scheduler_shift("audio_scheduler", params["audio_shift"])
            else:
                saved_audio_shift = None

            try:
                for prompt, negative_prompt in zip(prompts, negative_prompts):
                    if params["seed"] is not None:
                        generator = torch.Generator(device=self.pipeline.device).manual_seed(params["seed"])
                    else:
                        generator = None

                    pipeline_params: Dict[str, Any] = {
                        "prompt": prompt or "",
                        "references": references,
                        "height": params["height"],
                        "width": params["width"],
                        "num_frames": params["num_frames"],
                        "num_inference_steps": params["inference_steps"],
                        "guidance_scale": params["guidance_scale"],
                        "generator": generator,
                    }

                    if negative_prompt is not None:
                        pipeline_params["negative_prompt"] = negative_prompt

                    output = self.pipeline(**pipeline_params)

                    results.append(self._encode_video_audio_to_mp4(output, params["frame_rate"]))
            finally:
                if saved_audio_shift is not None:
                    self.pipeline.audio_scheduler.set_shift(saved_audio_shift)

                if saved_video_shift is not None:
                    self.pipeline.scheduler.set_shift(saved_video_shift)

            return results

        try:
            return await self._run_in_executor(_generate)
        finally:
            self._cleanup_spooled(spooled_video_paths)

    async def _resolve_video_paths(
        self,
        videos: Optional[VideoArrayValue],
    ) -> Tuple[List[str], List[str]]:
        """Materialize each video MediaSource to a filesystem path for MiniMaxH3VideoReference.

        Returns (paths, spooled_paths) where spooled_paths is the subset the caller
        must delete; non-spooled paths come from FileStreamResources we don't own.
        """
        if videos is None:
            return [], []

        paths: List[str] = []
        spooled: List[str] = []
        resolver = MediaInputPathResolver()

        async for source in videos:
            if source is None:
                continue
            if not isinstance(source, MediaSource):
                raise ValueError(f"Expected a video MediaSource, got {type(source).__name__}.")
            path, was_spooled = await resolver.resolve(source, detect_format=True)
            if path is None:
                raise ValueError("MiniMax-H3 ref2va video input must resolve to a filesystem path.")
            paths.append(path)
            if was_spooled:
                spooled.append(path)

        return paths, spooled

    async def _build_references(
        self,
        video_paths: List[str],
        reference_images: Optional[ImageArrayValue],
        reference_audios: Optional[AudioArrayValue],
    ) -> List[Any]:
        """Wrap each reference input in the matching diffusers Reference object.

        The returned list preserves the user-given order: videos first, then images,
        then audios — matching the ``<Video N>`` / ``<Picture N>`` / ``<Audio N>``
        label order that the pipeline assigns from the ``references`` sequence.
        """
        from diffusers.modular_pipelines.minimax_h3 import (
            MiniMaxH3VideoReference,
            MiniMaxH3ImageReference,
            MiniMaxH3AudioReference,
        )

        references: List[Any] = []

        for path in video_paths:
            references.append(MiniMaxH3VideoReference.from_file(path))

        if reference_images is not None:
            async for image in reference_images:
                if image is None:
                    continue

                if not isinstance(image, PILImage.Image):
                    raise ValueError(f"Expected a PIL image reference, got {type(image).__name__}.")

                references.append(MiniMaxH3ImageReference(image))

        if reference_audios is not None:
            resolver = MediaInputPathResolver()

            async for source in reference_audios:
                if source is None:
                    continue

                if not isinstance(source, MediaSource):
                    raise ValueError(f"Expected an audio MediaSource reference, got {type(source).__name__}.")

                path, _ = await resolver.resolve(source, detect_format=True)

                if path is None:
                    raise ValueError("MiniMax-H3 ref2va audio reference must resolve to a filesystem path.")

                references.append(MiniMaxH3AudioReference.from_file(path))

        return references

    @staticmethod
    def _cleanup_spooled(paths: List[str]) -> None:
        for path in paths:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

    @staticmethod
    def _snap_num_frames(num_frames: int) -> int:
        # The video VAE only decodes frame counts of the form 17*n + 5; snap
        # upward rather than erroring so non-tuned prompts still generate a
        # valid clip.
        if num_frames < _MINIMAX_H3_MIN_FRAMES:
            num_frames = _MINIMAX_H3_MIN_FRAMES

        if num_frames > _MINIMAX_H3_MAX_FRAMES:
            raise ValueError(
                f"MiniMax-H3 supports at most {_MINIMAX_H3_MAX_FRAMES} frames (got {num_frames})."
            )

        remainder = (num_frames - _MINIMAX_H3_FRAME_OFFSET) % _MINIMAX_H3_FRAME_STEP

        if remainder != 0:
            num_frames += _MINIMAX_H3_FRAME_STEP - remainder

        if num_frames > _MINIMAX_H3_MAX_FRAMES:
            raise ValueError(
                f"MiniMax-H3: snapped num_frames {num_frames} exceeds the "
                f"{_MINIMAX_H3_MAX_FRAMES}-frame cap."
            )

        return num_frames

    def _apply_scheduler_shift(self, scheduler_attr: str, shift: float) -> Optional[float]:
        scheduler = getattr(self.pipeline, scheduler_attr, None)

        if scheduler is not None and hasattr(scheduler, "set_shift"):
            previous = getattr(scheduler.config, "shift", None) if hasattr(scheduler, "config") else None
            scheduler.set_shift(shift)

            return previous

        return None

    def _encode_video_audio_to_mp4(self, output: Any, fps: int) -> VideoStreamResource:
        """Encode a MiniMax-H3 pipeline output (joint video+audio) into an in-memory mp4."""
        import av

        video = self._extract_tensor(output, ("frames", "videos", "video", "images"))
        audio = self._extract_tensor(output, ("audios", "audio"))

        frames_np = self._video_tensor_to_uint8(video)
        audio_np, audio_rate = self._audio_tensor_to_numpy(audio)

        buffer = io.BytesIO()
        container = av.open(buffer, mode="w", format="mp4")

        try:
            height, width = int(frames_np.shape[1]), int(frames_np.shape[2])
            video_stream = container.add_stream("libx264", rate=int(fps))
            video_stream.width = width
            video_stream.height = height
            video_stream.pix_fmt = "yuv420p"
            audio_stream = None

            if audio_np is not None:
                audio_stream = container.add_stream("aac", rate=audio_rate)
                audio_stream.layout = "stereo" if audio_np.shape[0] == 2 else "mono"

            for frame in frames_np:
                av_frame = av.VideoFrame.from_ndarray(frame, format="rgb24")

                for packet in video_stream.encode(av_frame):
                    container.mux(packet)

            for packet in video_stream.encode(None):
                container.mux(packet)

            if audio_stream is not None:
                af = av.AudioFrame.from_ndarray(audio_np, format="fltp", layout=audio_stream.layout)
                af.sample_rate = audio_rate

                for packet in audio_stream.encode(af):
                    container.mux(packet)

                for packet in audio_stream.encode(None):
                    container.mux(packet)
        finally:
            container.close()

        attrs = { "frame_rate": str(fps) }

        if audio_np is not None:
            attrs["audio_sample_rate"] = str(audio_rate)

        return VideoStreamResource(buffer.getvalue(), format="mp4", attrs=attrs)

    @staticmethod
    def _extract_tensor(output: Any, candidate_keys: Tuple[str, ...]) -> Any:
        for key in candidate_keys:
            tensor = getattr(output, key, None)

            if tensor is not None:
                return tensor

            if isinstance(output, dict) and key in output and output[key] is not None:
                return output[key]

        return None

    @staticmethod
    def _video_tensor_to_uint8(video: Any):
        import numpy as np
        import torch

        tensor = video[0] if isinstance(video, (list, tuple)) else video

        if isinstance(tensor, torch.Tensor):
            tensor = tensor.detach().to("cpu")

            if tensor.ndim == 5 and tensor.shape[0] == 1:
                tensor = tensor[0]

            if tensor.ndim == 4 and tensor.shape[0] in (1, 3):
                tensor = tensor.permute(1, 2, 3, 0)

            array = tensor.numpy()
        else:
            array = np.asarray(tensor)

        if array.dtype != np.uint8:
            if array.min() < 0:
                array = (array + 1.0) / 2.0

            array = np.clip(array, 0.0, 1.0)
            array = (array * 255.0).round().astype(np.uint8)

        return array

    @staticmethod
    def _audio_tensor_to_numpy(audio: Any):
        import numpy as np
        import torch

        if audio is None:
            return None, 32000

        sample_rate = 32000
        tensor = audio

        if isinstance(audio, (list, tuple)) and audio:
            tensor = audio[0]

        if isinstance(audio, dict):
            tensor = audio.get("waveform") or audio.get("audio")
            sample_rate = int(audio.get("sample_rate", sample_rate))

        if isinstance(tensor, torch.Tensor):
            tensor = tensor.detach().to("cpu")

            if tensor.ndim == 3 and tensor.shape[0] == 1:
                tensor = tensor[0]

            if tensor.ndim == 1:
                tensor = tensor.unsqueeze(0)

            array = tensor.to(torch.float32).numpy()
        else:
            array = np.asarray(tensor, dtype=np.float32)

            if array.ndim == 1:
                array = array[np.newaxis, :]

        return array, sample_rate

class MinimaxH3VideoToVideoBaseDriver(ModelTaskDriver):
    """Shared pipeline loader for the MiniMax-H3 video-to-video (ref2va) task.

    Subclasses are the per-backend drivers; the only backend-specific
    responsibility they add is (optionally) swapping the main transformer
    blocks' attention processor after the pipeline is loaded.
    """

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        requirements: List[Union[str, Tuple[str, List[str]]]] = [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "diffusers>=0.40",
            "transformers>=4.45",
            "accelerate>=0.34",
            "safetensors>=0.4",
            "sentencepiece",
            "soundfile>=0.12",
            "imageio>=2.34",
            "imageio-ffmpeg>=0.5",
            "av>=11",
            "Pillow>=10",
            "numpy>=1.24",
            "huggingface_hub>=0.25",
        ]

        if self._has_quantization():
            requirements.append("torchao>=0.8")

        if self._has_quantization(ModelQuantizationType.INT4):
            requirements.extend(torchao_int4_requirements())

        if self.config.peft_adapter:
            requirements.append("peft")

        return requirements

    def _has_quantization(self, type: Optional[ModelQuantizationType] = None) -> bool:
        if self.config.quantization is not None:
            if type is None or self.config.quantization.type == type:
                return True

        for name in ("text_encoder", "transformer"):
            submodule = getattr(self.config, name, None)

            if submodule is not None and submodule.quantization is not None:
                if type is None or submodule.quantization.type == type:
                    return True

        return False

    async def _load_model(self) -> None:
        self.device = self._resolve_device(self.config.device)
        self.pipeline = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None

    async def _load_pipeline(self) -> Any:
        from diffusers import ComponentsManager, ModularPipeline
        import torch

        model_path = await self._provision_model(self.config.model, prefetch=True)

        text_encoder_config = self.config.text_encoder
        text_encoder_quantization = self._resolve_submodule_quantization(text_encoder_config)

        if text_encoder_config is not None or text_encoder_quantization is not None:
            text_encoder = await self._load_pretrained_text_encoder(
                text_encoder_config,
                model_path,
                text_encoder_quantization,
            )
        else:
            text_encoder = None

        transformer_config = None
        transformer_quantization = self._resolve_submodule_quantization(transformer_config)

        if transformer_config is not None or transformer_quantization is not None:
            transformer = await self._load_pretrained_transformer(
                transformer_config,
                model_path,
                transformer_quantization,
            )
        else:
            transformer = None

        peft_adapters = self.config.peft_adapter or []
        peft_adapter_paths = [ await self._provision_model(adapter.model) for adapter in peft_adapters ]

        def _load() -> Any:
            # MiniMax-H3 is distributed as Modular Diffusers blocks; pin the
            # reference-conditioning workflow (`ref2va`) so the transformer_ref
            # partition is fetched and the pipeline's declared signature accepts
            # a `references` sequence (image/video/audio).
            manager = ComponentsManager() if self.config.cpu_offload else None
            pipeline = ModularPipeline.from_pretrained(
                model_path,
                workflow="ref2va",
                components_manager=manager,
            )

            components: Dict[str, Any] = {}

            if text_encoder is not None:
                components["text_encoder"] = text_encoder

            if transformer is not None:
                components["transformer"] = transformer

            if components:
                pipeline.update_components(**components)

            pipeline.load_components(dtype=torch.bfloat16)

            if peft_adapters:
                self._attach_peft_adapters(pipeline, peft_adapters, peft_adapter_paths)

            if manager is not None:
                # ref2va needs headroom for the reference encoder stack on top of the
                # 33B Omni-Transformer; the default 3 GB margin OOMs on first forward.
                # 12 GB mirrors the upstream MiniMax-H3 docs.
                manager.enable_auto_cpu_offload(
                    device=self.device,
                    memory_reserve_margin="12GB",
                )
            else:
                pipeline = pipeline.to(self.device)

            return pipeline

        return await self._run_in_executor(_load)

    async def _load_pretrained_text_encoder(
        self,
        config: Optional[ModelSubmoduleConfig],
        model_path: str,
        quantization: Optional[ModelQuantizationConfig],
    ) -> PreTrainedModel:
        model_subfolder: Optional[str] = None

        if config is not None:
            model_path = await self._provision_model(config.model)
        else:
            model_subfolder = "text_encoder"

        def _load() -> PreTrainedModel:
            from transformers import Qwen3VLForConditionalGeneration
            import torch

            logging.info(f"Component '{self.id}': loading {Qwen3VLForConditionalGeneration.__name__} from {model_path}")

            params: Dict[str, Any] = {}

            if config is not None and config.precision is not None:
                params["torch_dtype"] = self._resolve_torch_dtype(config.precision)
            else:
                params["torch_dtype"] = torch.bfloat16

            if config is not None and config.low_cpu_mem_usage:
                params["low_cpu_mem_usage"] = True

            if model_subfolder is not None:
                params["subfolder"] = model_subfolder

            if quantization is not None:
                params["quantization_config"] = self._build_transformers_quantization_config(
                    quantization,
                    skip_modules=_MINIMAX_H3_TEXT_ENCODER_SKIP_MODULES,
                )
                params["low_cpu_mem_usage"] = True

            return Qwen3VLForConditionalGeneration.from_pretrained(model_path, **params)

        return await self._run_in_executor(_load)

    async def _load_pretrained_transformer(
        self,
        config: Optional[ModelSubmoduleConfig],
        model_path: str,
        quantization: Optional[ModelQuantizationConfig],
    ) -> Any:
        from diffusers import MiniMaxH3Transformer3DModel
        import torch

        model_subfolder: Optional[str] = None

        if config is not None:
            model_path = await self._provision_model(config.model)
        else:
            # ref2va uses the `transformer_ref` partition rather than `transformer`.
            model_subfolder = "transformer_ref"

        def _load() -> Any:
            logging.info(f"Component '{self.id}': loading {MiniMaxH3Transformer3DModel.__name__} from {model_path}")

            params: Dict[str, Any] = {}

            if config is not None and config.precision is not None:
                params["torch_dtype"] = self._resolve_torch_dtype(config.precision)
            else:
                params["torch_dtype"] = torch.bfloat16

            if config is not None and config.low_cpu_mem_usage:
                params["low_cpu_mem_usage"] = True

            if model_subfolder is not None:
                params["subfolder"] = model_subfolder

            if quantization is not None:
                params["quantization_config"] = self._build_diffusers_quantization_config(
                    quantization,
                    skip_modules=_MINIMAX_H3_TRANSFORMER_SKIP_MODULES,
                )
                params["low_cpu_mem_usage"] = True

            return MiniMaxH3Transformer3DModel.from_pretrained(model_path, **params)

        return await self._run_in_executor(_load)

    def _resolve_submodule_quantization(
        self,
        submodule: Optional[ModelSubmoduleConfig],
    ) -> Optional[ModelQuantizationConfig]:
        if submodule is not None and submodule.quantization is not None:
            return submodule.quantization

        return self.config.quantization

    def _build_diffusers_quantization_config(
        self,
        quantization: ModelQuantizationConfig,
        skip_modules: Tuple[str, ...],
    ) -> Any:
        from diffusers import TorchAoConfig

        return TorchAoConfig(
            self._build_quant_type(quantization),
            modules_to_not_convert=list(skip_modules),
        )

    def _build_transformers_quantization_config(
        self,
        quantization: ModelQuantizationConfig,
        skip_modules: Tuple[str, ...],
    ) -> Any:
        from transformers import TorchAoConfig

        return TorchAoConfig(
            self._build_quant_type(quantization),
            modules_to_not_convert=list(skip_modules),
        )

    def _build_quant_type(self, quantization: ModelQuantizationConfig) -> Any:
        # `version=2` tensors are pinnable, which group-offload with streaming requires;
        # the upstream MiniMax-H3 recipe pins the same version for int8 weight-only.
        if quantization.type == ModelQuantizationType.INT8:
            from torchao.quantization import Int8WeightOnlyConfig
            return Int8WeightOnlyConfig(version=2)

        if quantization.type == ModelQuantizationType.INT4:
            from torchao.quantization import Int4WeightOnlyConfig
            return Int4WeightOnlyConfig()

        if quantization.type == ModelQuantizationType.FP8:
            from torchao.quantization import Float8WeightOnlyConfig
            return Float8WeightOnlyConfig()

        raise ValueError(f"Unsupported quantization type: {quantization.type.value!r}.")

    def _attach_peft_adapters(
        self,
        pipeline: Any,
        adapters: List[PeftAdapterConfig],
        adapter_paths: List[str],
    ) -> None:
        if not hasattr(pipeline, "load_lora_weights"):
            raise ValueError(
                f"{type(pipeline).__name__} does not support LoRA loading; remove `peft_adapter` from the component config."
            )

        for adapter, path in zip(adapters, adapter_paths):
            load_params: Dict[str, Any] = { "adapter_name": adapter.name }

            if isinstance(adapter.model, HuggingfaceModelConfig) and adapter.model.filename:
                load_params["weight_name"] = adapter.model.filename

            logging.info(f"Component '{self.id}': loading LoRA adapter '{adapter.name}' from {path}")

            pipeline.load_lora_weights(path, **load_params)

        # Leave the adapters disabled by default; actions turn them on per request.
        if hasattr(pipeline, "disable_lora"):
            pipeline.disable_lora()

    def _apply_peft_adapters(self, adapters: List[AppliedPeftAdapterConfig]) -> None:
        names = [ adapter.name for adapter in adapters ]
        weights = [ float(adapter.weight) for adapter in adapters ]

        if hasattr(self.pipeline, "enable_lora"):
            self.pipeline.enable_lora()

        if hasattr(self.pipeline, "set_adapters"):
            self.pipeline.set_adapters(names, adapter_weights=weights)

    def _disable_peft_adapters(self) -> None:
        if hasattr(self.pipeline, "disable_lora"):
            self.pipeline.disable_lora()

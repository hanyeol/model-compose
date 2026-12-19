from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig, WanTextToVideoPreset
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, WanTextToVideoModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.flash_attn import flash_attn_requirements, flash_attn_torch_spec
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.video import VideoStreamResource
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import TextToVideoTaskAction
import io, platform

if TYPE_CHECKING:
    import torch

_WAN_T2V_TASKS: Dict[WanTextToVideoPreset, str] = {
    WanTextToVideoPreset.T2V_A14B: "t2v-A14B",
    WanTextToVideoPreset.TI2V_5B:  "ti2v-5B",
}

class WanTextToVideoTaskAction(TextToVideoTaskAction):
    config: WanTextToVideoModelActionConfig
    driver: WanTextToVideoTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: WanTextToVideoModelActionConfig,
        driver: WanTextToVideoTaskDriver,
        pipeline: Any,
        preset: WanTextToVideoPreset,
        cpu_offload: bool
    ):
        super().__init__(owner, config, driver)

        self.pipeline: Any = pipeline
        self.preset: WanTextToVideoPreset = preset
        self.cpu_offload: bool = cpu_offload

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        (prompt,), primary_input, is_single_input, is_streaming_input = await super()._prepare_input(context)

        negative_prompt = await context.render_text(self.config.negative_prompt) if self.config.negative_prompt is not None else None

        return (prompt, negative_prompt), primary_input, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        inference_steps = await context.render_scalar(self.config.params.inference_steps, int)
        guidance_scale  = await context.render_scalar(self.config.params.guidance_scale, float)
        shift           = await context.render_scalar(self.config.params.shift, float)

        params.update({
            "inference_steps": inference_steps,
            "guidance_scale":  guidance_scale,
            "shift":           shift,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        prompts, negative_prompts = inputs

        if negative_prompts is None:
            negative_prompts = [ None ] * len(prompts)

        def _generate() -> List[VideoStreamResource]:
            results: List[VideoStreamResource] = []

            for prompt, negative_prompt in zip(prompts, negative_prompts):
                video = self.pipeline.generate(
                    input_prompt=prompt,
                    size=(params["width"], params["height"]),
                    frame_num=params["num_frames"],
                    shift=params["shift"],
                    sample_solver="unipc",
                    sampling_steps=params["inference_steps"],
                    guide_scale=params["guidance_scale"],
                    n_prompt=negative_prompt or "",
                    seed=params["seed"] if params["seed"] is not None else -1,
                    offload_model=self.cpu_offload,
                )
                results.append(self._encode_video_tensor_to_mp4(video, params["frame_rate"]))

            return results

        return await self._run_in_executor(_generate)

    @staticmethod
    def _encode_video_tensor_to_mp4(video: Any, fps: int) -> VideoStreamResource:
        """Encode a (C, T, H, W) or (T, H, W, C) tensor in [-1, 1] or [0, 1] range to an in-memory mp4."""
        import imageio.v3 as iio
        import numpy as np
        import torch

        tensor = video.detach().cpu() if hasattr(video, "detach") else video

        if isinstance(tensor, torch.Tensor):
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

        buffer = io.BytesIO()
        iio.imwrite(buffer, array, extension=".mp4", fps=fps, codec="libx264")

        return VideoStreamResource(buffer.getvalue(), format="mp4", attrs={ "frame_rate": str(fps) })

class WanTextToVideoTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        # Pin the torch range to a minor with a pre-built flash-attn wheel for
        # this host (e.g. torch 2.9 on an x86_64 CUDA 12 driver, where upstream
        # has no torch 2.10 + cu12 wheel) — see hanyeol/model-compose#50.
        torch_spec = flash_attn_torch_spec("torch>=2.9,<2.11", "flash-attn==2.8.3.post1")

        return [
            *torch_requirements(torch_spec, "torchvision"),
            *flash_attn_requirements(torch_spec, "flash-attn==2.8.3.post1"),
            "diffusers",
            "transformers",
            "accelerate",
            "sentencepiece",
            "imageio",
            "imageio-ffmpeg",
            "decord2" if platform.machine() == "aarch64" else "decord",
            "librosa",
            "peft",
            "wan@git+https://github.com/Wan-Video/Wan2.2.git",
        ]

    async def _load_model(self) -> None:
        self.pipeline, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Any, torch.device]:
        from wan.configs import WAN_CONFIGS
        import wan

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        device_id = device.index if device.type == "cuda" and device.index is not None else 0
        task = _WAN_T2V_TASKS[self.config.preset]

        # Wan2.2's 24 GB recipe needs all three: `offload_model`, `t5_cpu`,
        # `convert_model_dtype`. Drop any and a 24 GB board OOMs.
        cpu_offload = bool(self.config.cpu_offload)

        def _load() -> Any:
            if self.config.preset == WanTextToVideoPreset.T2V_A14B:
                return wan.WanT2V(
                    config=WAN_CONFIGS[task],
                    checkpoint_dir=model_path,
                    device_id=device_id,
                    t5_cpu=cpu_offload,
                    convert_model_dtype=cpu_offload
                )

            if self.config.preset == WanTextToVideoPreset.TI2V_5B:
                return wan.WanTI2V(
                    config=WAN_CONFIGS[task],
                    checkpoint_dir=model_path,
                    device_id=device_id,
                    t5_cpu=cpu_offload,
                    convert_model_dtype=cpu_offload
                )

            raise ValueError(f"Unsupported Wan text-to-video preset: {self.config.preset}")

        pipeline = await self._run_in_executor(_load)

        return pipeline, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await WanTextToVideoTaskAction(
            self.owner,
            action,
            self,
            self.pipeline,
            self.config.preset,
            self.config.cpu_offload
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceModelConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, SeedVR2VideoUpscalingModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.video import VideoStreamResource, encode_frames_to_mp4
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from ..common import VideoUpscalingTaskAction
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage
import os

if TYPE_CHECKING:
    import torch

_DEFAULT_OUTPUT_FPS = 24.0

class SeedVR2VideoUpscalingTaskAction(VideoUpscalingTaskAction):
    config: SeedVR2VideoUpscalingModelActionConfig
    driver: SeedVR2VideoUpscalingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: SeedVR2VideoUpscalingModelActionConfig,
        driver: SeedVR2VideoUpscalingTaskDriver,
        runner: Any,
        ctx: Dict[str, Any],
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, device)

        self.runner: Any = runner
        self.ctx: Dict[str, Any] = ctx

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        resolution         = await context.render_scalar(self.config.params.resolution, int)
        batch_size         = await context.render_scalar(self.config.params.batch_size, int)
        uniform_batch_size = await context.render_scalar(self.config.params.uniform_batch_size, bool)
        temporal_overlap   = await context.render_scalar(self.config.params.temporal_overlap, int)
        prepend_frames     = await context.render_scalar(self.config.params.prepend_frames, int)
        color_correction   = await context.render_scalar(self.config.params.color_correction, str)
        input_noise_scale  = await context.render_scalar(self.config.params.input_noise_scale, float)
        latent_noise_scale = await context.render_scalar(self.config.params.latent_noise_scale, float)
        seed               = await context.render_scalar(self.config.params.seed, int) if self.config.params.seed is not None else 42

        # Upstream VAE constraint; the schema validator catches literal ints but
        # template-resolved values arrive here as plain Python values and must
        # still be rejected before they reach the upstream runtime.
        if batch_size < 1 or (batch_size - 1) % 4 != 0:
            raise ValueError(f"SeedVR2 batch_size must satisfy 4n+1 (1, 5, 9, 13, ...); got {batch_size}")

        params.update({
            "resolution":         resolution,
            "batch_size":         batch_size,
            "uniform_batch_size": uniform_batch_size,
            "temporal_overlap":   temporal_overlap,
            "prepend_frames":     prepend_frames,
            "color_correction":   color_correction,
            "input_noise_scale":  input_noise_scale,
            "latent_noise_scale": latent_noise_scale,
            "seed":               seed,
        })

        return params

    async def _upscale_batch(
        self,
        inputs: Tuple[Any, ...],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        videos, frames_batch = inputs
        sources = videos if videos is not None else frames_batch

        results: List[VideoStreamResource] = []

        for source in sources:
            frames, source_fps = await self._collect_frames_from_source(
                source,
                params["num_frames"],
                params["width"],
                params["height"],
            )

            if not frames:
                raise ValueError("Input source contains no decodable frames.")

            frames = await self._upscale_frames(frames, params)

            output_fps = params["frame_rate"] if params["frame_rate"] is not None else (source_fps or _DEFAULT_OUTPUT_FPS)
            results.append(encode_frames_to_mp4(
                frames=frames,
                width=frames[0].width,
                height=frames[0].height,
                fps=output_fps,
            ))

        return results

    async def _upscale_frames(
        self,
        frames: List[PILImage.Image],
        params: Dict[str, Any],
    ) -> List[PILImage.Image]:
        def _upscale() -> List[PILImage.Image]:
            import numpy as np
            import torch
            from seedvr2_videoupscaler.src.core.generation_phases import (
                encode_all_batches,
                upscale_all_batches,
                decode_all_batches,
                postprocess_all_batches,
            )
            from seedvr2_videoupscaler.src.core.generation_utils import compute_generation_info
            from seedvr2_videoupscaler.src.utils.debug import Debug

            debug = Debug(enabled=False)

            arr = np.stack([np.asarray(frame.convert("RGB")) for frame in frames])
            images = torch.from_numpy(arr).to(torch.float32).div_(255.0)

            # The upstream phase functions mutate ctx in place with per-call
            # batch metadata; shallow-copy so the driver-owned base context
            # (text embeddings, cache context, devices) survives between calls.
            ctx = dict(self.ctx)

            images, _ = compute_generation_info(
                ctx=ctx,
                images=images,
                resolution=params["resolution"],
                max_resolution=0,
                batch_size=params["batch_size"],
                uniform_batch_size=params["uniform_batch_size"],
                seed=params["seed"],
                prepend_frames=params["prepend_frames"],
                temporal_overlap=params["temporal_overlap"],
                debug=debug,
            )

            ctx = encode_all_batches(
                self.runner,
                ctx=ctx,
                images=images,
                debug=debug,
                batch_size=params["batch_size"],
                uniform_batch_size=params["uniform_batch_size"],
                seed=params["seed"],
                temporal_overlap=params["temporal_overlap"],
                resolution=params["resolution"],
                max_resolution=0,
                input_noise_scale=params["input_noise_scale"],
                color_correction=params["color_correction"],
            )

            ctx = upscale_all_batches(
                self.runner,
                ctx=ctx,
                debug=debug,
                seed=params["seed"],
                latent_noise_scale=params["latent_noise_scale"],
            )

            ctx = decode_all_batches(self.runner, ctx=ctx, debug=debug)

            ctx = postprocess_all_batches(
                ctx=ctx,
                debug=debug,
                color_correction=params["color_correction"],
                prepend_frames=params["prepend_frames"],
                temporal_overlap=params["temporal_overlap"],
                batch_size=params["batch_size"],
            )

            final = ctx["final_video"]

            if final.is_cuda or final.is_mps:
                final = final.cpu()

            final = final.clamp(0.0, 1.0).mul(255.0).round().to(torch.uint8).numpy()

            return [PILImage.fromarray(frame) for frame in final]

        return await self._run_in_executor(_upscale)

class SeedVR2VideoUpscalingTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.runner: Optional[Any] = None
        self.ctx: Optional[Dict[str, Any]] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "safetensors",
            "numpy",
            "tqdm",
            "psutil",
            "einops>=0.7.0",
            "omegaconf>=2.3.0",
            "diffusers>=0.33.1",
            "transformers",
            "peft>=0.17.0",
            "rotary_embedding_torch>=0.5.3",
            "opencv-python",
            "imageio",
            "imageio-ffmpeg",
            "huggingface_hub>=0.20,<0.26",
        ]

    async def _setup(self) -> None:
        if not is_package_installed("seedvr2_videoupscaler", revision="v2.5.23"):
            # Install the whole repo (not just `src/`) so `script_directory`,
            # `pos_emb.pt`, `neg_emb.pt`, and `configs_{3b,7b}/` resolve under
            # the installed package root — see upstream `src/utils/constants.py`.
            await install_package_from_github(
                "seedvr2_videoupscaler",
                "https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler.git",
                revision="v2.5.23",
                subdirs=[ ("seedvr2_videoupscaler", ".") ],
            )

    async def _load_model(self) -> None:
        self.runner, self.ctx, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.runner = None
        self.ctx = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, Dict[str, Any], torch.device]:
        if not isinstance(self.config.model, HuggingfaceModelConfig):
            raise ValueError("SeedVR2 requires a HuggingFace `model:` config (e.g. provider: huggingface, repository: numz/SeedVR2_comfyUI, filename: seedvr2_ema_3b_fp16.safetensors).")

        if not self.config.model.filename:
            raise ValueError("SeedVR2 `model:` must set `filename` (e.g. seedvr2_ema_3b_fp16.safetensors).")

        dit_path = await self._provision_model(self.config.model, prefetch=True)

        vae_config = self.config.model.model_copy(update={ "filename": self.config.vae })
        vae_path = await self._provision_model(vae_config, prefetch=True)

        base_cache_dir = os.path.dirname(dit_path)
        dit_filename = os.path.basename(dit_path)
        vae_filename = os.path.basename(vae_path)

        device = self._resolve_device(self.config.device)

        block_swap = int(self.config.block_swap) if isinstance(self.config.block_swap, (int, str)) else 0
        block_swap_device = self.config.block_swap_device
        attention_mode = str(self.config.attention_backend)

        vae_tile_size = int(self.config.vae_tile_size) if self.config.vae_tile_size is not None else None
        vae_tile_overlap = int(self.config.vae_tile_overlap) if isinstance(self.config.vae_tile_overlap, (int, str)) else 128

        def _load() -> Tuple[Any, Dict[str, Any]]:
            from seedvr2_videoupscaler.src.core.generation_utils import (
                setup_generation_context,
                prepare_runner,
                load_text_embeddings,
            )
            from seedvr2_videoupscaler.src.utils.debug import Debug
            import seedvr2_videoupscaler
            import torch

            debug = Debug(enabled=False)

            block_swap_config: Optional[Dict[str, Any]] = None
            if block_swap > 0:
                block_swap_config = {
                    "blocks_to_swap": block_swap,
                    "swap_io_components": False,
                }
                if block_swap_device is not None:
                    block_swap_config["offload_device"] = torch.device(block_swap_device)

            ctx = setup_generation_context(
                dit_device=device,
                vae_device=device,
                dit_offload_device=None,
                vae_offload_device=None,
                tensor_offload_device=None,
                debug=debug,
            )

            encode_tile_size = (vae_tile_size, vae_tile_size) if vae_tile_size is not None else None
            encode_tile_overlap = (vae_tile_overlap, vae_tile_overlap) if vae_tile_size is not None else None

            runner, cache_context = prepare_runner(
                dit_model=dit_filename,
                vae_model=vae_filename,
                model_dir=base_cache_dir,
                debug=debug,
                ctx=ctx,
                block_swap_config=block_swap_config,
                encode_tiled=vae_tile_size is not None,
                encode_tile_size=encode_tile_size,
                encode_tile_overlap=encode_tile_overlap,
                decode_tiled=vae_tile_size is not None,
                decode_tile_size=encode_tile_size,
                decode_tile_overlap=encode_tile_overlap,
                attention_mode=attention_mode,
            )
            ctx["cache_context"] = cache_context

            script_dir = os.path.dirname(seedvr2_videoupscaler.__file__)
            ctx["text_embeds"] = load_text_embeddings(
                script_dir,
                ctx["dit_device"],
                ctx["compute_dtype"],
                debug,
            )

            return runner, ctx

        runner, ctx = await self._run_in_executor(_load)

        return runner, ctx, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await SeedVR2VideoUpscalingTaskAction(
            self.owner,
            action,
            self,
            self.runner,
            self.ctx,
            self.device
        ).run(context)

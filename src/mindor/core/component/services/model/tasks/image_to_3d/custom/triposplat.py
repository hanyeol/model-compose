from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import TripoSplatImageTo3DModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TripoSplatImageTo3DModelActionConfig, TripoSplatOutputFormat
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import is_package_installed, install_package_from_github
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.utils.files import get_temporary_path
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import ImageTo3DTaskAction
from PIL import Image as PILImage
import os

if TYPE_CHECKING:
    import torch

class TripoSplatImageTo3DTaskAction(ImageTo3DTaskAction):
    """Single-image to 3D Gaussian Splat generation with TripoSplat.

    The pipeline consumes one PIL image per request and returns a Gaussian
    object exportable as `.ply` or `.splat`. Background removal is bundled
    via BiRefNet, so RGB inputs with cluttered backgrounds are handled
    automatically.
    """
    config: TripoSplatImageTo3DModelActionConfig
    driver: TripoSplatImageTo3DTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TripoSplatImageTo3DModelActionConfig,
        driver: TripoSplatImageTo3DTaskDriver,
        pipeline: Any,
        device: torch.device,
        cpu_offload: bool
    ):
        super().__init__(owner, config, driver)

        self.pipeline: Any = pipeline
        self.device: torch.device = device
        self.cpu_offload: bool = cpu_offload

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        steps          = await context.render_scalar(self.config.params.steps, int)
        guidance_scale = await context.render_scalar(self.config.params.guidance_scale, float)
        shift          = await context.render_scalar(self.config.params.shift, float)
        num_gaussians  = await context.render_scalar(self.config.params.num_gaussians, int)
        erode_radius   = await context.render_scalar(self.config.params.erode_radius, int)
        format         = await context.render_scalar(self.config.format, str)

        try:
            format = TripoSplatOutputFormat(format)
        except ValueError:
            raise ValueError(f"Invalid TripoSplat output format: {format}")

        if not 32768 <= num_gaussians <= 262144:
            raise ValueError(f"TripoSplat 'num_gaussians' must be in [32768, 262144]; got {num_gaussians}.")

        params.update({
            "steps":          steps,
            "guidance_scale": guidance_scale,
            "shift":          shift,
            "num_gaussians":  num_gaussians,
            "erode_radius":   erode_radius,
            "format":         format.value,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        def _generate() -> List[Model3DStreamResource]:
            return [ self._render(image, params) for (image,) in inputs ]

        return await self._run_in_executor(_generate)

    def _render(self, image: PILImage.Image, params: Dict[str, Any]) -> Model3DStreamResource:
        seed = params["seed"] if params["seed"] is not None else 42
        image = image.convert("RGBA") if image.mode != "RGBA" else image

        if self.cpu_offload:
            import torch

            num_gaussians = self.pipeline._validate_num_gaussians(params["num_gaussians"])
            generator = torch.Generator(device=self.device).manual_seed(seed)

            with torch.no_grad():
                self.pipeline.rmbg.to(self.device)
                image = self.pipeline.preprocess_image(image, erode_radius=params["erode_radius"])
                self.pipeline.rmbg.to("cpu")
                torch.cuda.empty_cache()

                self.pipeline.dinov3.to(self.device)
                self.pipeline.vae_encoder.to(self.device)
                conditioning = self.pipeline.encode_image(image, generator=generator)
                self.pipeline.dinov3.to("cpu")
                self.pipeline.vae_encoder.to("cpu")
                torch.cuda.empty_cache()

                self.pipeline.flow_model.to(self.device)
                latent = self.pipeline.sample_latent(
                    conditioning,
                    steps=params["steps"],
                    guidance_scale=params["guidance_scale"],
                    shift=params["shift"],
                    generator=generator,
                    show_progress=False,
                )["latent"]
                self.pipeline.flow_model.to("cpu")
                torch.cuda.empty_cache()

                self.pipeline.decoder.to(self.device)
                gaussian = self.pipeline.decode_latent(latent, num_gaussians=num_gaussians)
                self.pipeline.decoder.to("cpu")
                torch.cuda.empty_cache()
        else:
            gaussian, _ = self.pipeline.run(
                image,
                seed=seed,
                steps=params["steps"],
                guidance_scale=params["guidance_scale"],
                shift=params["shift"],
                num_gaussians=params["num_gaussians"],
                erode_radius=params["erode_radius"],
                show_progress=False,
            )

        format = params["format"]
        output_path = get_temporary_path(format)

        if format == TripoSplatOutputFormat.PLY.value:
            gaussian.save_ply(output_path)
        else:
            gaussian.save_splat(output_path)

        return Model3DStreamResource(
            FileStreamResource(output_path, auto_delete=True),
            format=format,
            filename=f"splat.{format}",
        )

class TripoSplatImageTo3DTaskDriver(ModelTaskDriver):
    config: TripoSplatImageTo3DModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch>=2.3", "torchvision>=0.18"),
            "numpy>=1.26,<2",
            "safetensors>=0.4",
            "tqdm",
            "huggingface_hub>=0.34.0,<1.0",
        ]

    async def _setup(self) -> None:
        if not is_package_installed("triposplat_pipeline", revision="main"):
            # TripoSplat ships `triposplat.py` and `model.py` as bare top-level
            # files without `__init__.py` or packaging metadata, so pip-install
            # isn't an option — bundle both into one package next to `mindor`.
            await install_package_from_github(
                "triposplat_pipeline",
                "https://github.com/VAST-AI-Research/TripoSplat.git",
                revision="main",
                bundle=("triposplat_pipeline", [ "triposplat.py", "model.py" ]),
            )

    async def _load_model(self) -> None:
        self.pipeline, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Any, torch.device]:
        from triposplat_pipeline.triposplat import TripoSplatPipeline

        device = self._resolve_device(self.config.device)

        # TripoSplat ships bfloat16 / fp16 weights that only load onto CUDA
        # tensors. Fail loudly here rather than crash mid-run.
        if device.type != "cuda":
            raise RuntimeError(
                f"Component '{self.id}': TripoSplat requires a CUDA device, "
                f"but resolved device is '{device.type}'. Set component.device to "
                "'cuda' or a specific 'cuda:N' index."
            )

        model_path = await self._provision_model(self.config.model, prefetch=True)

        def _load() -> Any:
            # Checkpoint subpaths inside the `VAST-AI/TripoSplat` HF repo.
            return TripoSplatPipeline(
                ckpt_path              = os.path.join(model_path, "diffusion_models/triposplat_fp16.safetensors"),
                decoder_path           = os.path.join(model_path, "vae/triposplat_vae_decoder_fp16.safetensors"),
                dinov3_path            = os.path.join(model_path, "clip_vision/dino_v3_vit_h.safetensors"),
                flux2_vae_encoder_path = os.path.join(model_path, "vae/flux2-vae.safetensors"),
                rmbg_path              = os.path.join(model_path, "background_removal/birefnet.safetensors"),
                device                 = "cpu" if self.config.cpu_offload else str(device),
            )

        pipeline = await self._run_in_executor(_load)

        return pipeline, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await TripoSplatImageTo3DTaskAction(
            self.owner,
            action,
            self,
            self.pipeline,
            self.device,
            bool(self.config.cpu_offload),
        ).run(context)

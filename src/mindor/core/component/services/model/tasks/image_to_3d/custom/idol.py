from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import IdolImageTo3DModelComponentConfig, ModelSubmoduleConfig, ModelPrecision
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, IdolImageTo3DModelActionConfig, IdolMode
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import is_package_installed, install_package_from_github
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.utils.files import get_temporary_path
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import ImageTo3DTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    import torch

_IDOL_NUM_GAUSSIANS_MIN = 32768
_IDOL_NUM_GAUSSIANS_MAX = 1048576

# idol's `dinov3_dtype` kwarg accepts only three string codes; map the generic
# ModelPrecision enum used across model-compose onto those. Precisions outside
# this set (float8, etc.) are rejected at load time.
_IDOL_IMAGE_ENCODER_DTYPE_BY_PRECISION: Dict[ModelPrecision, str] = {
    ModelPrecision.FLOAT32:  "fp32",
    ModelPrecision.FLOAT16:  "fp16",
    ModelPrecision.BFLOAT16: "bf16",
}
_IDOL_DEFAULT_IMAGE_ENCODER_DTYPE = "bf16"

class IdolImageTo3DTaskAction(ImageTo3DTaskAction):
    """Single-image to 3D Gaussian Splat generation with Idol (speridlabs).

    Each request consumes one PIL image and returns a Gaussian object
    exported as a standard 3DGS `.ply` file. Background removal and
    object framing are bundled via BiRefNet, so RGB inputs with
    cluttered backgrounds are handled automatically.
    """
    config: IdolImageTo3DModelActionConfig
    driver: IdolImageTo3DTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: IdolImageTo3DModelActionConfig,
        driver: IdolImageTo3DTaskDriver,
        pipeline: Any,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.pipeline: Any = pipeline
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        mode          = await context.render_scalar(self.config.params.mode, str)
        steps         = await context.render_scalar(self.config.params.steps, int)
        cfg_strength  = await context.render_scalar(self.config.params.cfg_strength, float)
        rescale_t     = await context.render_scalar(self.config.params.rescale_t, float)
        num_gaussians = await context.render_scalar(self.config.params.num_gaussians, int)
        crop_margin   = await context.render_scalar(self.config.params.crop_margin, float)

        try:
            mode = IdolMode(mode)
        except ValueError:
            raise ValueError(f"Invalid Idol mode: {mode}")

        if not _IDOL_NUM_GAUSSIANS_MIN <= num_gaussians <= _IDOL_NUM_GAUSSIANS_MAX:
            raise ValueError(
                f"Idol 'num_gaussians' must be in [{_IDOL_NUM_GAUSSIANS_MIN}, {_IDOL_NUM_GAUSSIANS_MAX}]; "
                f"got {num_gaussians}."
            )

        params.update({
            "mode":          mode.value,
            "steps":         steps,
            "cfg_strength":  cfg_strength,
            "rescale_t":     rescale_t,
            "num_gaussians": num_gaussians,
            "crop_margin":   crop_margin,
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
        image = image.convert("RGB") if image.mode != "RGB" else image

        generation_params: Dict[str, Any] = {
            "mode":          params["mode"],
            "seed":          seed,
            "steps":         params["steps"],
            "cfg_strength":  params["cfg_strength"],
            "rescale_t":     params["rescale_t"],
            "num_gaussians": params["num_gaussians"],
        }

        if params["crop_margin"] is not None:
            generation_params["crop_margin"] = params["crop_margin"]

        output = self.pipeline(image, **generation_params)

        output_path = get_temporary_path("ply")
        output.gaussian.save_ply(output_path)

        return Model3DStreamResource(
            FileStreamResource(output_path, auto_delete=True),
            format="ply",
            filename="splat.ply",
        )

class IdolImageTo3DTaskDriver(ModelTaskDriver):
    config: IdolImageTo3DModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        requirements: List[Union[str, Tuple[str, List[str]]]] = [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch>=2.5", "torchvision>=0.20"),
            "transformers>=4.56",
            "diffusers>=0.40",
            "accelerate>=1.0",
            "safetensors>=0.4",
            "tensordict>=0.8",
            "numpy>=1.26",
            "pillow>=10.0",
            "plyfile>=1.0",
            "tqdm>=4.66",
            "huggingface_hub>=0.34.0,<1.0",
        ]

        # The `fast` CUDA sampler pulls a fused kernel bundle; keep it off the
        # base dependency list so CPU / MPS deploys don't drag it in.
        if self.config.fast:
            requirements.append("kernels==0.19.0")

        return requirements

    async def _setup(self) -> None:
        if not is_package_installed("idol", revision="main"):
            # idol-sdk is a proper pip package but is not published on PyPI;
            # install the project root directly from the git tree.
            await install_package_from_github(
                "idol",
                "https://github.com/speridlabs/idol-sdk.git",
                revision="main",
                source_path=".",
            )

    async def _load_model(self) -> None:
        self.pipeline, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Any, torch.device]:
        from idol import IdolPipeline

        device = self._resolve_device(self.config.device)

        # Idol auto-detects CUDA / MPS / CPU, but the `fast` sampler is a
        # fused CUDA kernel path — surface the mismatch at load time.
        if self.config.fast and device.type != "cuda":
            raise RuntimeError(
                f"Component '{self.id}': Idol `fast` requires a CUDA device, "
                f"but resolved device is '{device.type}'. Set component.device to "
                "'cuda' or a specific 'cuda:N' index, or disable `fast`."
            )

        weights_dir = await self._provision_model(self.config.model, prefetch=True)

        # Translate the role-based DSL field names onto idol's internal
        # `image_encoders` dict keys (`dinov3`, `flux2_vae`). Keeps the DSL
        # surface tied to roles so future idol releases that swap the
        # underlying encoders don't force a YAML migration.
        image_encoders: Dict[str, str] = {}

        if self.config.image_encoder is not None:
            image_encoders["dinov3"] = await self._provision_model(self.config.image_encoder.model, prefetch=True)

        if self.config.vae is not None:
            image_encoders["flux2_vae"] = await self._provision_model(self.config.vae.model, prefetch=True)

        image_encoder_dtype = self._resolve_image_encoder_dtype()
        optimize = bool(self.config.optimize)
        fast = bool(self.config.fast)

        def _load() -> Any:
            pipeline = IdolPipeline(
                weights_dir=weights_dir,
                device=str(device),
                dinov3_dtype=image_encoder_dtype,
                optimize=optimize,
                image_encoders=image_encoders or None,
            )

            # The fused CUDA path is exposed as a `.fast` cached property that
            # itself is callable; swap in here so the action's call site stays
            # agnostic to which sampler is active.
            return pipeline.fast if fast else pipeline

        pipeline = await self._run_in_executor(_load)

        return pipeline, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await IdolImageTo3DTaskAction(
            self.owner,
            action,
            self,
            self.pipeline,
            self.device,
        ).run(context)

    def _resolve_image_encoder_dtype(self) -> str:
        precision = self.config.image_encoder.precision if self.config.image_encoder is not None else None

        if precision is None:
            return _IDOL_DEFAULT_IMAGE_ENCODER_DTYPE

        dtype = _IDOL_IMAGE_ENCODER_DTYPE_BY_PRECISION.get(precision)

        if dtype is None:
            raise ValueError(
                f"Component '{self.id}': Idol image_encoder.precision={precision.value!r} is not supported; "
                f"use one of {sorted(p.value for p in _IDOL_IMAGE_ENCODER_DTYPE_BY_PRECISION)}."
            )

        return dtype

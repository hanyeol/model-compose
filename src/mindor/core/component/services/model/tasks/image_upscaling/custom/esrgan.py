from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, EsrganImageUpscalingModelActionConfig
from mindor.core.foundation.package.installer import patch_installed_module_source
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import ImageUpscalingTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    from basicsr.archs.rrdbnet_arch import RRDBNet
    from torch import Tensor
    import torch

class EsrganImageUpscalingTaskAction(ImageUpscalingTaskAction):
    config: EsrganImageUpscalingModelActionConfig
    driver: EsrganImageUpscalingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: EsrganImageUpscalingModelActionConfig,
        driver: EsrganImageUpscalingTaskDriver,
        model: RRDBNet,
        device: Optional[torch.device],
        scale: int
    ):
        super().__init__(owner, config, driver, device)

        self.model: RRDBNet = model
        self.scale: int = scale

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        tile_size      = await context.render_variable(self.config.params.tile_size)
        tile_pad_size  = await context.render_variable(self.config.params.tile_pad_size)
        pre_pad_size   = await context.render_variable(self.config.params.pre_pad_size)
        half_precision = await context.render_variable(self.config.params.half_precision)

        params.update({
            "tile_size":      tile_size,
            "tile_pad_size":  tile_pad_size,
            "pre_pad_size":   pre_pad_size,
            "half_precision": half_precision,
            "scale":          self.scale,
        })

        return params

    async def _upscale_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        def _upscale() -> List[PILImage.Image]:
            import numpy as np
            import torch

            results: List[PILImage.Image] = []

            for image in images:
                image_pixels = np.array(image).astype(np.float32) / 255.0

                if len(image_pixels.shape) == 3:
                    tensor_image = torch.from_numpy(image_pixels).permute(2, 0, 1).unsqueeze(0)
                else:
                    tensor_image = torch.from_numpy(image_pixels).unsqueeze(0).unsqueeze(0)

                tensor_image = tensor_image.to(self.device)
                if params["half_precision"]:
                    tensor_image = tensor_image.half()

                if params["pre_pad_size"] > 0:
                    tensor_image = torch.nn.functional.pad(tensor_image, (0, params["pre_pad_size"], 0, params["pre_pad_size"]), mode="reflect")

                with torch.inference_mode():
                    if params["tile_size"] > 0:
                        upscaled_tensor = self._tile_process(tensor_image, params["tile_size"], params["tile_pad_size"], params["scale"])
                    else:
                        upscaled_tensor = self.model(tensor_image)

                if params["pre_pad_size"] > 0:
                    pad = params["pre_pad_size"] * params["scale"]
                    upscaled_tensor = upscaled_tensor[:, :, :-pad, :-pad]

                upscaled_tensor = upscaled_tensor.squeeze(0).clamp(0, 1).permute(1, 2, 0).cpu().float()
                upscaled_pixels = (upscaled_tensor.numpy() * 255.0).round().astype(np.uint8)

                results.append(PILImage.fromarray(upscaled_pixels))

            return results

        return await self._run_in_executor(_upscale)

    def _tile_process(self, image: Tensor, tile_size: int, tile_pad_size: int, scale: int) -> Tensor:
        """Process image in tiles with reflect-padded borders to avoid seam artifacts."""
        import torch

        _, channels, h, w = image.shape

        if tile_size >= h and tile_size >= w:
            # Image is smaller than tile size, process normally
            return self.model(image)

        # Calculate number of tiles along each axis
        h_tiles = (h + tile_size - 1) // tile_size
        w_tiles = (w + tile_size - 1) // tile_size

        # Create output tensor at upscaled resolution
        output = torch.zeros(image.shape[0], channels, h * scale, w * scale, dtype=image.dtype, device=image.device)

        for tile_row in range(h_tiles):
            for tile_col in range(w_tiles):
                # Calculate tile boundaries (no overlap, just padding around each tile)
                start_h = tile_row * tile_size
                end_h = min(start_h + tile_size, h)
                start_w = tile_col * tile_size
                end_w = min(start_w + tile_size, w)

                # Expand the tile with padding (clipped to image bounds)
                pad_start_h = max(start_h - tile_pad_size, 0)
                pad_end_h = min(end_h + tile_pad_size, h)
                pad_start_w = max(start_w - tile_pad_size, 0)
                pad_end_w = min(end_w + tile_pad_size, w)

                # Extract padded tile
                tile = image[:, :, pad_start_h:pad_end_h, pad_start_w:pad_end_w]

                # Process tile
                with torch.inference_mode():
                    upscaled_tile = self.model(tile)

                # Trim the padded borders from the upscaled tile
                trim_top    = (start_h - pad_start_h) * scale
                trim_left   = (start_w - pad_start_w) * scale
                trim_bottom = trim_top  + (end_h - start_h) * scale
                trim_right  = trim_left + (end_w - start_w) * scale
                upscaled_tile = upscaled_tile[:, :, trim_top:trim_bottom, trim_left:trim_right]

                # Place result in output tensor
                out_start_h = start_h * scale
                out_start_w = start_w * scale
                out_end_h = end_h * scale
                out_end_w = end_w * scale
                output[:, :, out_start_h:out_end_h, out_start_w:out_end_w] = upscaled_tile

        return output

class EsrganImageUpscalingTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[RRDBNet] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "basicsr",
        ]

    async def _load_model(self) -> None:
        self.model, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[RRDBNet, torch.device]:
        # basicsr 1.4.2 imports `torchvision.transforms.functional_tensor`, which
        # torchvision 0.17+ no longer ships; patch the installed file in place
        # before the first basicsr import. Doing this inline rather than in
        # `_setup` matters because `model-compose run` bypasses `_setup`.
        patch_installed_module_source(
            "basicsr",
            "data/degradations.py",
            [
                (
                    "from torchvision.transforms.functional_tensor import rgb_to_grayscale",
                    "from torchvision.transforms.functional import rgb_to_grayscale"
                ),
            ],
        )

        from basicsr.archs.rrdbnet_arch import RRDBNet

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        def _load() -> RRDBNet:
            model = RRDBNet(
                num_in_ch=3,
                num_out_ch=3,
                num_feat=64,
                num_block=23,
                num_grow_ch=32,
                scale=self.config.scale
            )

            self._load_model_checkpoint(model, model_path)

            model = model.to(device)
            model.eval()

            return model

        model = await self._run_in_executor(_load)

        return model, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await EsrganImageUpscalingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
            self.config.scale
        ).run(context)

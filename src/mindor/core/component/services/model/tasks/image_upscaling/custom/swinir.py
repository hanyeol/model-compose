from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import SwinIRImageUpscalingModelComponentConfig, SwinIRVariant
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, SwinIRImageUpscalingModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.package.installer import patch_installed_module_source
from mindor.core.foundation.package.torch import torch_requirements
from ..common import ImageUpscalingTaskAction
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from basicsr.archs.swinir_arch import SwinIR
    from torch import Tensor
    import torch

_VARIANT_PARAMS: Dict[SwinIRVariant, Dict[str, Any]] = {
    SwinIRVariant.CLASSICAL_SR: dict(
        in_chans=3,
        img_size=64,
        window_size=8,
        img_range=1.0,
        depths=[ 6, 6, 6, 6, 6, 6 ],
        embed_dim=180,
        num_heads=[ 6, 6, 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="pixelshuffle",
        resi_connection="1conv",
    ),

    SwinIRVariant.LIGHTWEIGHT_SR: dict(
        in_chans=3,
        img_size=64,
        window_size=8,
        img_range=1.0,
        depths=[ 6, 6, 6, 6 ],
        embed_dim=60,
        num_heads=[ 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="pixelshuffledirect",
        resi_connection="1conv",
    ),

    SwinIRVariant.REAL_SR_MEDIUM: dict(
        in_chans=3,
        img_size=64,
        window_size=8,
        img_range=1.0,
        depths=[ 6, 6, 6, 6, 6, 6 ],
        embed_dim=180,
        num_heads=[ 6, 6, 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="nearest+conv",
        resi_connection="1conv",
    ),

    SwinIRVariant.REAL_SR_LARGE: dict(
        in_chans=3,
        img_size=64,
        window_size=8,
        img_range=1.0,
        depths=[ 6, 6, 6, 6, 6, 6, 6, 6, 6 ],
        embed_dim=240,
        num_heads=[ 8, 8, 8, 8, 8, 8, 8, 8, 8 ],
        mlp_ratio=2,
        upsampler="nearest+conv",
        resi_connection="3conv",
    ),

    SwinIRVariant.GRAY_DN: dict(
        in_chans=1,
        img_size=128,
        window_size=8,
        img_range=1.0,
        depths=[ 6, 6, 6, 6, 6, 6 ],
        embed_dim=180,
        num_heads=[ 6, 6, 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="",
        resi_connection="1conv",
    ),

    SwinIRVariant.COLOR_DN: dict(
        in_chans=3,
        img_size=128,
        window_size=8,
        img_range=1.0,
        depths=[ 6, 6, 6, 6, 6, 6 ],
        embed_dim=180,
        num_heads=[ 6, 6, 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="",
        resi_connection="1conv",
    ),

    SwinIRVariant.JPEG_CAR: dict(
        in_chans=1,
        img_size=126,
        window_size=7,
        img_range=255.0,
        depths=[ 6, 6, 6, 6, 6, 6 ],
        embed_dim=180,
        num_heads=[ 6, 6, 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="",
        resi_connection="1conv",
    ),

    SwinIRVariant.COLOR_JPEG_CAR: dict(
        in_chans=3,
        img_size=126,
        window_size=7,
        img_range=255.0,
        depths=[ 6, 6, 6, 6, 6, 6 ],
        embed_dim=180,
        num_heads=[ 6, 6, 6, 6, 6, 6 ],
        mlp_ratio=2,
        upsampler="",
        resi_connection="1conv",
    ),
}

class SwinIRImageUpscalingTaskAction(ImageUpscalingTaskAction):
    config: SwinIRImageUpscalingModelActionConfig
    driver: SwinIRImageUpscalingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: SwinIRImageUpscalingModelActionConfig,
        driver: SwinIRImageUpscalingTaskDriver,
        model: SwinIR,
        device: Optional[torch.device],
        scale: int,
        window_size: int
    ):
        super().__init__(owner, config, driver, device)

        self.model: SwinIR = model
        self.scale: int = scale
        self.window_size: int = window_size

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        tile_size    = await context.render_variable(self.config.params.tile_size)
        tile_overlap = await context.render_variable(self.config.params.tile_overlap)

        params.update({
            "tile_size":    tile_size,
            "tile_overlap": tile_overlap,
            "scale":        self.scale,
            "window_size":  self.window_size,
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

                with torch.no_grad():
                    if params["tile_size"] > 0:
                        upscaled_tensor = self._tile_process(tensor_image, params["tile_size"], params["tile_overlap"], params["scale"], params["window_size"])
                    else:
                        upscaled_tensor = self._upscale_tile(tensor_image, params["window_size"], params["scale"])

                upscaled_tensor = upscaled_tensor.squeeze(0).permute(1, 2, 0).cpu()
                upscaled_pixels = (upscaled_tensor.numpy() * 255.0).clip(0, 255).astype(np.uint8)

                results.append(PILImage.fromarray(upscaled_pixels))

            return results

        return await self._run_in_executor(_upscale)

    def _upscale_tile(self, tile: Tensor, window_size: int, scale: int) -> Tensor:
        # SwinIR's window attention reshapes (h, w) into (h/ws, ws, w/ws, ws) blocks
        # and errors out when the sides aren't multiples of window_size; basicsr's
        # arch doesn't auto-pad in forward, so pad here and crop the scaled result.
        import torch

        _, _, h, w = tile.shape
        pad_h = (window_size - h % window_size) % window_size
        pad_w = (window_size - w % window_size) % window_size

        if pad_h or pad_w:
            tile = torch.nn.functional.pad(tile, (0, pad_w, 0, pad_h), mode="reflect")

        output = self.model(tile)

        return output[:, :, :h * scale, :w * scale]

    def _tile_process(self, image: Tensor, tile_size: int, tile_overlap: int, scale: int, window_size: int) -> Tensor:
        """Process image in tiles with overlap for SwinIR."""
        import torch

        _, _, h, w = image.shape

        if tile_size >= h and tile_size >= w:
            return self._upscale_tile(image, window_size, scale)

        stride = tile_size - tile_overlap

        h_tiles = (h - tile_overlap + stride - 1) // stride
        w_tiles = (w - tile_overlap + stride - 1) // stride

        output = torch.zeros(image.shape[0], image.shape[1], h * scale, w * scale).to(image.device)

        for tile_row in range(h_tiles):
            for tile_col in range(w_tiles):
                start_h = tile_row * stride
                end_h = min(start_h + tile_size, h)
                start_w = tile_col * stride
                end_w = min(start_w + tile_size, w)

                tile = image[:, :, start_h:end_h, start_w:end_w]

                with torch.no_grad():
                    upscaled_tile: Tensor = self._upscale_tile(tile, window_size, scale)

                out_start_h = start_h * scale
                out_end_h = end_h * scale
                out_start_w = start_w * scale
                out_end_w = end_w * scale

                if tile_row > 0 or tile_col > 0:
                    overlap_h = tile_overlap * scale if tile_row > 0 else 0
                    overlap_w = tile_overlap * scale if tile_col > 0 else 0

                    if overlap_h > 0:
                        blend_start_h = out_start_h
                        blend_end_h = out_start_h + overlap_h
                        output[:, :, blend_start_h:blend_end_h, out_start_w:out_end_w] = \
                            (output[:, :, blend_start_h:blend_end_h, out_start_w:out_end_w] +
                             upscaled_tile[:, :, :overlap_h, :]) / 2
                        upscaled_tile = upscaled_tile[:, :, overlap_h:, :]
                        out_start_h += overlap_h

                    if overlap_w > 0:
                        blend_start_w = out_start_w
                        blend_end_w = out_start_w + overlap_w
                        output[:, :, out_start_h:out_end_h, blend_start_w:blend_end_w] = \
                            (output[:, :, out_start_h:out_end_h, blend_start_w:blend_end_w] +
                             upscaled_tile[:, :, :, :overlap_w]) / 2
                        upscaled_tile = upscaled_tile[:, :, :, overlap_w:]
                        out_start_w += overlap_w

                tile_h, tile_w = upscaled_tile.shape[2], upscaled_tile.shape[3]
                output[:, :, out_start_h:out_start_h+tile_h, out_start_w:out_start_w+tile_w] = upscaled_tile

        return output

class SwinIRImageUpscalingTaskDriver(ModelTaskDriver):
    config: SwinIRImageUpscalingModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[SwinIR] = None
        self.device: Optional[torch.device] = None

    @property
    def window_size(self) -> int:
        if self.config.window_size is None:
            return _VARIANT_PARAMS[self.config.variant]["window_size"]

        return self.config.window_size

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

    async def _load_pretrained_model(self) -> Tuple[SwinIR, torch.device]:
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

        from basicsr.archs.swinir_arch import SwinIR

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        def _load() -> SwinIR:
            model = SwinIR(**self._get_model_params())

            # Official SwinIR real-world SR checkpoints ship weights under "params_ema"
            # (see JingyunLiang/SwinIR main_test_swinir.py); other variants use "params".
            self._load_model_checkpoint(
                model,
                model_path,
                state_dict_keys=[ "params_ema", "params", "state_dict" ]
            )

            model = model.to(device)
            model.eval()

            return model

        model = await self._run_in_executor(_load)

        return model, device

    def _get_model_params(self) -> Dict[str, Any]:
        params = dict(_VARIANT_PARAMS[self.config.variant])
        params["upscale"] = self.config.scale
        params["window_size"] = self.window_size

        return params

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await SwinIRImageUpscalingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
            self.config.scale,
            self.window_size
        ).run(context)

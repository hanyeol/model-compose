from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Mapping, Any
from mindor.dsl.schema.component import SwinIRImageUpscalingModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, SwinIRImageUpscalingModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.package.installer import patch_installed_module_source
from mindor.core.foundation.package.torch import torch_requirements
from ..common import ImageUpscalingTaskAction
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage
import math, re

if TYPE_CHECKING:
    from basicsr.archs.swinir_arch import SwinIR
    from torch import Tensor
    import torch

class SwinIRCheckpointInspector:
    """Derive SwinIR constructor arguments from a loaded state_dict.

    Every architecture parameter except `img_range` is derivable from the
    tensor shapes and key layout. `img_range` is 255 when `window_size`
    is 7 (JPEG restoration variants) and 1.0 otherwise.
    """

    def __init__(self, state_dict: Mapping[str, "Tensor"]):
        self._state_dict: Mapping[str, "Tensor"] = state_dict

    def inspect(self) -> Dict[str, Any]:
        depths                 = self._inspect_depths()
        embed_dim, in_chans    = self._inspect_embed_shape()
        num_heads, window_size = self._inspect_attention(len(depths))
        img_size               = self._inspect_img_size(window_size)
        mlp_ratio              = self._inspect_mlp_ratio(embed_dim)
        resi_connection        = self._inspect_resi_connection()
        upsampler, upscale     = self._inspect_upsampler(embed_dim, in_chans)

        return {
            "in_chans":        in_chans,
            "img_size":        img_size,
            "window_size":     window_size,
            "img_range":       255.0 if window_size == 7 else 1.0,
            "depths":          depths,
            "embed_dim":       embed_dim,
            "num_heads":       num_heads,
            "mlp_ratio":       mlp_ratio,
            "upsampler":       upsampler,
            "resi_connection": resi_connection,
            "upscale":         upscale,
        }

    def _inspect_depths(self) -> List[int]:
        # norm1.weight is present in every residual block; scan layer/block indices.
        block_indices: Dict[int, List[int]] = {}

        for key in self._state_dict:
            match = re.match(r"^layers\.(\d+)\.residual_group\.blocks\.(\d+)\.norm1\.weight$", key)

            if match:
                layer_idx, block_idx = int(match.group(1)), int(match.group(2))
                block_indices.setdefault(layer_idx, []).append(block_idx)

        return [ len(block_indices[i]) for i in range(len(block_indices)) ]

    def _inspect_embed_shape(self) -> Tuple[int, int]:
        # conv_first.weight: (embed_dim, in_chans, 3, 3)
        embed_dim, in_chans = self._state_dict["conv_first.weight"].shape[:2]

        return int(embed_dim), int(in_chans)

    def _inspect_attention(self, layer_count: int) -> Tuple[List[int], int]:
        # relative_position_bias_table: ((2 * window_size - 1) ** 2, num_heads) per block.
        num_heads: List[int] = []
        window_size = 0

        for layer_idx in range(layer_count):
            bias_key = f"layers.{layer_idx}.residual_group.blocks.0.attn.relative_position_bias_table"
            bias_rows, heads = self._state_dict[bias_key].shape

            if window_size == 0:
                window_size = (int(math.isqrt(int(bias_rows))) + 1) // 2

            num_heads.append(int(heads))

        return num_heads, window_size

    def _inspect_img_size(self, window_size: int) -> int:
        # attn_mask is a persistent buffer on shifted blocks with shape (num_windows, window_size^2, window_size^2).
        attn_mask_key = next((key for key in self._state_dict if key.endswith(".attn_mask")), None)

        if attn_mask_key is None:
            return window_size * 8

        num_windows = int(self._state_dict[attn_mask_key].shape[0])

        return window_size * int(math.isqrt(num_windows))

    def _inspect_mlp_ratio(self, embed_dim: int) -> int:
        # mlp.fc1.weight: (embed_dim * mlp_ratio, embed_dim)
        fc1_out = int(self._state_dict["layers.0.residual_group.blocks.0.mlp.fc1.weight"].shape[0])

        return fc1_out // embed_dim

    def _inspect_resi_connection(self) -> str:
        return "3conv" if "layers.0.conv.0.weight" in self._state_dict else "1conv"

    def _inspect_upsampler(self, embed_dim: int, in_chans: int) -> Tuple[str, int]:
        if "conv_up1.weight" in self._state_dict:
            upscale = 4 if "conv_up2.weight" in self._state_dict else 2

            return "nearest+conv", upscale

        has_upsample_conv = any(re.match(r"^upsample\.\d+\.weight$", key) for key in self._state_dict)

        if has_upsample_conv and "conv_before_upsample.0.weight" in self._state_dict:
            # Each step: Conv(num_feat, step_scale**2 * num_feat) + PixelShuffle(step_scale).
            first_out, first_in = self._state_dict["upsample.0.weight"].shape[:2]
            step_scale = int(math.isqrt(int(first_out) // int(first_in)))
            step_count = sum(1 for key in self._state_dict if re.match(r"^upsample\.\d+\.weight$", key))

            return "pixelshuffle", step_scale ** step_count

        if has_upsample_conv:
            # Single Conv(num_feat, scale**2 * num_out_ch) + PixelShuffle(scale).
            out_ch = int(self._state_dict["upsample.0.weight"].shape[0])

            return "pixelshuffledirect", int(math.isqrt(out_ch // in_chans))

        return "", 1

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
                        blend_end_h   = out_start_h + overlap_h

                        existing_region = output[:, :, blend_start_h:blend_end_h, out_start_w:out_end_w]
                        tile_region     = upscaled_tile[:, :, :overlap_h, :]
                        output[:, :, blend_start_h:blend_end_h, out_start_w:out_end_w] = (existing_region + tile_region) / 2

                        upscaled_tile = upscaled_tile[:, :, overlap_h:, :]
                        out_start_h += overlap_h

                    if overlap_w > 0:
                        blend_start_w = out_start_w
                        blend_end_w   = out_start_w + overlap_w

                        existing_region = output[:, :, out_start_h:out_end_h, blend_start_w:blend_end_w]
                        tile_region     = upscaled_tile[:, :, :, :overlap_w]
                        output[:, :, out_start_h:out_end_h, blend_start_w:blend_end_w] = (existing_region + tile_region) / 2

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
        self.scale: Optional[int] = None
        self.window_size: Optional[int] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "basicsr",
        ]

    async def _setup(self) -> None:
        # basicsr 1.4.2 imports `torchvision.transforms.functional_tensor`, which
        # torchvision 0.17+ no longer ships; patch the installed file in place.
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

    async def _load_model(self) -> None:
        self.model, self.scale, self.window_size, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.scale = None
        self.window_size = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[SwinIR, int, int, torch.device]:
        from basicsr.archs.swinir_arch import SwinIR
        import torch

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        def _load() -> Tuple[SwinIR, int, int]:
            # Official SwinIR real-world SR checkpoints ship weights under "params_ema"
            # (see JingyunLiang/SwinIR main_test_swinir.py); other variants use "params".
            checkpoint = torch.load(model_path, map_location="cpu")
            state_dict = self._get_state_dict_from_checkpoint(
                checkpoint,
                state_dict_keys=[ "params_ema", "params", "state_dict" ],
            )
            model_params = SwinIRCheckpointInspector(state_dict).inspect()

            model = SwinIR(**model_params)
            model.load_state_dict(state_dict, strict=True)
            model = model.to(device)
            model.eval()

            return model, int(model_params["upscale"]), int(model_params["window_size"])

        model, scale, window_size = await self._run_in_executor(_load)

        return model, scale, window_size, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await SwinIRImageUpscalingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
            self.scale,
            self.window_size
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Optional, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig, LdsrImageUpscalingModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from ....base import ComponentActionContext, ModelTaskDriver
from ....base.huggingface.diffusion import HuggingfaceDiffusionPipelineTaskDriver
from ..common import ImageUpscalingTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from diffusers import DiffusionPipeline, LDMSuperResolutionPipeline
    import torch

class LdsrImageUpscalingTaskAction(ImageUpscalingTaskAction):
    config: LdsrImageUpscalingModelActionConfig
    driver: LdsrImageUpscalingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: LdsrImageUpscalingModelActionConfig,
        driver: LdsrImageUpscalingTaskDriver,
        pipeline: LDMSuperResolutionPipeline,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, device)

        self.pipeline: LDMSuperResolutionPipeline = pipeline

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        inference_steps   = await context.render_scalar(self.config.params.inference_steps, int)
        eta               = await context.render_scalar(self.config.params.eta, float)
        downsample_method = await context.render_variable(self.config.params.downsample_method)
        seed              = await context.render_scalar(self.config.params.seed, int)

        params.update({
            "inference_steps":   inference_steps,
            "eta":               eta,
            "downsample_method": downsample_method,
            "seed":              seed,
        })

        return params

    async def _upscale_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        def _upscale() -> List[PILImage.Image]:
            import torch

            generator: Optional[torch.Generator] = None

            _images = images
            if params["downsample_method"] is not None:
                _images = [ self._downsample_image(image, params["downsample_method"]) for image in _images ]

            if params["seed"] is not None:
                generator = torch.Generator(device=self.device).manual_seed(params["seed"])

            results: List[PILImage.Image] = []

            for image in _images:
                result = self.pipeline(
                    image=image,
                    num_inference_steps=params["inference_steps"],
                    eta=params["eta"],
                    generator=generator,
                )
                results.append(result.images[0])

            return results

        return await self._run_in_executor(_upscale)

class LdsrImageUpscalingTaskDriver(HuggingfaceDiffusionPipelineTaskDriver[None]):
    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        return super()._get_setup_requirements()

    def _get_pipeline_class(self, method: None) -> Type[DiffusionPipeline]:
        from diffusers import LDMSuperResolutionPipeline
        return LDMSuperResolutionPipeline

    def _get_accelerated_dtype(self) -> torch.dtype:
        import torch
        return torch.float16

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await LdsrImageUpscalingTaskAction(
            self.owner,
            action,
            self,
            self.pipelines[None],
            self.device
        ).run(context)

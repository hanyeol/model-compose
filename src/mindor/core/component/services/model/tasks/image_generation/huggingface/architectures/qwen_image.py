from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Optional, Tuple, Dict, List, Any
from collections.abc import AsyncIterator

from mindor.dsl.schema.action import ModelActionConfig, ImageGenerationActionMethod
from mindor.dsl.schema.component.common import ComponentRunConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.foundation.variable.image import collect_images
from mindor.core.foundation.cancellation import CancellationToken
from .....base import ComponentActionContext, ComponentService, ModelTaskDriver
from ..base import HuggingfaceImageGenerationTaskAction, HuggingfaceImageGenerationBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from diffusers import DiffusionPipeline
    import torch

class QwenImageHuggingfaceImageGenerationGenerateAction(HuggingfaceImageGenerationTaskAction):
    driver: QwenImageHuggingfaceImageGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config,
        driver: QwenImageHuggingfaceImageGenerationTaskDriver,
        pipeline,
        device,
        controlnet_count: int = 0,
        text_encoder_component: Optional[ComponentService] = None,
        text_encoder_call: Optional[ComponentRunConfig] = None,
    ):
        super().__init__(owner, config, driver, pipeline, device, controlnet_count)

        self.text_encoder_component: Optional[ComponentService] = text_encoder_component
        self.text_encoder_call: Optional[ComponentRunConfig] = text_encoder_call
        self._context: Optional[ComponentActionContext] = None

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        prompt          = await context.render_text(self.config.prompt)
        negative_prompt = await context.render_variable(self.config.negative_prompt)
        image           = await context.render_image_array(self.config.image, single_as_array=True)

        # External TE needs the live ComponentActionContext to register the batch
        # as `${prompt}` / `${negative_prompt}` sources. Context is not an iterable
        # source, so passing it through BatchSourceIterator would collapse it into
        # a one-element list; stash it on the instance (one request = one action).
        self._context = context

        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(prompt, (StreamIterator, AsyncIterator))

        return (prompt, negative_prompt, image), prompt, is_single_input, is_streaming_input

    async def _resolve_pipeline_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_pipeline_params(context)

        true_cfg_scale = await context.render_scalar(self.config.params.true_cfg_scale, float)
        sigmas         = await context.render_variable(self.config.params.sigmas)

        if sigmas is not None and len(sigmas) != params["num_inference_steps"]:
            raise ValueError(
                f"`sigmas` length ({len(sigmas)}) must equal `inference_steps` ({params['num_inference_steps']})."
            )

        params.update({
            "true_cfg_scale": true_cfg_scale,
        })

        if sigmas is not None:
            params["sigmas"] = sigmas

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        prompts, negative_prompts, images = inputs

        if all(value is None for value in negative_prompts):
            negative_prompts = None

        if all(value is None for value in images):
            images = None

        if images is not None:
            images = await collect_images(images)

        prompt_embeds: Optional[Dict[str, Any]] = None

        if self.text_encoder_component is not None:
            prompt_embeds = await self._encode_prompts_externally(
                self._context,
                list(prompts),
                list(negative_prompts) if negative_prompts is not None else None,
            )

        def _generate() -> List[PILImage.Image]:
            if images is not None:
                # QwenImage21Pipeline treats `image` as one flat condition set shared across
                # the whole batch, so per-prompt condition images require one call per prompt.
                results: List[PILImage.Image] = []

                for index, prompt in enumerate(prompts):
                    pipeline_params: Dict[str, Any] = {
                        **params["pipeline"],
                        "image": images[index],
                    }

                    if prompt_embeds is not None:
                        self._apply_prompt_embeds_slice(pipeline_params, prompt_embeds, index)
                    else:
                        pipeline_params["prompt"] = [ prompt ]

                        if negative_prompts is not None:
                            pipeline_params["negative_prompt"] = [ negative_prompts[index] ]

                    results.extend(self._process_pipeline(pipeline_params, params, cancellation_token))

                return results
            else:
                pipeline_params: Dict[str, Any] = {
                    **params["pipeline"],
                }

                if prompt_embeds is not None:
                    pipeline_params.update(prompt_embeds)
                else:
                    pipeline_params["prompt"] = list(prompts)

                    if negative_prompts is not None:
                        pipeline_params["negative_prompt"] = list(negative_prompts)

                return self._process_pipeline(pipeline_params, params, cancellation_token)

        return await self._run_in_executor(_generate)

    async def _encode_prompts_externally(
        self,
        context: ComponentActionContext,
        prompts: List[str],
        negative_prompts: Optional[List[Optional[str]]],
    ) -> Dict[str, Any]:
        """Register the current batch as sources (`${prompt}`, `${negative_prompt}`)
        so the user-declared `text_encoder.input` template resolves against
        this batch, then delegate encoding to the external vision-text-encoding
        component.
        """
        context.register_source("prompt", prompts)

        if negative_prompts is not None:
            context.register_source("negative_prompt", negative_prompts)

        input = await context.render_variable(self.text_encoder_call.input)
        response = await self.text_encoder_component.run(
            self.text_encoder_call.action,
            context.run_id,
            input,
        )

        result: Dict[str, Any] = {
            "prompt_embeds":      response["prompt_embeds"],
            "prompt_embeds_mask": response["prompt_embeds_mask"],
        }

        if "negative_prompt_embeds" in response:
            result["negative_prompt_embeds"]      = response["negative_prompt_embeds"]
            result["negative_prompt_embeds_mask"] = response["negative_prompt_embeds_mask"]

        return result

    @staticmethod
    def _apply_prompt_embeds_slice(
        pipeline_params: Dict[str, Any],
        prompt_embeds: Dict[str, Any],
        index: int,
    ) -> None:
        pipeline_params["prompt_embeds"]      = prompt_embeds["prompt_embeds"][index : index + 1]
        pipeline_params["prompt_embeds_mask"] = prompt_embeds["prompt_embeds_mask"][index : index + 1]

        if "negative_prompt_embeds" in prompt_embeds:
            pipeline_params["negative_prompt_embeds"]      = prompt_embeds["negative_prompt_embeds"][index : index + 1]
            pipeline_params["negative_prompt_embeds_mask"] = prompt_embeds["negative_prompt_embeds_mask"][index : index + 1]

class QwenImageHuggingfaceImageGenerationTaskDriver(HuggingfaceImageGenerationBaseDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self._text_encoder_component: Optional[ComponentService] = None

    def _get_torch_requirements(self) -> List[str]:
        # Qwen3-VL text encoder's processor lazily loads Qwen3VLVideoProcessor,
        # which pulls in torchvision.
        return torch_requirements("torch", "torchvision")

    def _get_transformers_requirements(self) -> List[str]:
        # Qwen3-VL text encoder requires transformers >= 5.17 per the model card.
        return [ "transformers>=5.17" ]

    def _get_diffusers_requirements(self) -> List[str]:
        return [ "diffusers>=0.41.0" ]

    def _get_pipeline_class(self, method: Optional[ImageGenerationActionMethod]) -> Type[DiffusionPipeline]:
        if method is None or method == ImageGenerationActionMethod.GENERATE:
            from diffusers import QwenImage21Pipeline
            return QwenImage21Pipeline

        raise ValueError(f"Inpainting is not supported for architecture: qwen-image")

    def _get_accelerated_dtype(self) -> torch.dtype:
        import torch
        return torch.bfloat16

    def _get_quantizable_components(self) -> List[str]:
        # text_encoder is Qwen3-VL (~7B); quantizing it is the biggest single VRAM win after the transformer.
        return [ "transformer", "text_encoder" ]

    async def _load_model(self) -> None:
        if self.config.text_encoder is not None:
            self._text_encoder_component = self.owner.create_component(self.config.text_encoder.component)

        await super()._load_model()

    async def _unload_model(self) -> None:
        self._text_encoder_component = None
        await super()._unload_model()

    async def _load_pipeline_submodules(self, device: torch.device, dtype: torch.dtype) -> Dict[str, Any]:
        submodules = await super()._load_pipeline_submodules(device, dtype)

        if self.config.text_encoder is not None:
            # The external vision-text-encoding component produces prompt_embeds
            # directly, so the pipeline never needs its bundled text encoder or
            # tokenizer — skip loading them to free the VRAM they would occupy.
            submodules["text_encoder"] = None
            submodules["tokenizer"]    = None

        return submodules

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == ImageGenerationActionMethod.GENERATE:
            return await QwenImageHuggingfaceImageGenerationGenerateAction(
                self.owner,
                action,
                self,
                self.pipelines.get(action.method),
                self.device,
                self._get_controlnet_count(),
                text_encoder_component=self._text_encoder_component,
                text_encoder_call=self.config.text_encoder,
            ).run(context)

        raise ValueError(f"Inpainting is not supported for architecture: qwen-image")

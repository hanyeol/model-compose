from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Union, Dict, List, Tuple, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import (
    ModelActionConfig,
    ImageGenerationActionMethod,
    MingImageImageGenerationModelActionConfig,
    MingImageImageGenerationModelGenerateActionConfig,
    MingImageImageGenerationModelEditActionConfig,
    MingImageImageGenerationModelDecomposeActionConfig,
)
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.variable.image import collect_images, convert_images
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.logger import logging
from .....base import ComponentActionContext, ModelTaskDriver
from ...common import ImageGenerationTaskAction
from PIL import Image as PILImage
import os, tempfile

if TYPE_CHECKING:
    import torch

class MingImageImageGenerationTaskAction(ImageGenerationTaskAction):
    config: MingImageImageGenerationModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: MingImageImageGenerationModelActionConfig,
        model: Any,
        processor: Any,
        device: Optional[torch.device],
    ):
        super().__init__(owner, config, device)

        self.model: Any = model
        self.processor: Any = processor

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        width             = await context.render_scalar(self.config.width, int)
        height            = await context.render_scalar(self.config.height, int)
        num_return_images = await context.render_scalar(self.config.num_return_images, int)
        seed              = await context.render_scalar(self.config.seed, int) if self.config.seed is not None else None
        inference_steps   = await context.render_scalar(self.config.params.inference_steps, int)
        guidance_scale    = await context.render_scalar(self.config.params.guidance_scale, float)

        params.update({
            "width":             width,
            "height":            height,
            "num_return_images": num_return_images,
            "seed":              seed,
            "inference_steps":   inference_steps,
            "guidance_scale":    guidance_scale,
        })

        return params

class MingImageImageGenerationGenerateAction(MingImageImageGenerationTaskAction):
    config: MingImageImageGenerationModelGenerateActionConfig

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        prompt = await context.render_text(self.config.prompt)

        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(prompt, (StreamIterator, AsyncIterator))

        return (prompt,), prompt, is_single_input, is_streaming_input

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        (prompts,) = inputs

        def _generate() -> List[PILImage.Image]:
            results: List[PILImage.Image] = []

            # Ming-Image produces one image per `model.generate` call; replicate
            # the call per prompt and per `num_return_images` with staggered seeds.
            for prompt in prompts:
                for index in range(max(1, params["num_return_images"])):
                    messages = [
                        {
                            "role": "HUMAN",
                            "content": [
                                { "type": "text", "text": prompt or "" }
                            ]
                        }
                    ]
                    text = self.processor.apply_chat_template(messages, add_generation_prompt=True)
                    images_, videos_, _ = self.processor.process_vision_info(messages)

                    inputs_ = self.processor(
                        text=[ text ],
                        images=images_,
                        videos=videos_,
                        return_tensors="pt",
                        image_gen_highres=max(params["width"], params["height"]),
                        image_gen_aspect_ratio=(params["width"], params["height"]),
                    ).to(self.model.device)

                    generate_params: Dict[str, Any] = {
                        **inputs_,
                        "image_gen":             True,
                        "image_gen_task":        "text-to-image",
                        "image_gen_steps":       params["inference_steps"],
                        "image_gen_cfg":         params["guidance_scale"],
                        "num_frames_per_prompt": 1,
                    }

                    if params["seed"] is not None:
                        generate_params["image_gen_seed"] = params["seed"] + index

                    output = self.model.generate(**generate_params)

                    if isinstance(output, PILImage.Image):
                        results.append(output)
                    else:
                        results.extend(output)

            return results

        return await self._run_in_executor(_generate)

class MingImageImageGenerationEditAction(MingImageImageGenerationTaskAction):
    config: MingImageImageGenerationModelEditActionConfig

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        prompt = await context.render_text(self.config.prompt)
        images = await context.render_image_array(self.config.image, single_as_array=True)

        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(prompt, (StreamIterator, AsyncIterator))

        return (prompt, images), prompt, is_single_input, is_streaming_input

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        prompts, images = inputs
        # `render_image_array(single_as_array=True)` returns an `ImageArrayValue`
        # unit per batch item (each a PIL list after `collect()`); materialize
        # them out of the async loop so the executor closure stays sync.
        images = await collect_images(images)

        def _generate() -> List[PILImage.Image]:
            results: List[PILImage.Image] = []

            # The upstream processor only accepts filesystem paths for `type: image`
            # entries, so reference images are materialized to a temp dir for the
            # duration of the call.
            with tempfile.TemporaryDirectory() as tmp:
                for prompt, images_ in zip(prompts, images):
                    images_ = convert_images(images_, "RGB")

                    image_path = os.path.join(tmp, "reference.png")
                    images_[0].save(image_path)

                    for index in range(max(1, params["num_return_images"])):
                        messages = [
                            {
                                "role": "HUMAN",
                                "content": [
                                    { "type": "image", "image": image_path },
                                    { "type": "text",  "text":  prompt or "" },
                                ],
                            }
                        ]
                        text = self.processor.apply_chat_template(messages, add_generation_prompt=True)
                        images_, videos_, _ = self.processor.process_vision_info(messages)

                        inputs_ = self.processor(
                            text=[text],
                            images=images_,
                            videos=videos_,
                            return_tensors="pt",
                            image_gen_highres=max(params["width"], params["height"]),
                            image_gen_aspect_ratio=(params["width"], params["height"]),
                            image_gen_ref_images=images_,
                        ).to(self.model.device)

                        generate_params: Dict[str, Any] = {
                            **inputs_,
                            "image_gen":             True,
                            "image_gen_task":        "image-edit",
                            "image_gen_steps":       params["inference_steps"],
                            "image_gen_cfg":         params["guidance_scale"],
                            "num_frames_per_prompt": 1,
                        }

                        if params["seed"] is not None:
                            generate_params["image_gen_seed"] = params["seed"] + index

                        output = self.model.generate(**generate_params)

                        if isinstance(output, PILImage.Image):
                            results.append(output)
                        else:
                            results.extend(output)

            return results

        return await self._run_in_executor(_generate)

class MingImageImageGenerationDecomposeAction(MingImageImageGenerationTaskAction):
    config: MingImageImageGenerationModelDecomposeActionConfig

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        prompt = await context.render_text(self.config.prompt)
        images = await context.render_image_array(self.config.image, single_as_array=True)

        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(prompt, (StreamIterator, AsyncIterator))

        return (prompt, images), prompt, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        num_layers = await context.render_scalar(self.config.params.num_layers, int)

        params.update({
            "num_layers": num_layers,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        prompts, images = inputs
        images = await collect_images(images)

        def _generate() -> List[PILImage.Image]:
            results: List[PILImage.Image] = []

            # `layer-decompose` returns `num_layers + 1` images per prompt
            # (base composite first, then each extracted layer in order); the
            # whole stack is flattened into the batch output.
            with tempfile.TemporaryDirectory() as tmp:
                for prompt, images_ in zip(prompts, images):
                    images_ = convert_images(images_, "RGB")

                    image_path = os.path.join(tmp, "reference.png")
                    images_[0].save(image_path)

                    messages = [
                        {
                            "role": "HUMAN",
                            "content": [
                                { "type": "image", "image": image_path },
                                { "type": "text",  "text":  prompt or "" },
                            ],
                        }
                    ]
                    text = self.processor.apply_chat_template(messages, add_generation_prompt=True)
                    images_, videos_, _ = self.processor.process_vision_info(messages)

                    inputs_ = self.processor(
                        text=[text],
                        images=images_,
                        videos=videos_,
                        return_tensors="pt",
                        image_gen_highres=max(params["width"], params["height"]),
                        image_gen_aspect_ratio=(params["width"], params["height"]),
                        image_gen_ref_images=images_,
                    ).to(self.model.device)

                    generate_params: Dict[str, Any] = {
                        **inputs_,
                        "image_gen":             True,
                        "image_gen_task":        "layer-decompose",
                        "image_gen_steps":       params["inference_steps"],
                        "image_gen_cfg":         params["guidance_scale"],
                        "num_frames_per_prompt": params["num_layers"] + 1,
                    }

                    if params["seed"] is not None:
                        generate_params["image_gen_seed"] = params["seed"]

                    output = self.model.generate(**generate_params)

                    if isinstance(output, PILImage.Image):
                        results.append(output)
                    else:
                        results.extend(output)

            return results

        return await self._run_in_executor(_generate)

class MingImageImageGenerationTaskDriver(ModelTaskDriver):
    """Driver for the Ming-Image family (e.g. `inclusionAI/Ming-Image-0.2-Design`).

    Ming-Image is a custom multimodal DiT distributed as a repo-code checkpoint
    (``BailingMM2NativeForConditionalGeneration``). The driver wraps it under
    the standard `image-generation` task so workflows can reuse the shared
    prompt / width / seed interface for the three upstream tasks the checkpoint
    exposes: text-to-image, image-edit, and layer-decompose.
    """

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.processor: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *torch_requirements("torch", "torchvision"),
            "transformers>=4.49",
            "accelerate>=0.34",
            "safetensors>=0.4",
            "sentencepiece",
            "Pillow>=10",
            "numpy>=1.24",
            "huggingface_hub>=0.25",
        ]

    async def _load_model(self) -> None:
        self.device = self._resolve_device(self.config.device)
        self.model, self.processor = await self._load_model_and_processor()

    async def _unload_model(self) -> None:
        self.model = None
        self.processor = None

    async def _load_model_and_processor(self) -> Tuple[Any, Any]:
        model_path = await self._provision_model(self.config.model, prefetch=True)

        def _load() -> Tuple[Any, Any]:
            from transformers import AutoModel, AutoProcessor
            import torch

            logging.info(f"Component '{self.id}': loading Ming-Image from {model_path}")

            load_params: Dict[str, Any] = {
                "trust_remote_code":   True,
                "torch_dtype":         torch.bfloat16,
                "attn_implementation": self.config.attn_implementation,
                "low_cpu_mem_usage":   True,
            }

            if self.config.cpu_offload:
                load_params["device_map"] = "balanced"

            model = AutoModel.from_pretrained(model_path, **load_params)

            if not self.config.cpu_offload:
                model = model.to(self.device)

            model.eval()

            processor = AutoProcessor.from_pretrained(model_path, trust_remote_code=True)

            return model, processor

        return await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == ImageGenerationActionMethod.GENERATE:
            return await MingImageImageGenerationGenerateAction(
                self.owner, action, self.model, self.processor, self.device
            ).run(context)

        if action.method == ImageGenerationActionMethod.EDIT:
            return await MingImageImageGenerationEditAction(
                self.owner, action, self.model, self.processor, self.device
            ).run(context)

        if action.method == ImageGenerationActionMethod.DECOMPOSE:
            return await MingImageImageGenerationDecomposeAction(
                self.owner, action, self.model, self.processor, self.device
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

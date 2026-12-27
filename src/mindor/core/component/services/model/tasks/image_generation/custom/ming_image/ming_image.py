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
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.variable.image import collect_images, convert_images
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.logger import logging
from .....base import ComponentActionContext, ModelTaskDriver
from ...common import ImageGenerationTaskAction
from PIL import Image as PILImage
import os, sys, tempfile

if TYPE_CHECKING:
    import torch

class MingImageImageGenerationTaskAction(ImageGenerationTaskAction):
    config: MingImageImageGenerationModelActionConfig
    driver: MingImageImageGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: MingImageImageGenerationModelActionConfig,
        driver: MingImageImageGenerationTaskDriver,
        model: Any,
        processor: Any,
        profile: Any,
        device: Optional[torch.device],
    ):
        super().__init__(owner, config, driver, device)

        self.model: Any = model
        self.processor: Any = processor
        self.profile: Any = profile

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        width             = await context.render_scalar(self.config.width, int) if self.config.width is not None else None
        height            = await context.render_scalar(self.config.height, int) if self.config.height is not None else None
        num_return_images = await context.render_scalar(self.config.num_return_images, int)
        seed              = await context.render_scalar(self.config.seed, int) if self.config.seed is not None else None
        inference_steps   = await context.render_scalar(self.config.params.inference_steps, int)
        guidance_scale    = await context.render_scalar(self.config.params.guidance_scale, float)

        highres, aspect_ratio = self._resolve_image_size(width, height)

        params.update({
            "highres":           highres,
            "aspect_ratio":      aspect_ratio,
            "num_return_images": num_return_images,
            "seed":              seed,
            "inference_steps":   inference_steps,
            "guidance_scale":    guidance_scale,
        })

        return params

    def _resolve_image_size(self, width: Optional[int], height: Optional[int]) -> Tuple[Optional[int], Optional[float]]:
        if width is not None and height is not None:
            if width != height:
                aspect_ratio = width / height
            else:
                aspect_ratio = None

            return max(width, height), aspect_ratio

        if width is not None:
            return width, None

        if height is not None:
            return height, None

        return None, None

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
            messages = [
                [
                    {
                        "role": "HUMAN",
                        "content": [
                            { "type": "text", "text": prompt or "" }
                        ]
                    }
                ]
                for prompt in prompts
            ]

            texts = [
                self.processor.apply_chat_template(message, add_generation_prompt=True)
                for message in messages
            ]

            inputs_ = self.processor(
                text=texts,
                images=None,
                videos=None,
                return_tensors="pt",
                image_gen_highres=params["highres"] or 2048,
                image_gen_aspect_ratio=params["aspect_ratio"],
                image_gen_input_channels=self.profile.vae_input_channels,
            ).to(self.model.device)

            generate_params: Dict[str, Any] = {
                **inputs_,
                "image_gen": True,
                "image_gen_task": "text-to-image",
                "image_gen_steps": params["inference_steps"],
                "image_gen_cfg": params["guidance_scale"],
                "image_gen_return_batch": True,
                "num_frames_per_prompt": 1,
            }

            if params["seed"] is not None:
                generate_params["image_gen_seed"] = params["seed"]

            output = self.model.generate(**generate_params)

            results: List[PILImage.Image] = []

            for image in output:
                results.append(image)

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
        images = await collect_images(images)

        def _generate() -> List[PILImage.Image]:
            image_mode = "RGB" if self.profile.vae_input_channels == 3 else "RGBA"

            # The upstream processor only accepts filesystem paths for `type: image`
            # entries, so reference images are materialized to a temp dir for the
            # duration of the call.
            images_ = [ convert_images(images_, image_mode)[0] for images_ in images ]

            with tempfile.TemporaryDirectory() as temp_dir:
                image_paths = [ os.path.join(temp_dir, f"reference_{index}.png") for index in range(len(images_)) ]

                for image, image_path in zip(images_, image_paths):
                    image.save(image_path)

                messages = [
                    [
                        {
                            "role": "HUMAN",
                            "content": [
                                { "type": "image", "image": image_path },
                                { "type": "text",  "text":  prompt or "" },
                            ],
                        }
                    ]
                    for prompt, image_path in zip(prompts, image_paths)
                ]

                texts = [
                    self.processor.apply_chat_template(message, add_generation_prompt=True)
                    for message in messages
                ]
                processed_images, processed_videos, _ = self.processor.process_vision_info(messages)

                inputs_ = self.processor(
                    text=texts,
                    images=processed_images,
                    videos=processed_videos,
                    return_tensors="pt",
                    image_gen_highres=params["highres"] or 1024,
                    image_gen_aspect_ratio=params["aspect_ratio"],
                    image_gen_ref_images=images_,
                    image_gen_input_channels=self.profile.vae_input_channels,
                ).to(self.model.device)

                generate_params: Dict[str, Any] = {
                    **inputs_,
                    "image_gen": True,
                    "image_gen_task": "image-edit",
                    "image_gen_steps": params["inference_steps"],
                    "image_gen_cfg": params["guidance_scale"],
                    "image_gen_return_batch": True,
                    "num_frames_per_prompt": 1,
                }

                if params["seed"] is not None:
                    generate_params["image_gen_seed"] = params["seed"]

                output = self.model.generate(**generate_params)

                results: List[PILImage.Image] = []

                for image in output:
                    results.append(image)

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
    ) -> List[List[PILImage.Image]]:
        prompts, images = inputs
        images = await collect_images(images)

        def _generate() -> List[List[PILImage.Image]]:
            image_mode = "RGB" if self.profile.vae_input_channels == 3 else "RGBA"

            # The upstream processor only accepts filesystem paths for `type: image`
            # entries, so reference images are materialized to a temp dir for the
            # duration of the call.
            # The model conditions on the chat-template text; an empty prompt
            # would leave it without a layer count or role guidance. Upstream's
            # CLI inserts the same fallback.
            default_prompt = f"Decompose this image into {params['num_layers']} layers."
            prompts_ = [ prompt or default_prompt for prompt in prompts ]

            images_ = [ convert_images(images_, image_mode)[0] for images_ in images ]

            with tempfile.TemporaryDirectory() as temp_dir:
                image_paths = [ os.path.join(temp_dir, f"reference_{index}.png") for index in range(len(images_)) ]

                for image, image_path in zip(images_, image_paths):
                    image.save(image_path)

                messages = [
                    [
                        {
                            "role": "HUMAN",
                            "content": [
                                { "type": "image", "image": image_path },
                                { "type": "text",  "text":  prompt },
                            ],
                        }
                    ]
                    for prompt, image_path in zip(prompts_, image_paths)
                ]

                texts = [
                    self.processor.apply_chat_template(message, add_generation_prompt=True)
                    for message in messages
                ]
                processed_images, processed_videos, _ = self.processor.process_vision_info(messages)

                inputs_ = self.processor(
                    text=texts,
                    images=processed_images,
                    videos=processed_videos,
                    return_tensors="pt",
                    image_gen_highres=params["highres"] or 1024,
                    image_gen_aspect_ratio=params["aspect_ratio"],
                    image_gen_ref_images=images_,
                    image_gen_input_channels=self.profile.vae_input_channels,
                ).to(self.model.device)

                num_frames = params["num_layers"] + 1
                generate_params: Dict[str, Any] = {
                    **inputs_,
                    "image_gen": True,
                    "image_gen_task": "layer-decompose",
                    "image_gen_steps": params["inference_steps"],
                    "image_gen_cfg": params["guidance_scale"],
                    "num_frames_per_prompt": num_frames,
                }

                if params["seed"] is not None:
                    generate_params["image_gen_seed"] = params["seed"]

                output = self.model.generate(**generate_params)

                # `layer-decompose` returns `batch_size * num_frames` images in
                # frame-major order: `output[frame * batch_size + batch]`. Frame
                # 0 is a composite preview that upstream drops before saving.
                results: List[List[PILImage.Image]] = []
                batch_size = len(prompts)

                for batch_index in range(batch_size):
                    result: List[PILImage.Image] = []

                    for frame_index in range(1, num_frames):
                        result.append(output[frame_index * batch_size + batch_index])

                    results.append(result)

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
        self.profile: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        # Ming-Image's upstream code imports from transformers 4.x paths
        # (`transformers.models.qwen2_vl.*`, old generation_utils signatures),
        # so a >=5.x transformers refuses to load the bundled modules. diffusers
        # 0.36 is required for `RMSNorm` at `diffusers.models.normalization`.
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "transformers==4.57.1",
            "diffusers==0.36.*",
            "accelerate>=1.13",
            "safetensors>=0.7",
            "tokenizers==0.22.*",
            "sentencepiece",
            "protobuf",
            "tiktoken",
            "peft>=0.17",
            "Pillow>=10",
            "numpy>=1.23",
            "einops",
            "huggingface_hub>=0.34,<1.0",
        ]

    async def _setup(self) -> None:
        if not is_package_installed("ming_image", revision="041945f5c36d"):
            # The upstream repo ships bare top-level modules without packaging
            # metadata (no setup.py / pyproject.toml / auto_map), so pip-install
            # and trust_remote_code are both off the table. Bundle the relevant
            # files under a single `ming_image` package; the loader inserts the
            # bundle root onto sys.path so upstream's flat
            # `from modeling_bailing_moe_v2 import ...` imports still resolve.
            await install_package_from_github(
                "ming_image",
                "https://github.com/inclusionAI/Ming-Image.git",
                revision="041945f5c36d",
                bundle=("ming_image", [
                    "bailingmm_utils.py",
                    "configuration_bailing_moe_v2.py",
                    "configuration_bailingmm2.py",
                    "diffusion",
                    "image_processing_bailingmm2.py",
                    "inference_profile.py",
                    "mllm_device_map.py",
                    "modeling_bailing_moe_v2.py",
                    "modeling_bailingmm2.py",
                    "modeling_utils.py",
                    "processing_bailingmm2.py",
                    "qwen2_5_vit.py",
                    "tokenization_bailing.py",
                ]),
            )

    async def _load_model(self) -> None:
        self.device = self._resolve_device(self.config.device)
        self.model, self.processor, self.profile = await self._load_model_and_processor()

    async def _unload_model(self) -> None:
        self.model = None
        self.processor = None
        self.profile = None

    async def _load_model_and_processor(self) -> Tuple[Any, Any, Any]:
        import ming_image

        # Internal upstream imports still reference flat module names
        # (`from modeling_bailing_moe_v2 import ...`). Put the bundle root on
        # sys.path so those resolve without rewriting every upstream file.
        bundle_root = ming_image.__path__[0]

        if bundle_root not in sys.path:
            sys.path.insert(0, bundle_root)

        model_path = await self._provision_model(self.config.model, prefetch=True)

        from modeling_bailingmm2 import BailingMM2NativeForConditionalGeneration
        from processing_bailingmm2 import load_bailingmm2_processor
        from inference_profile import load_checkpoint_capabilities
        import torch

        def _load() -> Tuple[Any, Any, Any]:
            logging.info(f"Component '{self.id}': loading Ming-Image from {model_path}")

            # `load_image_gen=True` is what makes the custom `from_pretrained`
            # follow the checkpoint's component layout (mllm/, transformer/,
            # vae/, connector/, mlp/, scheduler/) — without it the base class
            # looks for a flat `model.safetensors` at the root and fails.
            load_params: Dict[str, Any] = {
                "torch_dtype": torch.bfloat16,
                "attn_implementation": self.config.attn_implementation,
                "load_image_gen": True,
                "image_gen_device": str(self.device),
            }

            if self.config.cpu_offload:
                load_params["device_map"] = "auto"

            model = BailingMM2NativeForConditionalGeneration.from_pretrained(model_path, **load_params)

            if not self.config.cpu_offload:
                model = model.to(self.device)

            model.eval()

            # Upstream's `load_bailingmm2_processor` forwards its argument
            # verbatim, but the tokenizer/processor files live under the
            # `mllm/` component — not the checkpoint root where everything
            # else sits. The model's custom `from_pretrained` already joins
            # `mllm/` internally; we have to do the same here or
            # `BailingTokenizer.from_pretrained` fails to find `tokenizer.json`
            # and transformers falls through to its tiktoken converter.
            processor = load_bailingmm2_processor(os.path.join(model_path, "mllm"))

            # The processor's `image_gen_input_channels` and the text-to-image
            # / image-edit / layer-decompose task gates are driven by this
            # capability contract (declared via the VAE component config).
            profile = load_checkpoint_capabilities(model_path)

            return model, processor, profile

        return await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == ImageGenerationActionMethod.GENERATE:
            return await MingImageImageGenerationGenerateAction(
                self.owner,
                action,
                self,
                self.model,
                self.processor,
                self.profile,
                self.device
            ).run(context)

        if action.method == ImageGenerationActionMethod.EDIT:
            return await MingImageImageGenerationEditAction(
                self.owner,
                action,
                self,
                self.model,
                self.processor,
                self.profile,
                self.device
            ).run(context)

        if action.method == ImageGenerationActionMethod.DECOMPOSE:
            return await MingImageImageGenerationDecomposeAction(
                self.owner,
                action,
                self,
                self.model,
                self.processor,
                self.profile,
                self.device
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

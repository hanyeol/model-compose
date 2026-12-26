from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, Hallo3TalkingHeadModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.package.onnxruntime import get_onnxruntime_distributions
from ......action.media import MediaInputPathResolver
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import TalkingHeadTaskAction
from PIL import Image as PILImage
import os, sys, tempfile, shutil

if TYPE_CHECKING:
    import torch

class Hallo3TalkingHeadTaskAction(TalkingHeadTaskAction):
    config: Hallo3TalkingHeadModelActionConfig
    driver: Hallo3TalkingHeadTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: Hallo3TalkingHeadModelActionConfig,
        driver: Hallo3TalkingHeadTaskDriver,
        generator: Any,
        repo_root: str,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.generator: Any = generator
        self.repo_root: str = repo_root
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        prompt               = await context.render_text(self.config.params.prompt) if self.config.params.prompt is not None else None
        negative_prompt      = await context.render_text(self.config.params.negative_prompt) if self.config.params.negative_prompt is not None else None
        inference_steps      = await context.render_variable(self.config.params.inference_steps)
        guidance_scale       = await context.render_variable(self.config.params.guidance_scale)
        audio_guidance_scale = await context.render_variable(self.config.params.audio_guidance_scale)
        resolution           = await context.render_variable(self.config.params.resolution)
        num_frames           = await context.render_variable(self.config.params.num_frames)
        shift                = await context.render_variable(self.config.params.shift)
        long_video           = await context.render_variable(self.config.params.long_video)

        params.update({
            "prompt":               prompt,
            "negative_prompt":      negative_prompt,
            "inference_steps":      inference_steps,
            "guidance_scale":       guidance_scale,
            "audio_guidance_scale": audio_guidance_scale,
            "resolution":           resolution,
            "num_frames":           num_frames,
            "shift":                shift,
            "long_video":           long_video,
        })

        return params

    async def _generate_batch(
        self,
        images: List[PILImage.Image],
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        audio_paths = [ await MediaInputPathResolver().resolve(audio) for audio in audios ]

        try:
            def _generate() -> List[VideoStreamResource]:
                results: List[VideoStreamResource] = []

                for image, (audio_path, _) in zip(images, audio_paths):
                    results.append(self._render(image, audio_path, params))

                return results

            return await self._run_in_executor(_generate)
        finally:
            for path, spooled in audio_paths:
                if spooled and path and os.path.exists(path):
                    os.remove(path)

    def _render(self, image: PILImage.Image, audio_path: str, params: Dict[str, Any]) -> VideoStreamResource:
        # Hallo3's VideoGenerator resolves config-relative paths (configs/, pretrained_models/)
        # from the current working directory, so we cd into the installed repo root
        # for the duration of the call and restore afterwards.
        last_cwd = os.getcwd()
        os.chdir(self.repo_root)

        try:
            result_path = self.generator.generate_video(image, audio_path, params.get("prompt") or "")
        finally:
            os.chdir(last_cwd)

        fd, video_path = tempfile.mkstemp(suffix=".mp4")
        os.close(fd)
        shutil.move(result_path, video_path)

        return VideoStreamResource(
            FileStreamResource(video_path, auto_delete=True),
            format="mp4",
            attrs={ "frame_rate": str(params["frame_rate"] or 25) },
        )

class Hallo3TalkingHeadTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.generator: Optional[Any] = None
        self.repo_root: Optional[str] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision", "torchaudio"),
            ("onnxruntime", get_onnxruntime_distributions()),
            "diffusers",
            "transformers",
            "accelerate",
            "pytorch_lightning",
            "einops",
            "omegaconf",
            "SwissArmyTransformer",
            "sentencepiece",
            "opencv-python",
            "kornia",
            "imageio",
            "imageio-ffmpeg",
            "librosa",
            "soundfile",
            "audio-separator",
            "insightface",
            "mediapipe",
            "moviepy<2",
            "safetensors",
            "av<14",
            "wandb",
            "deepspeed",
            "gradio",
            "icecream",
        ]

    async def _setup(self) -> None:
        if not is_package_installed("hallo3", revision="e342dcec7ec1"):
            await install_package_from_github(
                "hallo3",
                "https://github.com/fudan-generative-vision/hallo3.git",
                revision="e342dcec7ec1",
                subdirs=[ "hallo3", "configs" ],
            )

    async def _load_model(self) -> None:
        self.generator, self.repo_root, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.generator = None
        self.repo_root = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Any, str, torch.device]:
        import hallo3

        # Hallo3's internal modules import each other as top-level names
        # (`from diffusion_video import ...`) rather than `from hallo3.…`,
        # so the `hallo3/` package directory must be on sys.path itself.
        hallo3_dir = hallo3.__path__[0]

        if hallo3_dir not in sys.path:
            sys.path.insert(0, hallo3_dir)

        from hallo3.app import VideoGenerator

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        def _load() -> Tuple[Any, str]:
            # Hallo3's configs reference `./pretrained_models/<subdir>` for six
            # different checkpoints (hallo3, t5-v1_1-xxl, cogvideox-5b-i2v-sat,
            # wav2vec, audio_separator, face_analysis). The fudan-generative-ai/
            # hallo3 HF repo bundles all of them at its snapshot root, so mount
            # the whole snapshot as `pretrained_models` and every relative path
            # resolves.
            repo_root = os.path.dirname(hallo3.__path__[0])

            pretrained_symlink = os.path.join(repo_root, "pretrained_models")

            if os.path.islink(pretrained_symlink):
                os.unlink(pretrained_symlink)
            elif os.path.exists(pretrained_symlink):
                shutil.rmtree(pretrained_symlink)

            os.symlink(model_path, pretrained_symlink)

            last_cwd = os.getcwd()
            os.chdir(repo_root)

            try:
                return VideoGenerator(), repo_root
            finally:
                os.chdir(last_cwd)

        generator, repo_root = await self._run_in_executor(_load)

        return generator, repo_root, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await Hallo3TalkingHeadTaskAction(
            self.owner,
            action,
            self,
            self.generator,
            self.repo_root,
            self.device,
        ).run(context)

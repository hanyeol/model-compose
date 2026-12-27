from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from pathlib import Path
from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceModelConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, SonicTalkingHeadModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed, rewrite_python_imports
from mindor.core.foundation.package.onnxruntime import get_onnxruntime_distributions
from mindor.core.foundation.model_cache import model_cache_dir
from mindor.core.utils.github import download_github_tarball
from ......action.media import MediaInputPathResolver
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import TalkingHeadTaskAction
from PIL import Image as PILImage
import os, tempfile, shutil, asyncio

if TYPE_CHECKING:
    import torch

class SonicTalkingHeadTaskAction(TalkingHeadTaskAction):
    config: SonicTalkingHeadModelActionConfig
    driver: SonicTalkingHeadTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: SonicTalkingHeadModelActionConfig,
        driver: SonicTalkingHeadTaskDriver,
        pipeline: Any,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.pipeline: Any = pipeline
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        dynamic_scale   = await context.render_variable(self.config.params.dynamic_scale)
        inference_steps = await context.render_variable(self.config.params.inference_steps)
        min_resolution  = await context.render_variable(self.config.params.min_resolution)
        keep_resolution = await context.render_variable(self.config.params.keep_resolution)

        params.update({
            "dynamic_scale":   dynamic_scale,
            "inference_steps": inference_steps,
            "min_resolution":  min_resolution,
            "keep_resolution": keep_resolution,
        })

        return params

    async def _generate_batch(
        self,
        images: List[PILImage.Image],
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        image_paths = [ self._save_image_to_tempfile(image) for image in images ]
        audio_paths = [ await MediaInputPathResolver().resolve(audio) for audio in audios ]

        try:
            def _generate() -> List[VideoStreamResource]:
                results: List[VideoStreamResource] = []

                for image_path, (audio_path, _) in zip(image_paths, audio_paths):
                    results.append(self._render(image_path, audio_path, params))

                return results

            return await self._run_in_executor(_generate)
        finally:
            for path in image_paths:
                if os.path.exists(path):
                    os.remove(path)

            for path, spooled in audio_paths:
                if spooled and path and os.path.exists(path):
                    os.remove(path)

    def _render(self, image_path: str, audio_path: str, params: Dict[str, Any]) -> VideoStreamResource:
        fd, video_path = tempfile.mkstemp(suffix=".mp4")
        os.close(fd)

        # Sonic.process writes the mp4 in place and returns 0 on success, -1 on
        # failure (e.g. no face detected in the source image).
        status = self.pipeline.process(
            image_path,
            audio_path,
            video_path,
            min_resolution=int(params["min_resolution"]),
            inference_steps=int(params["inference_steps"]),
            dynamic_scale=float(params["dynamic_scale"]),
            keep_resolution=bool(params["keep_resolution"]),
            seed=int(params["seed"]) if params["seed"] is not None else None,
        )

        if status != 0:
            if os.path.exists(video_path):
                os.remove(video_path)

            raise RuntimeError(
                "Sonic failed to render the talking-head video (no face detected or pipeline error)"
            )

        return VideoStreamResource(
            FileStreamResource(video_path, auto_delete=True),
            format="mp4",
            attrs={ "frame_rate": str(params["frame_rate"] or 25) },
        )

    @staticmethod
    def _save_image_to_tempfile(image: PILImage.Image) -> str:
        fd, path = tempfile.mkstemp(suffix=".png")
        os.close(fd)

        image.save(path, format="PNG")

        return path

class SonicTalkingHeadTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision", "torchaudio"),
            ("onnxruntime", get_onnxruntime_distributions()),
            "diffusers",
            "transformers",
            "accelerate",
            "einops",
            "omegaconf",
            "opencv-python",
            "imageio",
            "imageio-ffmpeg",
            "librosa",
            "soundfile",
            "moviepy",
            "safetensors",
            "insightface",
        ]

    async def _setup(self) -> None:
        # Sonic's upstream keeps the top-level `Sonic` class in `sonic.py` at
        # the repo root while its sub-packages live under `src/`, and every
        # internal import uses `from src.…`. Install by copying `src/` in as
        # a proper `sonic/` package (import rewrites happen automatically),
        # then fold `sonic.py`'s contents into `sonic/__init__.py` — with the
        # rewrites applied there too — so callers can `from sonic import Sonic`.
        if not is_package_installed("sonic", revision="c1bd2d133ecc"):
            await install_package_from_github(
                "sonic",
                "https://github.com/jixiaozhong/Sonic.git",
                revision="c1bd2d133ecc",
                subdirs=[ ("sonic", "src") ],
            )

            # `install_package_from_github` won't drop the loose `sonic.py`
            # nor the `config/` yaml tree; fetch the tarball ourselves and
            # place both inside the installed `sonic/` package so the code's
            # `os.path.join(BASE_DIR, 'config/...')` lookups resolve.
            await self._run_in_executor(self._merge_sonic_root_module)

    def _merge_sonic_root_module(self) -> None:
        import mindor

        install_root = Path(mindor.__file__).resolve().parent.parent
        sonic_pkg_dir = install_root / "sonic"
        init_path = sonic_pkg_dir / "__init__.py"
        config_dir = sonic_pkg_dir / "config"

        if init_path.exists() and init_path.stat().st_size > 0 and config_dir.exists():
            return

        clone_dir = Path(tempfile.gettempdir()) / "mindor-git-sources" / "sonic"
        sonic_module_file = clone_dir / "sonic.py"

        if not sonic_module_file.exists():
            # tarball already gone (cache miss) — refetch to grab just sonic.py.
            # `_merge_sonic_root_module` runs in an executor thread that has no
            # event loop, so spin one up just for the async fetch.
            asyncio.run(download_github_tarball(
                "https://github.com/jixiaozhong/Sonic.git",
                "c1bd2d133ecc",
                clone_dir,
            ))

        shutil.copy2(sonic_module_file, init_path)

        if not config_dir.exists():
            shutil.copytree(clone_dir / "config", config_dir)

        rewrite_python_imports(sonic_pkg_dir, { "src": "sonic" })

    async def _load_model(self) -> None:
        self.pipeline, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Any, torch.device]:
        import sonic

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)
        device_index = device.index if device.index is not None else 0

        await self._provision_checkpoints(model_path)

        def _load() -> Any:
            return sonic.Sonic(device_id=device_index, enable_interpolate_frame=True)

        pipeline = await self._run_in_executor(_load)

        return pipeline, device

    async def _provision_checkpoints(self, model_path: str) -> None:
        # LeonJoe13/Sonic ships only Sonic/RIFE/yoloface — the pipeline also
        # needs the SVD-XT base and whisper-tiny at fixed subdirs. Upstream
        # reads them from `checkpoints/` next to the installed package, so that
        # path is a symlink into the models cache: Sonic's own weights linked
        # from the primary snapshot, and the two extra repos projected in from
        # the HF cache under their expected subdir names.
        import sonic

        svd_path = await self._provision_model(
            HuggingfaceModelConfig(repository="stabilityai/stable-video-diffusion-img2vid-xt"),
            prefetch=True,
        )
        whisper_path = await self._provision_model(
            HuggingfaceModelConfig(repository="openai/whisper-tiny"),
            prefetch=True,
        )

        package_checkpoints_dir = os.path.join(os.path.dirname(sonic.__file__), "checkpoints")
        checkpoints_dir = model_cache_dir("sonic", "checkpoints")
        os.makedirs(checkpoints_dir, exist_ok=True)

        if not os.path.lexists(package_checkpoints_dir):
            os.makedirs(os.path.dirname(package_checkpoints_dir), exist_ok=True)
            os.symlink(checkpoints_dir, package_checkpoints_dir, target_is_directory=True)

        # Project entries into the cache-backed `checkpoints/` — per-entry for
        # the primary Sonic snapshot, whole-directory for the two auxiliary
        # HF repos under their expected subdir names. Re-point stale links
        # (e.g. previous model revisions).
        checkpoint_sources: List[Tuple[str, str]] = [
            (snapshot_entry, os.path.join(model_path, snapshot_entry))
            for snapshot_entry in os.listdir(model_path)
        ]

        checkpoint_sources.append(("stable-video-diffusion-img2vid-xt", svd_path))
        checkpoint_sources.append(("whisper-tiny", whisper_path))

        for checkpoint_name, checkpoint_path in checkpoint_sources:
            checkpoint_symlink = os.path.join(checkpoints_dir, checkpoint_name)

            if os.path.islink(checkpoint_symlink):
                if os.path.realpath(checkpoint_symlink) == os.path.realpath(checkpoint_path):
                    continue

                os.unlink(checkpoint_symlink)
            elif os.path.exists(checkpoint_symlink):
                continue

            os.symlink(checkpoint_path, checkpoint_symlink, target_is_directory=os.path.isdir(checkpoint_path))

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await SonicTalkingHeadTaskAction(
            self.owner,
            action,
            self,
            self.pipeline,
            self.device
        ).run(context)

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, MuseTalkPreset, HuggingfaceModelConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, MuseTalkLipSyncModelActionConfig, MuseTalkParsingMode
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.video import VideoStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.streaming.url import download_to_file
from mindor.core.foundation.model_cache import model_cache_dir
from mindor.core.utils.ffmpeg.executable import resolve_ffmpeg_executable
from ......action.media import MediaInputPathResolver
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import LipSyncTaskAction
from pathlib import Path
import os, tempfile, subprocess

if TYPE_CHECKING:
    import torch

# Additional checkpoints that MuseTalk's inference pipeline reads relative to
# its own `models/` directory. The main MuseTalk UNet is handled by the
# generic `self.config.model` provisioning; everything below is fetched from
# canonical HuggingFace repos and placed under `<musetalk_pkg>/models/<subdir>`
# so upstream's `os.path.join('./models', ...)` paths resolve unmodified.
_EXTRA_HF_SNAPSHOTS: Dict[str, str] = {
    "sd-vae":            "stabilityai/sd-vae-ft-mse",
    "whisper":           "openai/whisper-tiny",
    "dwpose":            "yzd-v/DWPose",
    "face-parse-bisent": "vivym/face-parsing-bisenet",
}

# torchvision's ResNet18 weights that face-parse-bisent's BiSeNet loads by
# absolute filename; the URL is CDN-hosted and stable.
_RESNET18_URL = "https://download.pytorch.org/models/resnet18-5c106cde.pth"

# On disk, upstream expects UNet weights at models/musetalk/ (v1) or
# models/musetalkV15/ (v1.5); the DSL `allow_patterns` already scopes the
# snapshot to the right subdir, so we symlink it in at load time.
_UNET_SUBDIR: Dict[MuseTalkPreset, str] = {
    MuseTalkPreset.V1:  "musetalk",
    MuseTalkPreset.V15: "musetalkV15",
}

class MuseTalkLipSyncTaskAction(LipSyncTaskAction):
    config: MuseTalkLipSyncModelActionConfig
    driver: MuseTalkLipSyncTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: MuseTalkLipSyncModelActionConfig,
        driver: MuseTalkLipSyncTaskDriver,
        pipeline: Any,
        preset: MuseTalkPreset,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.pipeline: Any = pipeline
        self.preset: MuseTalkPreset = preset
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        bbox_shift                 = await context.render_scalar(self.config.params.bbox_shift, int)
        face_crop_scale            = await context.render_scalar(self.config.params.face_crop_scale, float)
        parsing_mode               = await context.render_variable(self.config.params.parsing_mode)
        left_cheek_width           = await context.render_scalar(self.config.params.left_cheek_width, int)
        right_cheek_width          = await context.render_scalar(self.config.params.right_cheek_width, int)
        audio_padding_length_left  = await context.render_scalar(self.config.params.audio_padding_length_left, int)
        audio_padding_length_right = await context.render_scalar(self.config.params.audio_padding_length_right, int)
        generator_batch_size       = await context.render_scalar(self.config.params.generator_batch_size, int)
        use_float16                = await context.render_scalar(self.config.params.use_float16, bool)

        try:
            parsing_mode = MuseTalkParsingMode(parsing_mode)
        except ValueError:
            raise ValueError(f"Invalid parsing_mode: {parsing_mode}")

        if face_crop_scale < 0.0:
            raise ValueError(f"'face_crop_scale' must be >= 0.0, got {face_crop_scale}")

        params.update({
            "bbox_shift":                 bbox_shift,
            "face_crop_scale":            face_crop_scale,
            "parsing_mode":               parsing_mode,
            "left_cheek_width":           left_cheek_width,
            "right_cheek_width":          right_cheek_width,
            "audio_padding_length_left":  audio_padding_length_left,
            "audio_padding_length_right": audio_padding_length_right,
            "generator_batch_size":       generator_batch_size,
            "use_float16":                use_float16,
        })

        return params

    async def _generate_batch(
        self,
        videos: List[MediaSource],
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoStreamResource]:
        video_paths = [ await MediaInputPathResolver().resolve(video) for video in videos ]
        audio_paths = [ await MediaInputPathResolver().resolve(audio) for audio in audios ]

        try:
            def _generate() -> List[VideoStreamResource]:
                results: List[VideoStreamResource] = []

                for (video_path, _), (audio_path, _) in zip(video_paths, audio_paths):
                    results.append(self._render(video_path, audio_path, params))

                return results

            return await self._run_in_executor(_generate)
        finally:
            for path, spooled in video_paths:
                if spooled and path and os.path.exists(path):
                    os.remove(path)

            for path, spooled in audio_paths:
                if spooled and path and os.path.exists(path):
                    os.remove(path)

    def _render(self, video_path: str, audio_path: str, params: Dict[str, Any]) -> VideoStreamResource:
        from musetalk.utils.utils import datagen, get_video_fps
        from musetalk.utils.preprocessing import get_landmark_and_bbox, coord_placeholder
        from musetalk.utils.blending import get_image
        from tqdm import tqdm
        import numpy as np
        import cv2
        import copy
        import torch

        # v1.5 ignores the DSL-provided `bbox_shift` and uses the Columbia-style
        # `face_crop_scale` to extend the detected chin instead.
        if self.preset == MuseTalkPreset.V15:
            bbox_shift = 0
        else:
            bbox_shift = params["bbox_shift"]

        weight_dtype = torch.float16 if params["use_float16"] else torch.float32
        timesteps = torch.tensor([0], device=self.device)

        fps = get_video_fps(video_path)
        frames = self._read_video_frames(video_path)

        # Cache detected face bboxes + frames on disk so re-running with the
        # same video reuses the S3FD result rather than paying detection twice.
        coord_list, frame_list = get_landmark_and_bbox(frames, bbox_shift)

        # Extract whisper features up front; `get_whisper_chunk` slices them
        # into per-frame windows aligned with `fps`.
        whisper_input_features, librosa_length = self.pipeline["audio_processor"].get_audio_feature(audio_path)
        whisper_chunks = self.pipeline["audio_processor"].get_whisper_chunk(
            whisper_input_features,
            self.device,
            weight_dtype,
            self.pipeline["whisper"],
            librosa_length,
            fps=fps,
            audio_padding_length_left=params["audio_padding_length_left"],
            audio_padding_length_right=params["audio_padding_length_right"],
        )

        input_latent_list: List[Any] = []

        for bounding_box, frame in zip(coord_list, frame_list):
            if bounding_box == coord_placeholder:
                continue

            x1, y1, x2, y2 = bounding_box

            if self.preset == MuseTalkPreset.V15:
                # Columbia-style bottom extension (`2s * scale` where
                # `s = max(w, h) / 2`) to pull chin into the crop.
                margin = int(round(max(x2 - x1, y2 - y1) / 2 * params["face_crop_scale"]))
                y2 = min(y2 + 2 * margin, frame.shape[0])

            crop_frame = frame[y1:y2, x1:x2]
            crop_frame = cv2.resize(crop_frame, (256, 256), interpolation=cv2.INTER_LANCZOS4)
            input_latent_list.append(self.pipeline["vae"].get_latents_for_unet(crop_frame))

        if not input_latent_list:
            raise RuntimeError("Face not detected in any frame; provide a video with a visible face.")

        # Ping-pong the source frames so audio outlasting the video loops
        # smoothly (video → reversed video → video → ...) rather than snapping.
        frame_list = frame_list + frame_list[::-1]
        coord_list = coord_list + coord_list[::-1]
        input_latent_list = input_latent_list + input_latent_list[::-1]

        batch_size = params["generator_batch_size"]
        gen = datagen(
            whisper_chunks=whisper_chunks,
            vae_encode_latents=input_latent_list,
            batch_size=batch_size,
            delay_frame=0,
            device=self.device,
        )

        generated_frame_list: List[Any] = []
        total = int(np.ceil(len(whisper_chunks) / batch_size))

        with torch.no_grad():
            for whisper_batch, latent_batch in tqdm(gen, total=total, desc="MuseTalk generator"):
                audio_feature_batch = self.pipeline["positional_encoding"](whisper_batch)
                latent_batch = latent_batch.to(dtype=self.pipeline["unet"].model.dtype)
                pred_latents = self.pipeline["unet"].model(
                    latent_batch,
                    timesteps,
                    encoder_hidden_states=audio_feature_batch,
                ).sample

                for generated_frame in self.pipeline["vae"].decode_latents(pred_latents):
                    generated_frame_list.append(generated_frame)

        # Blend each generated mouth back into its source frame and stream the
        # composite frames straight into a silent mp4 (no PNG dumps on disk).
        fd, silent_video_path = tempfile.mkstemp(suffix=".mp4")
        os.close(fd)

        writer: Optional[Any] = None

        try:
            for index, generated_frame in enumerate(generated_frame_list):
                bounding_box = coord_list[index % len(coord_list)]
                original_frame = copy.deepcopy(frame_list[index % len(frame_list)])
                x1, y1, x2, y2 = bounding_box

                if self.preset == MuseTalkPreset.V15:
                    margin = int(round(max(x2 - x1, y2 - y1) / 2 * params["face_crop_scale"]))
                    y2 = min(y2 + 2 * margin, original_frame.shape[0])

                try:
                    generated_frame = cv2.resize(generated_frame.astype(np.uint8), (x2 - x1, y2 - y1))
                except Exception:
                    continue

                if self.preset == MuseTalkPreset.V15:
                    generated_frame = get_image(
                        original_frame,
                        generated_frame,
                        [ x1, y1, x2, y2 ],
                        mode=params["parsing_mode"].value,
                        fp=self.pipeline["face_parsing"]
                    )
                else:
                    generated_frame = get_image(
                        original_frame,
                        generated_frame,
                        [ x1, y1, x2, y2 ],
                        fp=self.pipeline["face_parsing"]
                    )

                if writer is None:
                    height, width = generated_frame.shape[:2]
                    writer = cv2.VideoWriter(
                        silent_video_path,
                        cv2.VideoWriter_fourcc(*"mp4v"),
                        fps,
                        (width, height)
                    )

                writer.write(generated_frame)

            if writer is not None:
                writer.release()

            fd, muxed_path = tempfile.mkstemp(suffix=".mp4")
            os.close(fd)

            self._mux_audio(silent_video_path, audio_path, muxed_path)
        finally:
            if os.path.exists(silent_video_path):
                os.remove(silent_video_path)

        return VideoStreamResource(
            FileStreamResource(muxed_path, auto_delete=True),
            format="mp4",
            attrs={ "frame_rate": str(fps) },
        )

    @staticmethod
    def _read_video_frames(path: str) -> List[Any]:
        import cv2

        capture = cv2.VideoCapture(path)
        frames: List[Any] = []

        try:
            while True:
                ok, frame = capture.read()

                if not ok:
                    break

                frames.append(frame)
        finally:
            capture.release()

        if not frames:
            raise ValueError(f"No frames could be read from {path}")

        return frames

    @staticmethod
    def _mux_audio(video_path: str, audio_path: str, output_path: str) -> None:
        subprocess.run(
            [
                resolve_ffmpeg_executable(), "-y",
                "-i", video_path,
                "-i", audio_path,
                "-c:v", "copy",
                "-c:a", "aac",
                "-shortest",
                output_path,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

class MuseTalkLipSyncTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Dict[str, Any]] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision", "torchaudio"),
            "diffusers==0.30.2",
            "transformers==4.39.2",
            "accelerate==0.28.0",
            "numpy==1.23.5",
            "opencv-python==4.9.0.80",
            "librosa==0.11.0",
            "einops==0.8.1",
            "soundfile==0.12.1",
            "omegaconf",
            "ffmpeg-python",
            "imageio",
            "imageio-ffmpeg",
            "huggingface_hub==0.30.2",
        ]

    async def _setup(self) -> None:
        # MuseTalk keeps its importable package under `musetalk/` at the repo
        # root alongside `scripts/`, `configs/`, and `models/`. We only need
        # the `musetalk/` Python package — the CLI wrapper in `scripts/` and
        # the sample yaml in `configs/` are avoided so they don't collide
        # with other backends that install their own top-level `scripts` /
        # `configs` directories into site-packages.
        if not is_package_installed("musetalk", revision="0a89dec45a01"):
            await install_package_from_github(
                "musetalk",
                "https://github.com/TMElyralab/MuseTalk.git",
                revision="0a89dec45a01",
                subdirs=[ "musetalk" ],
            )

    async def _load_model(self) -> None:
        self.pipeline, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Dict[str, Any], torch.device]:
        from musetalk.utils.audio_processor import AudioProcessor
        from musetalk.utils.face_parsing import FaceParsing
        from musetalk.utils.utils import load_all_model
        from transformers import WhisperModel
        import musetalk  # our installed package

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        await self._provision_extra_checkpoints()

        def _load() -> Dict[str, Any]:
            models_dir = self._resolve_models_dir()

            # Symlink the user's MuseTalk snapshot (containing musetalk/ or
            # musetalkV15/) into the expected layout so upstream's relative
            # `./models/musetalk*/` paths resolve. Re-point an existing link
            # left over from an earlier snapshot location.
            package_unet_dir = models_dir / _UNET_SUBDIR[self.config.preset]
            unet_dir = Path(model_path) / _UNET_SUBDIR[self.config.preset]

            if package_unet_dir.is_symlink():
                if os.path.realpath(package_unet_dir) != os.path.realpath(unet_dir):
                    package_unet_dir.unlink()
                    package_unet_dir.parent.mkdir(parents=True, exist_ok=True)
                    os.symlink(unet_dir, package_unet_dir, target_is_directory=True)
            elif not package_unet_dir.exists():
                package_unet_dir.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(unet_dir, package_unet_dir, target_is_directory=True)

            if self.config.preset == MuseTalkPreset.V15:
                unet_weight_file = "unet.pth"
            else:
                unet_weight_file = "pytorch_model.bin"

            unet_config_path = str(package_unet_dir / "musetalk.json")
            unet_weight_path = str(package_unet_dir / unet_weight_file)
            whisper_path = str(models_dir / "whisper")

            vae, unet, positional_encoding = load_all_model(
                unet_model_path=unet_weight_path,
                vae_type="sd-vae",
                unet_config=unet_config_path,
                device=str(device),
            )
            whisper = WhisperModel.from_pretrained(whisper_path).to(device).eval()
            audio_processor = AudioProcessor(feature_extractor_path=whisper_path)

            # v15 uses cheek-widened parsing; v1 skips FaceParsing entirely
            # (the classic blending path in `musetalk.utils.blending.get_image`
            # doesn't call FaceParsing).
            face_parsing = None

            if self.config.preset == MuseTalkPreset.V15:
                face_parsing = FaceParsing(
                    left_cheek_width=90,
                    right_cheek_width=90,
                )

            return {
                "vae":                 vae,
                "unet":                unet,
                "positional_encoding": positional_encoding,
                "whisper":             whisper,
                "audio_processor":     audio_processor,
                "face_parsing":        face_parsing,
            }

        pipeline = await self._run_in_executor(_load)

        return pipeline, device

    async def _provision_extra_checkpoints(self) -> None:
        # Project the four side HF snapshots (VAE, whisper, dwpose,
        # face-parse-bisent) into the `models/` layout upstream expects. The
        # snapshots themselves live in the HF cache; each subdir here is a
        # real directory of per-entry symlinks so ResNet18 can sit alongside
        # the face-parse-bisent files without writing into the HF cache.
        models_dir = self._resolve_models_dir()

        for subdir, repo_id in _EXTRA_HF_SNAPSHOTS.items():
            snapshot_path = await self._provision_model(
                HuggingfaceModelConfig(repository=repo_id),
                prefetch=True,
            )
            checkpoint_dir = models_dir / subdir
            checkpoint_dir.mkdir(parents=True, exist_ok=True)

            for snapshot_entry in os.listdir(snapshot_path):
                checkpoint_path = os.path.join(snapshot_path, snapshot_entry)
                checkpoint_symlink = checkpoint_dir / snapshot_entry

                if checkpoint_symlink.is_symlink():
                    if os.path.realpath(checkpoint_symlink) == os.path.realpath(checkpoint_path):
                        continue

                    checkpoint_symlink.unlink()
                elif checkpoint_symlink.exists():
                    continue

                os.symlink(checkpoint_path, checkpoint_symlink, target_is_directory=os.path.isdir(checkpoint_path))

        # torchvision's ResNet18 backbone that BiSeNet auto-loads by filename.
        # Caches under its own slug (file path has the content hash baked in,
        # so no separate rev) and projects into face-parse-bisent via symlink.
        resnet18_path = Path(model_cache_dir("resnet18", "resnet18-5c106cde.pth"))
        resnet18_symlink = models_dir / "face-parse-bisent" / "resnet18-5c106cde.pth"

        if not resnet18_path.exists():
            await download_to_file(_RESNET18_URL, resnet18_path)

        if resnet18_symlink.is_symlink():
            if os.path.realpath(resnet18_symlink) != os.path.realpath(resnet18_path):
                resnet18_symlink.unlink()
                os.symlink(resnet18_path, resnet18_symlink)
        elif not resnet18_symlink.exists():
            os.symlink(resnet18_path, resnet18_symlink)

    def _resolve_models_dir(self) -> Path:
        # Upstream reads `./models/...` next to the installed MuseTalk package;
        # keep that path but make it a symlink into the models cache so the
        # files physically live under the cache root.
        import musetalk  # requires _setup to have run first

        package_models_dir = Path(musetalk.__path__[0]).parent / "models"
        models_dir = Path(model_cache_dir("musetalk", "models"))
        models_dir.mkdir(parents=True, exist_ok=True)

        if not os.path.lexists(package_models_dir):
            package_models_dir.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(models_dir, package_models_dir, target_is_directory=True)

        return models_dir

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await MuseTalkLipSyncTaskAction(
            self.owner,
            action,
            self,
            self.pipeline,
            self.config.preset,
            self.device
        ).run(context)

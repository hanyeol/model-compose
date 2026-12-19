from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Any
from abc import abstractmethod
from mindor.dsl.schema.component import CosyvoiceTextToSpeechModelComponentConfig, ModelPrecision
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TextToSpeechActionMethod
from mindor.dsl.schema.action import CommonTextToSpeechModelActionConfig
from mindor.dsl.schema.action import CosyvoiceTextToSpeechModelGenerateActionConfig
from mindor.dsl.schema.action import CosyvoiceTextToSpeechModelCloneActionConfig
from mindor.dsl.schema.action import CosyvoiceTextToSpeechModelDesignActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import PcmStreamResource, WavStreamResource
from mindor.core.foundation.streaming.resources import StreamResource, save_stream_to_temporary_file
from mindor.core.utils.audio import encode_waveform_to_pcm
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import TextToSpeechTaskAction
import os

if TYPE_CHECKING:
    import torch

class CosyvoiceTextToSpeechTaskAction(TextToSpeechTaskAction):
    config: CommonTextToSpeechModelActionConfig
    driver: CosyvoiceTextToSpeechTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: CommonTextToSpeechModelActionConfig,
        driver: CosyvoiceTextToSpeechTaskDriver,
        model: Any,
        sample_rate: int,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, device)

        self.model = model
        self.sample_rate = sample_rate

    async def _generate_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[StreamResource]:
        def _generate() -> List[StreamResource]:
            import numpy as np

            results: List[StreamResource] = []

            for text in texts:
                # inference_* returns a generator of {'tts_speech': tensor} dicts.
                # With stream=False the LLM produces one chunk per normalized
                # sentence; concatenate them so a single input text produces a
                # single output audio.
                chunks: List[Any] = []
                for output in self._invoke(text, params):
                    speech = output["tts_speech"]  # shape (1, samples)
                    chunks.append(speech.detach().cpu().numpy().squeeze(0))

                samples = np.concatenate(chunks, axis=0) if len(chunks) > 1 else chunks[0]
                samples = samples.astype(np.float32)
                frames, channels = encode_waveform_to_pcm(samples)

                results.append(PcmStreamResource(frames, {
                    "sample_rate": str(self.sample_rate),
                    "channels":    str(channels),
                    "bit_depth":   "16",
                }))

            return results

        return await self._run_in_executor(_generate)

    @abstractmethod
    def _invoke(self, text: str, params: Dict[str, Any]) -> Any:
        pass

    async def _resolve_reference_audio(self, context: ComponentActionContext, value: Any) -> str:
        """Decode the reference audio and re-emit it as a 16 kHz mono WAV
        tempfile path. CosyVoice's frontend re-reads the prompt with its own
        load_wav (which in newer torchaudio routes through torchcodec and
        breaks on tensor inputs), so we hand it a plain on-disk WAV path."""
        buffer = await context.render_audio_buffer(value, sample_rate=16000)
        pcm_bytes, channels = encode_waveform_to_pcm(buffer.waveform)

        stream = WavStreamResource(PcmStreamResource(pcm_bytes, {
            "sample_rate": str(buffer.sample_rate),
            "channels":    str(channels),
            "bit_depth":   "16",
        }))

        return await save_stream_to_temporary_file(stream, "wav")

class CosyvoiceTextToSpeechGenerateTaskAction(CosyvoiceTextToSpeechTaskAction):
    config: CosyvoiceTextToSpeechModelGenerateActionConfig

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        voice         = await context.render_variable(self.config.voice)
        speed         = await context.render_scalar(self.config.speed, float, 1.0)
        text_frontend = await context.render_scalar(self.config.text_frontend, bool, True)

        params.update({
            "voice":         voice,
            "speed":         speed,
            "text_frontend": text_frontend,
        })

        return params

    def _invoke(self, text: str, params: Dict[str, Any]) -> Any:
        # inference_sft is defined on the base CosyVoice class. CosyVoice2/3
        # inherit the method but only reach real preset speakers when the
        # loaded model_dir includes an spk2info.pt (typically CosyVoice-300M-SFT
        # or a v2/v3 checkpoint with pre-registered zero-shot speakers).
        if not hasattr(self.model, "inference_sft"):
            raise RuntimeError("The loaded CosyVoice model does not support the 'generate' method.")

        available = getattr(self.model, "list_available_spks", lambda: [])()

        if available and params["voice"] not in available:
            raise ValueError(f"Unknown voice '{params['voice']}'. Available speakers: {available}")

        return self.model.inference_sft(
            tts_text=text,
            spk_id=params["voice"],
            stream=False,
            speed=params["speed"],
            text_frontend=params["text_frontend"],
        )

class CosyvoiceTextToSpeechCloneTaskAction(CosyvoiceTextToSpeechTaskAction):
    config: CosyvoiceTextToSpeechModelCloneActionConfig

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        prompt_wav     = await self._resolve_reference_audio(context, self.config.reference_audio)
        prompt_text    = await context.render_variable(self.config.reference_text)
        speed          = await context.render_scalar(self.config.speed, float, 1.0)
        text_frontend  = await context.render_scalar(self.config.text_frontend, bool, True)

        params.update({
            "prompt_wav":    prompt_wav,
            "prompt_text":   prompt_text,
            "speed":         speed,
            "text_frontend": text_frontend,
        })

        return params

    def _invoke(self, text: str, params: Dict[str, Any]) -> Any:
        # With a transcript, use zero_shot (better speaker similarity). Without
        # one, fall back to cross_lingual — which accepts any language and does
        # not require reference text.
        if params["prompt_text"]:
            return self.model.inference_zero_shot(
                tts_text=text,
                prompt_text=params["prompt_text"],
                prompt_wav=params["prompt_wav"],
                stream=False,
                speed=params["speed"],
                text_frontend=params["text_frontend"],
            )

        return self.model.inference_cross_lingual(
            tts_text=text,
            prompt_wav=params["prompt_wav"],
            stream=False,
            speed=params["speed"],
            text_frontend=params["text_frontend"],
        )

class CosyvoiceTextToSpeechDesignTaskAction(CosyvoiceTextToSpeechTaskAction):
    config: CosyvoiceTextToSpeechModelDesignActionConfig

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        instructions    = await context.render_variable(self.config.instructions)
        reference_audio = await self._resolve_reference_audio(context, self.config.reference_audio)
        speed           = await context.render_scalar(self.config.speed, float, 1.0)
        text_frontend   = await context.render_scalar(self.config.text_frontend, bool, True)

        params.update({
            "instructions":    instructions,
            "reference_audio": reference_audio,
            "speed":           speed,
            "text_frontend":   text_frontend,
        })

        return params

    def _invoke(self, text: str, params: Dict[str, Any]) -> Any:
        # inference_instruct2 only exists on CosyVoice2/3. The original
        # CosyVoice-Instruct model exposes inference_instruct with a different
        # signature (spk_id-based, no prompt wav) — refuse rather than silently
        # loading the wrong path.
        if not hasattr(self.model, "inference_instruct2"):
            raise RuntimeError(
                "The loaded CosyVoice model does not support the 'design' method. "
                "Use family=cosyvoice with a CosyVoice2/3 checkpoint (e.g. FunAudioLLM/CosyVoice2-0.5B)."
            )

        return self.model.inference_instruct2(
            tts_text=text,
            instruct_text=params["instructions"],
            prompt_wav=params["reference_audio"],
            stream=False,
            speed=params["speed"],
            text_frontend=params["text_frontend"],
        )

class CosyvoiceTextToSpeechTaskDriver(ModelTaskDriver):
    config: CosyvoiceTextToSpeechModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.sample_rate: int = 24000
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        # cosyvoice has no pip distribution — clone it from source and add both the
        # repo root and its Matcha-TTS submodule to sys.path (or a venv .pth file).
        # We still declare the runtime deps so the environment matches what the
        # inference paths expect.
        return [
            *torch_requirements("torch==2.10.0", "torchaudio==2.10.0"),
            # torchaudio >=2.9 delegates audio decoding to torchcodec.
            # PyPI default targets CUDA 13; pull the cu128 variant from
            # PyTorch's index to match torch above.
            "torchcodec@https://download.pytorch.org/whl/cu128",
            "accelerate",
            "diffusers",
            "gdown",
            "transformers",
            "librosa",
            "matplotlib",
            "numpy",
            "soundfile",
            "conformer",
            "hydra-core",
            "hyperpyyaml",
            "lightning",
            "modelscope",
            "omegaconf",
            # onnxruntime-gpu >=1.20 links CUDA 13. torch above is cu128, so
            # pin to the last CUDA 12 compatible release to keep everything
             # on the same CUDA major version.
            "onnxruntime-gpu<1.20",
            "openai-whisper",
            "pyarrow",
            "pyworld",
            # setuptools >=81 no longer ships pkg_resources by default; CosyVoice
            # (via its transitive deps) still does `import pkg_resources`.
            "setuptools<81",
            "wget",
            "inflect",
            "wetext",
        ]

    async def _setup(self) -> None:
        # CosyVoice depends on Matcha-TTS at a submodule-pinned commit. Tarball
        # downloads don't include submodules, so we fetch it as a separate top-
        # level `matcha` package.
        if not is_package_installed("cosyvoice", revision="074ca6dc9e80"):
            await install_package_from_github(
                "cosyvoice",
                "https://github.com/FunAudioLLM/CosyVoice.git",
                revision="074ca6dc9e80",
            )

        if not is_package_installed("matcha", revision="dd9105b34bf2"):
            await install_package_from_github(
                "matcha",
                "https://github.com/shivammehta25/Matcha-TTS.git",
                revision="dd9105b34bf2",
            )

    async def _load_model(self) -> None:
        self.model, self.sample_rate, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, int, Any]:
        from cosyvoice.cli.cosyvoice import AutoModel

        # CosyVoice's AutoModel selects CosyVoice / CosyVoice2 / CosyVoice3 based on
        # yaml files inside model_dir, and its upstream snapshot_download is
        # ModelScope-only — so we resolve to a local dir via _provision_model() and
        # let AutoModel dispatch from there.
        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        def _load() -> Tuple[Any, int]:
            # jit/trt/vllm/fp16 are CUDA-only upstream: CosyVoice's AutoModel gates
            # them behind torch.cuda.is_available() and silently disables them on
            # any other backend (mps included). We filter here so the intent is
            # visible in our logs rather than as an upstream warning.
            is_cuda = device.type == "cuda"
            load_jit  = self.config.load_jit  and is_cuda
            load_trt  = self.config.load_trt  and is_cuda
            load_vllm = self.config.load_vllm and is_cuda
            fp16      = (self.config.precision == ModelPrecision.FLOAT16) and is_cuda

            # AutoModel returns CosyVoice / CosyVoice2 / CosyVoice3. Only v2/v3
            # accept load_vllm, so pass it conditionally by peeking at the yaml.
            params: Dict[str, Any] = {
                "model_dir": model_path,
                "load_jit":  load_jit,
                "load_trt":  load_trt,
                "fp16":      fp16,
            }

            cosyvoice2_yaml = os.path.join(model_path, "cosyvoice2.yaml")
            cosyvoice3_yaml = os.path.join(model_path, "cosyvoice3.yaml")

            if load_vllm or (os.path.exists(cosyvoice2_yaml) or os.path.exists(cosyvoice3_yaml)):
                params["load_vllm"] = load_vllm

            model = AutoModel(**params)
            sample_rate = int(getattr(model, "sample_rate", 24000))

            return model, sample_rate

        model, sample_rate = await self._run_in_executor(_load)

        return model, sample_rate, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == TextToSpeechActionMethod.GENERATE:
            return await CosyvoiceTextToSpeechGenerateTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.sample_rate,
                self.device
            ).run(context)

        if action.method == TextToSpeechActionMethod.CLONE:
            return await CosyvoiceTextToSpeechCloneTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.sample_rate,
                self.device
            ).run(context)

        if action.method == TextToSpeechActionMethod.DESIGN:
            return await CosyvoiceTextToSpeechDesignTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.sample_rate,
                self.device
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

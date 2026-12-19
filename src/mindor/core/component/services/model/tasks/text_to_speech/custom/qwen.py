from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Literal, Optional, Dict, List, Set, Annotated, TypeAlias, Any
from abc import abstractmethod
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TextToSpeechActionMethod
from mindor.dsl.schema.action import CommonTextToSpeechModelActionConfig
from mindor.dsl.schema.action import QwenTextToSpeechModelGenerateActionConfig
from mindor.dsl.schema.action import QwenTextToSpeechModelCloneActionConfig
from mindor.dsl.schema.action import QwenTextToSpeechModelDesignActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import PcmStreamResource
from mindor.core.foundation.streaming.resources import StreamResource
from mindor.core.utils.audio import encode_waveform_to_pcm
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import TextToSpeechTaskAction

if TYPE_CHECKING:
    import torch

_QWEN_LANGUAGE_MAP: dict[str, str] = {
    "en": "English",
    "zh": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "de": "German",
    "fr": "French",
    "ru": "Russian",
    "pt": "Portuguese",
    "es": "Spanish",
    "it": "Italian",
}

class QwenTextToSpeechTaskAction(TextToSpeechTaskAction):
    config: CommonTextToSpeechModelActionConfig
    driver: QwenTextToSpeechTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: CommonTextToSpeechModelActionConfig,
        driver: QwenTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, device)

        self.model = model

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        language = await context.render_variable(self.config.language)

        if language:
            language = self._resolve_language(language)

        params.update({
            "language": language,
        })

        return params

    async def _generate_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[StreamResource]:
        def _generate() -> List[StreamResource]:
            import torch

            seed = params.get("seed")

            if seed is not None:
                torch.manual_seed(seed)

            results: List[StreamResource] = []

            for text in texts:
                samples, sample_rate = self._synthesize(text, params)
                frames, channels = encode_waveform_to_pcm(samples[0])

                results.append(PcmStreamResource(frames, {
                    "sample_rate": str(sample_rate),
                    "channels":    str(channels),
                    "bit_depth":   "16",
                }))

            return results

        return await self._run_in_executor(_generate)

    def _resolve_language(self, language: Optional[str]) -> Optional[str]:
        return _QWEN_LANGUAGE_MAP.get(language.split("-")[0])

    @abstractmethod
    def _synthesize(self, text: str, params: Dict[str, Any]) -> Tuple[Any, int]:
        pass

class QwenTextToSpeechGenerateTaskAction(QwenTextToSpeechTaskAction):
    config: QwenTextToSpeechModelGenerateActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: QwenTextToSpeechModelGenerateActionConfig,
        driver: QwenTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, model, device)

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        voice        = await context.render_variable(self.config.voice)
        instructions = await context.render_variable(self.config.instructions)

        params.update({
            "voice":        voice,
            "instructions": instructions,
        })

        return params

    def _synthesize(self, text: str, params: Dict[str, Any]) -> Tuple[Any, int]:
        return self.model.generate_custom_voice(
            text=text,
            language=params["language"],
            speaker=params["voice"],
            instruct=params["instructions"],
        )

class QwenTextToSpeechCloneTaskAction(QwenTextToSpeechTaskAction):
    config: QwenTextToSpeechModelCloneActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: QwenTextToSpeechModelCloneActionConfig,
        driver: QwenTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, model, device)

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        reference_audio       = await context.render_file(self.config.reference_audio)
        reference_text        = await context.render_variable(self.config.reference_text)
        seed                  = await context.render_scalar(self.config.seed, int)
        temperature           = await context.render_scalar(self.config.temperature, float)
        subtalker_temperature = await context.render_scalar(self.config.subtalker_temperature, float)
        max_output_length     = await context.render_scalar(self.config.max_output_length, int)

        params.update({
            "reference_audio":       reference_audio,
            "reference_text":        reference_text,
            "seed":                  seed,
            "temperature":           temperature,
            "subtalker_temperature": subtalker_temperature,
            "max_output_length":     max_output_length,
        })

        return params

    def _synthesize(self, text: str, params: Dict[str, Any]) -> Tuple[Any, int]:
        generation_params: Dict[str, Any] = {}

        if params["temperature"] is not None:
            generation_params["temperature"] = params["temperature"]

        if params["subtalker_temperature"] is not None:
            generation_params["subtalker_temperature"] = params["subtalker_temperature"]

        if params["max_output_length"] is not None:
            generation_params["max_new_tokens"] = params["max_output_length"]

        return self.model.generate_voice_clone(
            text=text,
            language=params["language"],
            ref_audio=params["reference_audio"],
            ref_text=params["reference_text"],
            **generation_params,
        )

class QwenTextToSpeechDesignTaskAction(QwenTextToSpeechTaskAction):
    config: QwenTextToSpeechModelDesignActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: QwenTextToSpeechModelDesignActionConfig,
        driver: QwenTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, model, device)

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        instructions = await context.render_variable(self.config.instructions)

        params.update({
            "instructions": instructions,
        })

        return params

    def _synthesize(self, text: str, params: Dict[str, Any]) -> Tuple[Any, int]:
        return self.model.generate_voice_design(
            text=text,
            language=params["language"],
            instruct=params["instructions"],
        )

class QwenTextToSpeechTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *torch_requirements("torch", "torchaudio"),
            "transformers",
            "qwen_tts",
            "numpy",
            "soundfile",
            "huggingface_hub",
        ]

    async def _load_model(self) -> None:
        self.model, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, torch.device]:
        from qwen_tts import Qwen3TTSModel
        import torch

        # qwen_tts handles model downloading internally via from_pretrained(),
        # so pass the repo ID directly instead of a snapshot_download() path.
        model_path = await self._provision_model(self.config.model)
        device = self._resolve_device(self.config.device)

        def _load() -> Any:
            return Qwen3TTSModel.from_pretrained(
                model_path,
                device_map=device,
                dtype=torch.bfloat16,
                trust_remote_code=True,
            )

        model = await self._run_in_executor(_load)

        return model, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == TextToSpeechActionMethod.GENERATE:
            return await QwenTextToSpeechGenerateTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.device
            ).run(context)

        if action.method == TextToSpeechActionMethod.CLONE:
            return await QwenTextToSpeechCloneTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.device
            ).run(context)

        if action.method == TextToSpeechActionMethod.DESIGN:
            return await QwenTextToSpeechDesignTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.device
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

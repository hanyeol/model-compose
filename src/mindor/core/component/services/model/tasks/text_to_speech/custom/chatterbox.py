from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Literal, Optional, Dict, List, Set, Annotated, Any
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TextToSpeechActionMethod
from mindor.dsl.schema.action import CommonTextToSpeechModelActionConfig
from mindor.dsl.schema.action import ChatterboxTextToSpeechModelGenerateActionConfig
from mindor.dsl.schema.action import ChatterboxTextToSpeechModelCloneActionConfig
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

class ChatterboxTextToSpeechTaskAction(TextToSpeechTaskAction):
    config: CommonTextToSpeechModelActionConfig
    driver: ChatterboxTextToSpeechTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: CommonTextToSpeechModelActionConfig,
        driver: ChatterboxTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, device)

        self.model = model

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        exaggeration = await context.render_scalar(self.config.exaggeration, float)
        cfg_weight   = await context.render_scalar(self.config.cfg_weight, float)
        temperature  = await context.render_scalar(self.config.temperature, float)

        generation_params: Dict[str, Any] = {}
        if exaggeration is not None:
            generation_params["exaggeration"] = exaggeration
        if cfg_weight is not None:
            generation_params["cfg_weight"] = cfg_weight
        if temperature is not None:
            generation_params["temperature"] = temperature

        params["generation"] = generation_params

        return params

    async def _generate_batch(
        self,
        texts: List[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[StreamResource]:
        def _generate() -> List[StreamResource]:
            results: List[StreamResource] = []

            for text in texts:
                samples, sample_rate = self._synthesize(text, params["generation"])
                frames, channels = encode_waveform_to_pcm(samples)

                results.append(PcmStreamResource(frames, {
                    "sample_rate": str(sample_rate),
                    "channels":    str(channels),
                    "bit_depth":   "16",
                }))

            return results

        return await self._run_in_executor(_generate)

    def _synthesize(self, text: str, generation_params: dict) -> Tuple[Any, int]:
        wav = self.model.generate(text, **generation_params)
        return wav.squeeze(0).cpu(), self.model.sr

class ChatterboxTextToSpeechGenerateTaskAction(ChatterboxTextToSpeechTaskAction):
    config: ChatterboxTextToSpeechModelGenerateActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ChatterboxTextToSpeechModelGenerateActionConfig,
        driver: ChatterboxTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, model, device)

class ChatterboxTextToSpeechCloneTaskAction(ChatterboxTextToSpeechTaskAction):
    config: ChatterboxTextToSpeechModelCloneActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ChatterboxTextToSpeechModelCloneActionConfig,
        driver: ChatterboxTextToSpeechTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, model, device)

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        reference_audio = await context.render_file(self.config.reference_audio)

        if reference_audio is not None:
            params["generation"]["audio_prompt_path"] = reference_audio

        return params

class ChatterboxTextToSpeechTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchaudio"),
            "chatterbox-tts",
            "numpy",
            "soundfile"
        ]

    async def _load_model(self) -> None:
        self.model, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, Any]:
        from chatterbox.tts import ChatterboxTTS

        device = self._resolve_device(self.config.device)

        def _load() -> Any:
            return ChatterboxTTS.from_pretrained(str(device))

        model = await self._run_in_executor(_load)

        return model, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        if action.method == TextToSpeechActionMethod.GENERATE:
            return await ChatterboxTextToSpeechGenerateTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.device
            ).run(context)

        if action.method == TextToSpeechActionMethod.CLONE:
            return await ChatterboxTextToSpeechCloneTaskAction(
                self.owner,
                action,
                self,
                self.model,
                self.device
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

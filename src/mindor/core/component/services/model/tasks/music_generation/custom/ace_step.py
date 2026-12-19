from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceModelConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import (
    ModelActionConfig,
    MusicGenerationActionMethod,
    CommonAceStepMusicGenerationModelActionConfig,
    AceStepMusicGenerationModelGenerateActionConfig,
    AceStepMusicGenerationModelCoverActionConfig,
    AceStepMusicGenerationModelRewriteActionConfig,
    AceStepMusicGenerationModelExtendActionConfig,
    AceStepMusicGenerationModelLayerActionConfig,
    AceStepMusicGenerationModelAccompanyActionConfig,
)
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.audio import PcmStreamResource
from mindor.core.utils.audio import encode_waveform_to_pcm
from ......action.media import MediaInputPathResolver
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import MusicGenerationTaskAction
import os, sys, platform

if TYPE_CHECKING:
    from acestep.handler import AceStepHandler
    from acestep.llm_inference import LLMHandler

class AceStepMusicGenerationTaskAction(MusicGenerationTaskAction):
    config: CommonAceStepMusicGenerationModelActionConfig
    driver: AceStepMusicGenerationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: CommonAceStepMusicGenerationModelActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver)

        self.handler: AceStepHandler = handler
        self.llm_handler: Optional[LLMHandler] = llm_handler
        self.thinking_scope: List[str] = thinking_scope

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        duration             = await context.render_variable(self.config.params.duration)
        bpm                  = await context.render_variable(self.config.params.bpm)
        key_scale            = await context.render_variable(self.config.params.key_scale)
        inference_steps      = await context.render_variable(self.config.params.inference_steps)
        guidance_scale       = await context.render_variable(self.config.params.guidance_scale)
        shift                = await context.render_variable(self.config.params.shift)
        use_adg              = await context.render_variable(self.config.params.use_adg)
        time_signature       = await context.render_variable(self.config.params.time_signature)
        audio_cover_strength = await context.render_variable(self.config.params.audio_cover_strength)

        params.update({
            "duration":             duration,
            "bpm":                  bpm,
            "key_scale":            key_scale,
            "inference_steps":      inference_steps,
            "guidance_scale":       guidance_scale,
            "shift":                shift,
            "use_adg":              use_adg,
            "time_signature":       time_signature,
            "audio_cover_strength": audio_cover_strength,
        })

        return params

    async def _resolve_source_paths(self, sources: List[MediaSource]) -> List[Tuple[str, bool]]:
        paths: List[Tuple[str, bool]] = []

        for source in sources:
            path, spooled = await MediaInputPathResolver().resolve(source)
            paths.append((path, spooled))

        return paths

    def _build_generation_params(
        self,
        prompt: Optional[str],
        lyrics: Optional[str],
        params: Dict[str, Any],
        task_type: str,
        src_audio: Optional[str] = None,
        reference_audio: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Any:
        from acestep.inference import GenerationParams

        generation_params = GenerationParams(
            task_type=task_type,
            caption=prompt or "",
            lyrics=lyrics or "",
            duration=int(params["duration"]),
            bpm=int(params["bpm"]),
            keyscale=params["key_scale"] or "",
            timesignature=params["time_signature"] or "",
            inference_steps=int(params["inference_steps"]),
            guidance_scale=float(params["guidance_scale"]),
            shift=float(params["shift"]),
            use_adg=bool(params["use_adg"]),
            audio_cover_strength=float(params["audio_cover_strength"]),
            src_audio=src_audio or None,
            reference_audio=reference_audio or None,
            thinking="codes" in self.thinking_scope,
            use_cot_metas="metas" in self.thinking_scope,
            use_cot_caption="caption" in self.thinking_scope,
            use_cot_language="language" in self.thinking_scope,
        )

        for name, value in (extra or {}).items():
            setattr(generation_params, name, value)

        return generation_params

    def _generate_music(self, generation_params: Any, seed: Optional[int] = None) -> "PcmStreamResource":
        from acestep.inference import generate_music, GenerationConfig

        result = generate_music(
            dit_handler=self.handler,
            llm_handler=self.llm_handler,
            params=generation_params,
            config=GenerationConfig(
                batch_size=1,
                audio_format="wav",
                seeds=[ seed ] if seed is not None else None,
                use_random_seed=bool(seed is None),
            ),
        )

        if not result.success:
            raise RuntimeError(f"Music generation failed: {result.error}")

        frames, channels = encode_waveform_to_pcm(result.audios[0]["tensor"])
        sample_rate = result.audios[0].get("sample_rate", 48000)

        return PcmStreamResource(frames, {
            "sample_rate": str(sample_rate),
            "channels":    str(channels),
            "bit_depth":   "16",
        })

    @staticmethod
    def _cleanup_source_paths(source_paths: List[Tuple[str, bool]]) -> None:
        for path, spooled in source_paths:
            if spooled:
                try:
                    os.remove(path)
                except FileNotFoundError:
                    pass

class AceStepMusicGenerationModelGenerateAction(AceStepMusicGenerationTaskAction):
    config: AceStepMusicGenerationModelGenerateActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AceStepMusicGenerationModelGenerateActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver, handler, llm_handler, thinking_scope)

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        prompt          = await context.render_text(self.config.prompt)
        lyrics          = await context.render_text(self.config.lyrics) if self.config.lyrics is not None else None
        reference_audio = await context.render_file(self.config.reference_audio) if self.config.reference_audio is not None else None

        primary_input      = next((value for value in (prompt, lyrics, reference_audio) if isinstance(value, (StreamIterator, AsyncIterator))), None)
        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = primary_input is not None

        return (prompt, lyrics, reference_audio), primary_input, is_single_input, is_streaming_input

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from acestep.inference import GenerationParams, generate_music, GenerationConfig

        def _generate() -> List[Any]:
            results: List[PcmStreamResource] = []

            for prompt, lyrics, reference_audio in inputs:
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                generation_params = self._build_generation_params(
                    prompt, lyrics, params,
                    task_type="text2music",
                    reference_audio=reference_audio,
                )

                results.append(self._generate_music(generation_params, seed=params["seed"]))

            return results

        return await self._run_in_executor(_generate)

class AceStepMusicGenerationModelCoverAction(AceStepMusicGenerationTaskAction):
    config: AceStepMusicGenerationModelCoverActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AceStepMusicGenerationModelCoverActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver, handler, llm_handler, thinking_scope)

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        source          = await context.render_audio(self.config.source)
        prompt          = await context.render_text(self.config.prompt)
        lyrics          = await context.render_text(self.config.lyrics) if self.config.lyrics is not None else None
        reference_audio = await context.render_file(self.config.reference_audio) if self.config.reference_audio is not None else None

        primary_input      = next((value for value in (source, prompt, lyrics, reference_audio) if isinstance(value, (StreamIterator, AsyncIterator))), None)
        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = primary_input is not None

        return (source, prompt, lyrics, reference_audio), primary_input, is_single_input, is_streaming_input

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from acestep.inference import GenerationParams, generate_music, GenerationConfig

        sources: List[MediaSource] = [ source for source, _, _, _ in inputs ]
        source_paths = await self._resolve_source_paths(sources)

        def _generate() -> List[PcmStreamResource]:
            results: List[PcmStreamResource] = []

            for (_, prompt, lyrics, reference_audio), (src_path, _) in zip(inputs, source_paths):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                generation_params = self._build_generation_params(
                    prompt, lyrics, params,
                    task_type="cover",
                    src_audio=src_path,
                    reference_audio=reference_audio,
                )

                results.append(self._generate_music(generation_params, seed=params["seed"]))

            return results

        try:
            return await self._run_in_executor(_generate)
        finally:
            self._cleanup_source_paths(source_paths)

class AceStepMusicGenerationModelRewriteAction(AceStepMusicGenerationTaskAction):
    config: AceStepMusicGenerationModelRewriteActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AceStepMusicGenerationModelRewriteActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver, handler, llm_handler, thinking_scope)

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        source          = await context.render_audio(self.config.source)
        prompt          = await context.render_text(self.config.prompt)
        lyrics          = await context.render_text(self.config.lyrics) if self.config.lyrics is not None else None
        reference_audio = await context.render_file(self.config.reference_audio) if self.config.reference_audio is not None else None

        primary_input      = next((value for value in (source, prompt, lyrics, reference_audio) if isinstance(value, (StreamIterator, AsyncIterator))), None)
        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = primary_input is not None

        return (source, prompt, lyrics, reference_audio), primary_input, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        params["start_time"] = await context.render_scalar(self.config.start_time, "time")
        params["end_time"]   = await context.render_scalar(self.config.end_time,   "time")

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from acestep.inference import GenerationParams, generate_music, GenerationConfig

        sources: List[MediaSource] = [ source for source, _, _, _ in inputs ]
        source_paths = await self._resolve_source_paths(sources)

        def _generate() -> List[PcmStreamResource]:
            results: List[PcmStreamResource] = []

            for (_, prompt, lyrics, reference_audio), (src_path, _) in zip(inputs, source_paths):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                generation_params = self._build_generation_params(
                    prompt, lyrics, params,
                    task_type="repaint",
                    src_audio=src_path,
                    reference_audio=reference_audio,
                    extra={
                        "repainting_start": float(params["start_time"]),
                        "repainting_end":   float(params["end_time"]),
                    },
                )

                results.append(self._generate_music(generation_params, seed=params["seed"]))

            return results

        try:
            return await self._run_in_executor(_generate)
        finally:
            self._cleanup_source_paths(source_paths)

class AceStepMusicGenerationModelExtendAction(AceStepMusicGenerationTaskAction):
    config: AceStepMusicGenerationModelExtendActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AceStepMusicGenerationModelExtendActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver, handler, llm_handler, thinking_scope)

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        source          = await context.render_audio(self.config.source)
        prompt          = await context.render_text(self.config.prompt)
        lyrics          = await context.render_text(self.config.lyrics) if self.config.lyrics is not None else None
        reference_audio = await context.render_file(self.config.reference_audio) if self.config.reference_audio is not None else None

        primary_input      = next((value for value in (source, prompt, lyrics, reference_audio) if isinstance(value, (StreamIterator, AsyncIterator))), None)
        is_single_input    = not isinstance(prompt, (list, StreamIterator, AsyncIterator))
        is_streaming_input = primary_input is not None

        return (source, prompt, lyrics, reference_audio), primary_input, is_single_input, is_streaming_input

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from acestep.inference import GenerationParams, generate_music, GenerationConfig

        sources: List[MediaSource] = [ source for source, _, _, _ in inputs ]
        source_paths = await self._resolve_source_paths(sources)

        def _generate() -> List[PcmStreamResource]:
            results: List[PcmStreamResource] = []

            for (_, prompt, lyrics, reference_audio), (src_path, _) in zip(inputs, source_paths):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                generation_params = self._build_generation_params(
                    prompt, lyrics, params,
                    task_type="complete",
                    src_audio=src_path,
                    reference_audio=reference_audio,
                )

                results.append(self._generate_music(generation_params, seed=params["seed"]))

            return results

        try:
            return await self._run_in_executor(_generate)
        finally:
            self._cleanup_source_paths(source_paths)

class AceStepMusicGenerationModelLayerAction(AceStepMusicGenerationTaskAction):
    config: AceStepMusicGenerationModelLayerActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AceStepMusicGenerationModelLayerActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver, handler, llm_handler, thinking_scope)

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        source          = await context.render_audio(self.config.source)
        prompt          = await context.render_text(self.config.prompt) if self.config.prompt is not None else None
        lyrics          = await context.render_text(self.config.lyrics) if self.config.lyrics is not None else None
        reference_audio = await context.render_file(self.config.reference_audio) if self.config.reference_audio is not None else None

        primary_input      = next((value for value in (source, prompt, lyrics, reference_audio) if isinstance(value, (StreamIterator, AsyncIterator))), None)
        is_single_input    = not isinstance(source, (list, StreamIterator, AsyncIterator))
        is_streaming_input = primary_input is not None

        return (source, prompt, lyrics, reference_audio), primary_input, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        track_class = await context.render_variable(self.config.track_class)

        if track_class:
            track_class = track_class.replace("-", "_")

        params.update({
            "track_class": track_class,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from acestep.inference import GenerationParams, generate_music, GenerationConfig

        sources: List[MediaSource] = [ source for source, _, _, _ in inputs ]
        source_paths = await self._resolve_source_paths(sources)

        def _generate() -> List[PcmStreamResource]:
            results: List[PcmStreamResource] = []

            for (_, prompt, lyrics, reference_audio), (src_path, _) in zip(inputs, source_paths):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                generation_params = self._build_generation_params(
                    prompt, lyrics, params,
                    task_type="lego",
                    src_audio=src_path,
                    reference_audio=reference_audio,
                    extra={
                        "instruction": self.handler.generate_instruction(
                            task_type="lego", track_name=params["track_class"],
                        ),
                    },
                )

                results.append(self._generate_music(generation_params, seed=params["seed"]))

            return results

        try:
            return await self._run_in_executor(_generate)
        finally:
            self._cleanup_source_paths(source_paths)

class AceStepMusicGenerationModelAccompanyAction(AceStepMusicGenerationTaskAction):
    config: AceStepMusicGenerationModelAccompanyActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AceStepMusicGenerationModelAccompanyActionConfig,
        driver: AceStepMusicGenerationTaskDriver,
        handler: AceStepHandler,
        llm_handler: Optional[LLMHandler],
        thinking_scope: List[str],
    ):
        super().__init__(owner, config, driver, handler, llm_handler, thinking_scope)

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        vocal           = await context.render_audio(self.config.vocal)
        prompt          = await context.render_text(self.config.prompt) if self.config.prompt is not None else None
        reference_audio = await context.render_file(self.config.reference_audio) if self.config.reference_audio is not None else None

        primary_input      = next((value for value in (vocal, prompt, reference_audio) if isinstance(value, (StreamIterator, AsyncIterator))), None)
        is_single_input    = not isinstance(vocal, (list, StreamIterator, AsyncIterator))
        is_streaming_input = primary_input is not None

        return (vocal, prompt, reference_audio), primary_input, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        track_classes = await context.render_variable(self.config.track_classes)

        if track_classes:
            track_classes = [ track.replace("-", "_") for track in track_classes if track ]

        params.update({
            "track_classes": track_classes,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from acestep.inference import GenerationParams, generate_music, GenerationConfig

        vocals: List[MediaSource] = [ vocal for vocal, _, _ in inputs ]
        source_paths = await self._resolve_source_paths(vocals)

        def _generate() -> List[PcmStreamResource]:
            results: List[PcmStreamResource] = []

            for (_, prompt, reference_audio), (src_path, _) in zip(inputs, source_paths):
                if cancellation_token is not None and cancellation_token.is_cancelled():
                    break

                generation_params = self._build_generation_params(
                    prompt, None, params,
                    task_type="complete",
                    src_audio=src_path,
                    reference_audio=reference_audio,
                    extra={
                        "instruction": self.handler.generate_instruction(
                            task_type="complete", complete_track_classes=params["track_classes"],
                        ),
                    },
                )

                results.append(self._generate_music(generation_params, seed=params["seed"]))

            return results

        try:
            return await self._run_in_executor(_generate)
        finally:
            self._cleanup_source_paths(source_paths)

class AceStepMusicGenerationTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.handler: Optional[AceStepHandler] = None
        self.llm_handler: Optional[LLMHandler] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        requirements: List[str] = []

        # Pre-pin torch to match ace-step's Linux pins (cu128 on x86_64, cu130 on aarch64).
        # Windows is left to ace-step's own torch==2.7.1+cu128 pin.
        if sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"):
            requirements.extend(
                torch_requirements("torch==2.10.0", "torchaudio==2.10.0", "torchvision==0.25.0"),
            )

        # Without mlx-lm the 5Hz LM silently falls back to PyTorch/MPS, which is much slower.
        if sys.platform == "darwin" and platform.machine() == "arm64":
            requirements.extend([
                "mlx>=0.25.2",
                "mlx-lm>=0.20.0",
            ])
        else:
            # pip ignores ace-step's [tool.uv.sources], so nano-vllm (vendored fork, not on PyPI)
            # must be pre-installed on every platform where upstream requires it.
            requirements.append(
                "nano-vllm@git+https://github.com/ace-step/ACE-Step-1.5.git#subdirectory=acestep/third_parts/nano-vllm",
            )

        requirements.extend([
            "ace-step@git+https://github.com/ace-step/ACE-Step-1.5.git",
            "numpy",
            "soundfile",
        ])

        return requirements

    async def _load_model(self) -> None:
        if isinstance(self.config.model, HuggingfaceModelConfig):
            raise ValueError("ACE-Step does not support HuggingFace Hub models. Use a local model path instead.")

        model_path = await self._provision_model(self.config.model, prefetch=True)
        self.handler = await self._load_generation_handler(model_path)

        if self.config.thinking_model:
            self.llm_handler = await self._load_llm_handler(model_path)

    async def _unload_model(self) -> None:
        if self.llm_handler is not None:
            self.llm_handler.unload()
            self.llm_handler = None

        self.handler = None

    async def _load_generation_handler(self, model_path: str) -> AceStepHandler:
        from acestep.handler import AceStepHandler
        import torch

        def _load() -> AceStepHandler:
            handler = AceStepHandler()
            handler.initialize_service(
                project_root=model_path,
                config_path=self.config.preset,
                device=str(self._resolve_device(self.config.device)),
            )

            if self.config.precision is not None:
                handler.dtype = self._resolve_torch_dtype(self.config.precision)

            return handler

        return await self._run_in_executor(_load)

    async def _load_llm_handler(self, model_path: str) -> LLMHandler:
        from acestep.llm_inference import LLMHandler
        import torch

        def _load() -> LLMHandler:
            if self.config.precision is not None:
                dtype = self._resolve_torch_dtype(self.config.precision)
            else:
                dtype = None

            handler = LLMHandler()
            status, success = handler.initialize(
                # Mirror the DiT handler's convention: project_root=<model_path>, so the LM
                # checkpoint lives under <model_path>/checkpoints/<thinking_model>.
                checkpoint_dir=os.path.join(model_path, "checkpoints"),
                lm_model_path=self.config.thinking_model,
                device=self._resolve_device(self.config.device).type,
                dtype=dtype,
            )

            if not success:
                raise RuntimeError(f"Failed to initialize 5Hz LM: {status}")

            return handler

        return await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        thinking_scope = list(self.config.thinking_scope) if self.llm_handler is not None else []

        if action.method == MusicGenerationActionMethod.GENERATE:
            return await AceStepMusicGenerationModelGenerateAction(
                self.owner,
                action,
                self,
                self.handler,
                self.llm_handler,
                thinking_scope
            ).run(context)

        if action.method == MusicGenerationActionMethod.COVER:
            return await AceStepMusicGenerationModelCoverAction(
                self.owner,
                action,
                self,
                self.handler,
                self.llm_handler,
                thinking_scope
            ).run(context)

        if action.method == MusicGenerationActionMethod.REWRITE:
            return await AceStepMusicGenerationModelRewriteAction(
                self.owner,
                action,
                self,
                self.handler,
                self.llm_handler,
                thinking_scope
            ).run(context)

        if action.method == MusicGenerationActionMethod.EXTEND:
            return await AceStepMusicGenerationModelExtendAction(
                self.owner,
                action,
                self,
                self.handler,
                self.llm_handler,
                thinking_scope
            ).run(context)

        if action.method == MusicGenerationActionMethod.LAYER:
            return await AceStepMusicGenerationModelLayerAction(
                self.owner,
                action,
                self,
                self.handler,
                self.llm_handler,
                thinking_scope
            ).run(context)

        if action.method == MusicGenerationActionMethod.ACCOMPANY:
            return await AceStepMusicGenerationModelAccompanyAction(
                self.owner,
                action,
                self,
                self.handler,
                self.llm_handler,
                thinking_scope
            ).run(context)

        raise ValueError(f"Unknown method: {action.method}")

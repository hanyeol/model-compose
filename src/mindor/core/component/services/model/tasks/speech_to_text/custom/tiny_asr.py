from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig, TinyAsrSpeechToTextModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, TinyAsrSpeechToTextModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import AudioBufferStreamer
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.audio import encode_waveform_to_pcm
from mindor.core.logger import logging
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import SpeechToTextTaskAction
import os, wave, tempfile

if TYPE_CHECKING:
    import numpy as np

_SAMPLE_RATE = 16000

class TinyAsrSpeechToTextTaskAction(SpeechToTextTaskAction):
    config: TinyAsrSpeechToTextModelActionConfig
    driver: TinyAsrSpeechToTextTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: TinyAsrSpeechToTextModelActionConfig,
        driver: TinyAsrSpeechToTextTaskDriver,
        model: Any,
    ):
        super().__init__(owner, config, driver, device=None)

        self.model: Any = model

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        if params["span"] is not None:
            raise ValueError("`span` is not supported by the tinyasr speech-to-text driver.")

        return params

    async def _transcribe_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[str], List[AsyncIterator[str]], List[List[Dict[str, Any]]], List[AsyncIterator[Dict[str, Any]]]]:
        waveforms = await self._preprocess_audio(audios)

        def _transcribe() -> List[Any]:
            results: List[Any] = []

            for waveform in waveforms:
                # File mode (beam=4) via Model.transcribe gives higher accuracy
                # than the live session API (beam=1); use a temp WAV per clip.
                pcm_bytes, _ = encode_waveform_to_pcm(waveform, format="s16le")

                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    path = tmp.name

                try:
                    with wave.open(path, "wb") as wav:
                        wav.setnchannels(1)
                        wav.setsampwidth(2)
                        wav.setframerate(_SAMPLE_RATE)
                        wav.writeframes(pcm_bytes)

                    transcribe_kwargs: Dict[str, Any] = {}
                    if params["language"] is not None:
                        transcribe_kwargs["language"] = params["language"]

                    result = self.model.transcribe(path, **transcribe_kwargs)
                finally:
                    os.unlink(path)

                results.append(self._build_result(result, params))

            return results

        results = await self._run_in_executor(_transcribe)

        if streaming:
            # TinyASR's file mode returns after full decoding; there is no
            # token-level stream. Re-emit per-segment chunks so the caller's
            # streaming contract holds.
            streams: List[AsyncIterator[Any]] = []

            for result in results:
                async def _stream_chunk_generator(result=result):
                    if isinstance(result, list):
                        for segment in result:
                            yield { "type": "segment", **segment }
                    else:
                        yield result

                streams.append(_stream_chunk_generator())

            return streams

        return results

    async def _preprocess_audio(self, audios: List[MediaSource]) -> List[np.ndarray]:
        waveforms: List[np.ndarray] = []

        for audio in audios:
            audio = await AudioBufferStreamer(audio, sample_rate=_SAMPLE_RATE, channel="mono").collect()
            waveforms.append(audio.waveform)

        return waveforms

    def _build_result(self, result: Any, params: Dict[str, Any]) -> Union[str, List[Dict[str, Any]]]:
        if not params["return_timestamps"]:
            text = getattr(result, "text", None)
            if text is not None:
                return text
            # Fallback for binding revisions that omit `.text`.
            return "".join(word.text for word in result.words)

        words = list(result.words)

        if not words:
            return []

        if params["timestamp_level"] == "word":
            return [
                {
                    "text":        "".join(word.text for word in words),
                    "start_time":  float(words[0].start),
                    "end_time":    float(words[-1].end),
                    "words": [
                        {
                            "text":        word.text,
                            "start_time":  float(word.start),
                            "end_time":    float(word.end),
                            "probability": None,
                        }
                        for word in words
                    ],
                }
            ]

        # Segment-level: TinyASR has no inherent segmentation, so the whole
        # utterance is emitted as one segment.
        return [
            {
                "text":       "".join(word.text for word in words),
                "start_time": float(words[0].start),
                "end_time":   float(words[-1].end),
                "words":      None,
            }
        ]

class TinyAsrSpeechToTextTaskDriver(ModelTaskDriver):
    config: TinyAsrSpeechToTextModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            "tinyasr",
        ]

    async def _load_model(self) -> None:
        self.model = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None

    async def _load_pretrained_model(self) -> Any:
        from tinyasr import Model

        if self.config.device not in ("auto", "cpu"):
            # TinyASR is a CPU-only INT4 engine; GPU hints have no effect.
            logging.warning(
                f"TinyASR runs on CPU only; ignoring device={self.config.device!r}."
            )

        pack = self.config.pack
        threads = self.config.threads
        offline = self.config.offline

        def _load() -> Any:
            return Model(pack, threads=threads, offline=offline)

        return await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await TinyAsrSpeechToTextTaskAction(
            self.owner,
            action,
            self,
            self.model,
        ).run(context)

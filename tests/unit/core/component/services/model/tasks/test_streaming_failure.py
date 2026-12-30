"""A generation thread that dies mid-stream must not look like a finished stream.

Every local driver that streams from a worker thread is driven through its real
`_generate_batch` / `_transcribe_batch`, with only the model stubbed out: it emits
two tokens and then raises. The consumer has to receive the partial text followed
by the original exception. Swallowing it turns an out-of-memory error into a
truncated but "completed" task.
"""

from __future__ import annotations

import asyncio
import importlib
from typing import Any, Callable, Dict, List

import pytest

from tests.async_helpers import make_mock_action_owner

TASKS = "mindor.core.component.services.model.tasks"


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeTokenizer:
    """Maps every token to one word; just enough for `TextIteratorStreamer`."""

    def __call__(self, texts, **kwargs):
        import torch

        return { "input_ids": torch.zeros((len(texts), 1), dtype=torch.long) }

    def decode(self, token_ids, **kwargs) -> str:
        return "".join("tok " for _ in token_ids)


class FakeProcessor:
    """Covers the vision (`__call__`) and speech request shapes used by the drivers."""

    tokenizer = FakeTokenizer()

    def __call__(self, *args, **kwargs):
        import torch
        from transformers import BatchFeature

        return BatchFeature({
            "input_ids": torch.zeros((1, 1), dtype=torch.long),
            "input_features": torch.zeros((1, 1)),
        })

    def apply_transcription_request(self, **kwargs):
        return self()

    def apply_chat_template(self, *args, **kwargs) -> str:
        return "prompt"


class FailingModel:
    def __init__(self):
        import torch

        self.dtype = torch.float32

    def generate(self, streamer, **kwargs):
        import torch

        streamer.put(torch.zeros((1, 1), dtype=torch.long)) # prompt, skipped by the streamer
        streamer.put(torch.tensor([ 5 ]))
        streamer.put(torch.tensor([ 5 ]))

        raise RuntimeError("CUDA out of memory")


def _make_action(module: str, name: str, **attributes: Any) -> Any:
    action_class = getattr(importlib.import_module(f"{TASKS}.{module}"), name)
    action = action_class.__new__(action_class)
    action.owner = make_mock_action_owner()

    for key, value in attributes.items():
        setattr(action, key, value)

    return action


async def _stream_text_generation() -> Any:
    from mindor.dsl.schema.action.impl.model.tasks.text_generation.impl.common import ResponseFormatType

    action = _make_action("text_generation.huggingface", "HuggingfaceTextGenerationTaskAction", model=FailingModel(), tokenizer=FakeTokenizer(), device="cpu")
    params = { "num_return_sequences": 1, "tokenizer": {}, "generation": {}, "stop_sequences": None, "response_format": { "type": ResponseFormatType.TEXT } }

    return (await action._generate_batch([ "q" ], params, True))[0][0]


async def _stream_text_to_text() -> Any:
    action = _make_action("text_to_text.huggingface", "HuggingfaceTextToTextTaskAction", model=FailingModel(), tokenizer=FakeTokenizer(), device="cpu")
    params = { "num_return_sequences": 1, "tokenizer": {}, "generation": {}, "stop_sequences": None }

    return (await action._generate_batch([ "q" ], params, True))[0][0]


async def _stream_image_to_text() -> Any:
    action = _make_action("image_to_text.huggingface", "HuggingfaceImageToTextTaskAction", model=FailingModel(), processor=FakeProcessor(), device="cpu")
    params = { "num_return_sequences": 1, "processor": {}, "generation": {}, "stop_sequences": None }

    return (await action._generate_batch([ None ], None, params, True))[0][0]


async def _stream_image_text_to_text() -> Any:
    action = _make_action("image_text_to_text.huggingface", "HuggingfaceImageTextToTextTaskAction", model=FailingModel(), processor=FakeProcessor(), device="cpu")
    params = { "num_return_sequences": 1, "processor": {}, "generation": {}, "stop_sequences": None }

    return (await action._generate_batch([ "q" ], [], None, params, True))[0][0]


async def _preprocess_audio(audios: List[Any]) -> List[Any]:
    return audios


async def _stream_whisper() -> Any:
    action = _make_action("speech_to_text.huggingface.architectures.whisper", "WhisperHuggingfaceSpeechToTextTaskAction", model=FailingModel(), processor=FakeProcessor(), device="cpu", _preprocess_audio=_preprocess_audio)
    params = { "return_timestamps": False, "timestamp_level": None, "chunk_length": None, "generation": {} }

    return (await action._transcribe_batch([ None ], params, True))[0]


async def _stream_voxtral() -> Any:
    action = _make_action("speech_to_text.huggingface.architectures.voxtral", "VoxtralHuggingfaceSpeechToTextTaskAction", model=FailingModel(), processor=FakeProcessor(), device="cpu", _preprocess_audio=_preprocess_audio)
    params = { "language": None, "generation": {} }

    return (await action._transcribe_batch([ None ], params, True))[0]


async def _collect_until_error(stream: Any) -> tuple[str, BaseException | None]:
    text = ""

    try:
        async for chunk in stream:
            text += chunk
    except Exception as e:
        return text, e

    return text, None


HUGGINGFACE_DRIVERS: Dict[str, Callable[[], Any]] = {
    "text-generation":    _stream_text_generation,
    "text-to-text":       _stream_text_to_text,
    "image-to-text":      _stream_image_to_text,
    "image-text-to-text": _stream_image_text_to_text,
    "whisper":            _stream_whisper,
    "voxtral":            _stream_voxtral,
}


class TestHuggingfaceDrivers:
    @pytest.mark.anyio
    @pytest.mark.parametrize("driver", list(HUGGINGFACE_DRIVERS))
    async def test_generation_error_reaches_the_consumer(self, driver, monkeypatch):
        pytest.importorskip("torch")
        pytest.importorskip("transformers")

        if driver == "image-text-to-text":
            # Image decoding is irrelevant here; hand the batch straight through.
            async def _collect_images(images):
                return [ [] ]

            monkeypatch.setattr(f"{TASKS}.image_text_to_text.huggingface.collect_images", _collect_images)

        stream = await HUGGINGFACE_DRIVERS[driver]()
        text, error = await asyncio.wait_for(_collect_until_error(stream), timeout=10)

        assert text.split() == [ "tok", "tok" ]
        assert isinstance(error, RuntimeError) and "CUDA out of memory" in str(error)


class TestLlamaCppDriver:
    def _make_action(self, generate_sequences: Callable[..., Any]) -> Any:
        return _make_action("text_generation.llamacpp", "LlamaCppTextGenerationTaskAction", _generate_sequences=generate_sequences)

    def _params(self, num_return_sequences: int = 1) -> Dict[str, Any]:
        from mindor.dsl.schema.action.impl.model.tasks.text_generation.impl.common import ResponseFormatType

        return { "num_return_sequences": num_return_sequences, "generation": {}, "response_format": { "type": ResponseFormatType.TEXT } }

    @pytest.mark.anyio
    async def test_decode_error_reaches_every_sequence(self):
        def _generate_sequences(texts, num_return_sequences, generation_params, grammar, grammar_triggers, streams, cancellation_token):
            streams[0][0].push("The answer ")
            raise RuntimeError("llama_decode failed")

        streams = await self._make_action(_generate_sequences)._generate_batch([ "q" ], self._params(2), True)
        first, second = await asyncio.wait_for(asyncio.gather(*[ _collect_until_error(stream) for stream in streams[0] ]), timeout=10)

        assert first[0] == "The answer " and "llama_decode failed" in str(first[1])
        assert second[0] == "" and "llama_decode failed" in str(second[1])

    @pytest.mark.anyio
    async def test_successful_decode_still_ends_normally(self):
        def _generate_sequences(texts, num_return_sequences, generation_params, grammar, grammar_triggers, streams, cancellation_token):
            streams[0][0].push("42")

        streams = await self._make_action(_generate_sequences)._generate_batch([ "q" ], self._params(), True)

        assert await asyncio.wait_for(_collect_until_error(streams[0][0]), timeout=10) == ("42", None)

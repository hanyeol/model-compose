"""Unit tests for `BatchTextIteratorStreamer`.

`generate()` runs on its own thread, so an exception raised there reaches the
consumer only if the streamer carries it over. These tests pin that contract
without needing transformers installed: `TextIteratorStreamer` is replaced by a
queue-backed stand-in with the same put/end/iterate surface.
"""

from __future__ import annotations

import sys
from queue import Queue
from threading import Thread
from types import SimpleNamespace

import pytest

from mindor.core.component.services.model.base.huggingface.streamer import BatchTextIteratorStreamer


class FakeTextIteratorStreamer:
    _END = object()

    def __init__(self, tokenizer, skip_prompt=False, timeout=None, **decode_kwargs):
        self.queue: Queue = Queue()

    def push(self, text: str) -> None:
        self.queue.put(text)

    def end(self) -> None:
        self.queue.put(self._END)

    def __iter__(self):
        return self

    def __next__(self) -> str:
        item = self.queue.get(timeout=5)

        if item is self._END:
            raise StopIteration

        return item


@pytest.fixture
def streamer(monkeypatch) -> BatchTextIteratorStreamer:
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(TextIteratorStreamer=FakeTextIteratorStreamer))

    return BatchTextIteratorStreamer(tokenizer=None, batch_size=2)


def _drain(sequence) -> tuple[list[str], BaseException | None]:
    chunks: list[str] = []

    try:
        for chunk in sequence:
            chunks.append(chunk)
    except BaseException as e:
        return chunks, e

    return chunks, None


class TestBatchTextIteratorStreamer:
    def test_end_finishes_every_sequence_normally(self, streamer):
        streamer.streamers[0].push("a")
        streamer.streamers[1].push("b")
        streamer.end()

        assert _drain(streamer[0]) == (["a"], None)
        assert _drain(streamer[1]) == (["b"], None)

    def test_fail_raises_after_buffered_text(self, streamer):
        error = RuntimeError("CUDA out of memory")
        streamer.streamers[0].push("a1")
        streamer.streamers[0].push("a2")
        streamer.fail(error)

        # Text produced before the failure is still delivered, on every sequence.
        assert _drain(streamer[0]) == (["a1", "a2"], error)
        assert _drain(streamer[1]) == ([], error)

    def test_fail_wakes_a_consumer_already_waiting(self, streamer):
        outcome = []
        consumer = Thread(target=lambda: outcome.append(_drain(streamer[0])))
        consumer.start()

        error = RuntimeError("boom")
        streamer.fail(error)
        consumer.join(timeout=5)

        assert outcome == [([], error)]

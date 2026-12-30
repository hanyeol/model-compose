from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Iterator, List

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizer, TextIteratorStreamer
    from torch import Tensor

class BatchTextIteratorStreamer:
    """Fan-out wrapper around N TextIteratorStreamer instances, one per batch sequence.

    `model.generate()` calls `put(value)` once with the prompt (shape:
    ``(batch_size, prompt_len)``) and then once per generation step with the
    newly produced tokens (shape: ``(batch_size,)``). For each call this
    splits the sequences and forwards a batch-size-1 slice to the matching inner
    streamer, so each sequence can be consumed as an independent token iterator.

    The standard ``TextIteratorStreamer`` rejects ``batch_size > 1`` outright,
    which makes it incompatible with batched ``generate()``. Use this instead
    when you need per-sequence streaming from a single batched generation call.

    ``generate()`` runs on its own thread, so an exception there never reaches
    the consumer by itself. The thread must finish with exactly one of ``end()``
    or ``fail(error)``; after ``fail``, every sequence still yields the text
    produced so far and then raises, so a truncated output cannot pass for a
    complete one.
    """
    def __init__(
        self,
        tokenizer: PreTrainedTokenizer,
        batch_size: int,
        skip_prompt: bool = False,
        timeout: Optional[float] = None,
        **decode_kwargs,
    ):
        from transformers import TextIteratorStreamer

        self.streamers: List[TextIteratorStreamer] = [
            TextIteratorStreamer(tokenizer, skip_prompt=skip_prompt, timeout=timeout, **decode_kwargs)
            for _ in range(batch_size)
        ]
        self.batch_size: int = batch_size

        self._error: Optional[BaseException] = None

    def put(self, value: Tensor) -> None:
        if value.ndim == 1:
            for index, streamer in enumerate(self.streamers):
                streamer.put(value[index:index + 1])
            return

        if value.shape[0] != self.batch_size:
            raise ValueError(
                f"BatchTextIteratorStreamer received value with batch dim {value.shape[0]} "
                f"but was configured for batch_size={self.batch_size}"
            )

        for index, streamer in enumerate(self.streamers):
            streamer.put(value[index:index + 1])

    def end(self) -> None:
        for streamer in self.streamers:
            streamer.end()

    def fail(self, error: BaseException) -> None:
        self._error = error
        self.end()

    def __getitem__(self, index: int) -> Iterator[str]:
        return self._stream_sequence(self.streamers[index])

    def __len__(self) -> int:
        return self.batch_size

    def _stream_sequence(self, streamer: TextIteratorStreamer) -> Iterator[str]:
        yield from streamer

        if self._error is not None:
            raise self._error

from __future__ import annotations
from typing import TYPE_CHECKING

from typing import List

if TYPE_CHECKING:
    import numpy as np

class FrameRingBuffer:
    """Sliding ndarray ring indexed by absolute element offset.

    Holds fixed-size ndarray frames addressed by a monotonically increasing
    offset (e.g. audio sample index, video frame index). `extract` returns the
    concatenated slice covering an `[start, end)` offset range; `trim_before`
    drops whole frames that end at or before a cutoff so the ring never grows
    unbounded in a streaming consumer.

    Frames must share the same length (`frame_size`). The ring does not track
    channel/dtype — callers pass whatever ndarray shape fits their pipeline.
    """

    def __init__(self, frame_size: int):
        self._frame_size: int = frame_size
        self._frames: List[np.ndarray] = []
        self._start_offset: int = 0

    def append(self, frame: np.ndarray) -> None:
        self._frames.append(frame)

    def extract(self, start_offset: int, end_offset: int) -> np.ndarray:
        import numpy as np

        if not self._frames or end_offset <= start_offset:
            return np.zeros(0, dtype=np.float32)

        values = np.concatenate(self._frames)
        rel_start = max(0, start_offset - self._start_offset)
        rel_end = min(values.shape[-1], end_offset - self._start_offset)

        return values[rel_start:rel_end]

    def trim_before(self, cutoff_offset: int) -> None:
        # Drop whole frames only; partial frames stay so a subsequent extract
        # can still reach into the trailing elements of a boundary frame.
        drop_count = max(0, (cutoff_offset - self._start_offset) // self._frame_size)

        if drop_count > 0:
            del self._frames[:drop_count]
            self._start_offset += drop_count * self._frame_size

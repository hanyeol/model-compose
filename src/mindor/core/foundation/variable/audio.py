from __future__ import annotations
from typing import TYPE_CHECKING

from typing import List, Literal, Optional, Union, Any
from collections.abc import AsyncIterator, AsyncIterable
from ..streaming.audio import create_audio_source, AudioBufferStreamer, AudioBufferStreamIterator, PcmStreamResource
from ...utils.audio import AudioBuffer
from ..streaming.media import MediaSource
from ..streaming.iterators import StreamIterator, StreamChunkIterator

if TYPE_CHECKING:
    AudioBufferValue = Union[AudioBuffer, AudioBufferStreamIterator]

class AudioArrayValue:
    """A materialized or streaming array of audio sources.

    Backed by either a `List[MediaSource]` (re-iterable) or an
    `AsyncIterable[MediaSource]` (one-shot). Consumers use `async for` to
    iterate lazily, or `await collect()` when the full list is needed.
    """
    def __init__(self, source: Union[List[MediaSource], AsyncIterable[MediaSource]], is_single: bool = False):
        self.source: Union[List[MediaSource], AsyncIterable[MediaSource]] = source
        self.is_single: bool = is_single

    def __aiter__(self) -> AsyncIterator[MediaSource]:
        if isinstance(self.source, list):
            async def _iterate():
                for item in self.source:
                    yield item
            return _iterate()

        return self.source.__aiter__()

    async def collect(self) -> List[MediaSource]:
        if isinstance(self.source, AsyncIterable):
            return [ item async for item in self.source ]

        return self.source

class AudioBufferArrayValue:
    """A materialized or streaming array of audio buffers.

    Backed by either a ``List[AudioBufferValue]``
    (re-iterable) or an ``AsyncIterable[AudioBufferValue]``
    (one-shot). Consumers use ``async for`` to iterate lazily, or ``await collect()``
    when the full list of ``AudioBuffer`` values is needed — streaming iterators in
    the source are collected on demand.
    """
    def __init__(self, source: Union[List[AudioBufferValue], AsyncIterable[AudioBufferValue]], is_single: bool = False):
        self.source: Union[List[AudioBufferValue], AsyncIterable[AudioBufferValue]] = source
        self.is_single: bool = is_single

    def __aiter__(self) -> AsyncIterator[AudioBufferValue]:
        if isinstance(self.source, list):
            async def _iterate():
                for item in self.source:
                    yield item

            return _iterate()

        return self.source.__aiter__()

    async def collect(self) -> List[AudioBuffer]:
        items = [ item async for item in self.source ] if isinstance(self.source, AsyncIterable) else self.source
        audios: List[AudioBuffer] = []

        for item in items:
            if isinstance(item, AudioBufferStreamIterator):
                item = await item.collect()
            audios.append(item)

        return audios

class AudioValueRenderer:
    async def render_array(
        self,
        value: Any,
        item_is_list: bool = False,
        single_as_array: bool = False,
    ) -> Optional[Union[AudioArrayValue, List[Optional[AudioArrayValue]], AsyncIterator[Any]]]:
        """Render an audio array (or a nested list of them, with ``item_is_list=True``).

        With ``item_is_list=False`` (default) each ``value`` element is a single
        audio source, and nested lists are interpreted as a batch of audio arrays.
        With ``item_is_list=True`` each ``value`` element is itself a group of
        audio refs; the batch axis is always an explicit Python list, with
        non-batch inputs collapsing to a one-element list.
        """
        # Fragmented streams represent a single logical audio array delivered
        # in pieces — fall through to `_render_element_array` which wraps them
        # into one streaming AudioArrayValue.
        if isinstance(value, (StreamIterator, AsyncIterator)) and not self._is_fragmented_stream(value):
            async def _iterate():
                async for chunk in value:
                    if item_is_list:
                        yield await self._render_element_array(chunk, single_as_array=True)
                    else:
                        yield await self._render_element_array(chunk, single_as_array)

            # Preserve StreamChunkIterator type for downstream isinstance checks.
            if isinstance(value, StreamChunkIterator):
                return StreamChunkIterator(_iterate(), is_fragmented=value.is_fragmented)

            return _iterate()

        if item_is_list:
            if self._is_nested_element_array(value):
                return [ await self._render_element_array(item, single_as_array=True) for item in value ]

            if single_as_array and value is not None:
                return [ await self._render_element_array(value, single_as_array=True) ]

            return None

        if self._is_nested_element_array(value):
            return [ await self._render_element_array(item, single_as_array) for item in value ]

        return await self._render_element_array(value, single_as_array)

    async def render(
        self,
        value: Any
    ) -> Optional[Union[MediaSource, List[Optional[MediaSource]], AsyncIterator[Optional[MediaSource]]]]:
        if isinstance(value, (StreamIterator, AsyncIterator)):
            async def _iterate():
                async for chunk in value:
                    yield await self._render_element(chunk)

            # Preserve StreamChunkIterator type for downstream isinstance checks.
            if isinstance(value, StreamChunkIterator):
                return StreamChunkIterator(_iterate(), is_fragmented=value.is_fragmented)

            return _iterate()

        if isinstance(value, (list, tuple)):
            return [ await self._render_element(item) for item in value ]

        return await self._render_element(value)

    async def _render_element_array(self, value: Any, single_as_array: bool = False) -> Optional[AudioArrayValue]:
        if isinstance(value, AudioArrayValue):
            return value

        if self._is_fragmented_stream(value):
            async def _iterate():
                async for item in value:
                    audio = await self._render_element(item)
                    if audio is not None:
                        yield audio
            return AudioArrayValue(_iterate())

        if isinstance(value, (list, tuple)):
            return AudioArrayValue([ await self._render_element(item) for item in value ])

        if single_as_array and value is not None:
            audio = await self._render_element(value)
            if audio is not None:
                return AudioArrayValue([ audio ], is_single=True)

        if value is not None:
            raise TypeError(
                f"expected an audio array (list, AudioArrayValue, or fragmented stream) "
                f"but got a single audio. Join a per-item stream with \"+\"."
            )

        return None

    async def _render_element(self, value: Any) -> Optional[MediaSource]:
        if value is not None:
            return create_audio_source(value)

        return None

    def _is_nested_element_array(self, value: Any) -> bool:
        """True when ``value`` is a list of element arrays — a top-level
        list whose first item is itself an element array or a fragmented
        stream.
        """
        if isinstance(value, (list, tuple)) and len(value) > 0:
            if self._is_element_array(value[0]) or self._is_fragmented_stream(value[0]):
                return True

        return False

    def _is_element_array(self, value: Any) -> bool:
        """True when ``value`` is a batch of audio refs — a list/tuple of
        refs or an already-materialized ``AudioArrayValue``.
        """
        return isinstance(value, (list, tuple, AudioArrayValue))

    def _is_fragmented_stream(self, value: Any) -> bool:
        """True when ``value`` is a fragmented ``StreamChunkIterator`` — one
        logical audio array delivered in pieces.
        """
        return isinstance(value, StreamChunkIterator) and value.is_fragmented

class AudioBufferValueRenderer:
    def __init__(
        self,
        sample_rate: Optional[int] = None,
        channel: Optional[Union[int, Literal["mono"]]] = None,
        frame_size: Optional[int] = None,
        pad_final: bool = True,
    ):
        self.sample_rate = sample_rate
        self.channel = channel
        self.frame_size = frame_size
        self.pad_final = pad_final

    async def render_array(
        self,
        value: Any,
        collect: bool = True,
        single_as_array: bool = False,
    ) -> Optional[Union[AudioBufferArrayValue, List[Optional[AudioBufferArrayValue]], AsyncIterator[Optional[AudioBufferArrayValue]]]]:
        # Fragmented streams represent a single logical audio buffer array
        # delivered in pieces — fall through to `_render_element_array` which
        # wraps them into one streaming AudioBufferArrayValue.
        if isinstance(value, (StreamIterator, AsyncIterator)) and not self._is_fragmented_stream(value):
            async def _iterate():
                async for chunk in value:
                    yield await self._render_element_array(chunk, collect=collect, single_as_array=single_as_array)

            # Preserve StreamChunkIterator type for downstream isinstance checks.
            if isinstance(value, StreamChunkIterator):
                return StreamChunkIterator(_iterate(), is_fragmented=value.is_fragmented)

            return _iterate()

        if self._is_nested_element_array(value):
            return [ await self._render_element_array(item, collect=collect, single_as_array=single_as_array) for item in value ]

        return await self._render_element_array(value, collect=collect, single_as_array=single_as_array)

    async def render(
        self,
        value: Any,
        collect: bool = True,
    ) -> Optional[Union[AudioBufferValue, List[Optional[AudioBufferValue]], AsyncIterator[Optional[AudioBufferValue]]]]:
        # Fragmented streams represent a single logical audio buffer delivered
        # in pieces — fall through to ``_render_element`` so ``collect`` decides
        # whether to materialize into one AudioBuffer or pass the stream through.
        if isinstance(value, (StreamIterator, AsyncIterator)) and not self._is_fragmented_stream(value):
            async def _iterate():
                async for chunk in value:
                    yield await self._render_element(chunk, collect=collect)

            # Preserve StreamChunkIterator type for downstream isinstance checks.
            if isinstance(value, StreamChunkIterator):
                return StreamChunkIterator(_iterate(), is_fragmented=value.is_fragmented)

            return _iterate()

        if isinstance(value, (list, tuple)):
            return [ await self._render_element(item, collect=collect) for item in value ]

        return await self._render_element(value, collect=collect)

    async def _render_element_array(self, value: Any, collect: bool = True, single_as_array: bool = False) -> Optional[AudioBufferArrayValue]:
        if isinstance(value, AudioBufferArrayValue):
            return value

        if self._is_fragmented_stream(value):
            async def _iterate():
                async for item in value:
                    rendered = await self._render_element(item, collect=collect)
                    if rendered is not None:
                        yield rendered
            return AudioBufferArrayValue(_iterate())

        if isinstance(value, (list, tuple)):
            return AudioBufferArrayValue([ await self._render_element(item, collect=collect) for item in value ])

        if single_as_array and value is not None:
            item = await self._render_element(value, collect=collect)
            if item is not None:
                return AudioBufferArrayValue([ item ], is_single=True)

        if value is not None:
            raise TypeError(
                f"expected an audio buffer array (list, AudioBufferArrayValue, or fragmented stream) "
                f"but got a single audio buffer. Join a per-item stream with \"+\"."
            )

        return None

    async def _render_element(self, value: Any, collect: bool = True) -> Optional[AudioBufferValue]:
        if isinstance(value, PcmStreamResource) and isinstance(value.samples, AudioBufferStreamIterator):
            value = value.samples

        if isinstance(value, AudioBufferStreamIterator):
            if value.matches(self.sample_rate, self.channel):
                return (await value.collect()) if collect else value
            value = PcmStreamResource(value)

        if isinstance(value, AudioBuffer):
            if value.matches(self.sample_rate, self.channel):
                return value if collect else AudioBufferStreamIterator.from_single(value)
            value = PcmStreamResource(AudioBufferStreamIterator.from_single(value))

        if value is not None:
            streamer = AudioBufferStreamer(
                create_audio_source(value),
                sample_rate=self.sample_rate,
                channel=self.channel,
                frame_size=self.frame_size,
                pad_final=self.pad_final,
            )
            return (await streamer.collect()) if collect else (await streamer.as_iterator())

        return None

    def _is_nested_element_array(self, value: Any) -> bool:
        """True when ``value`` is a list of element arrays — a top-level
        list whose first item is itself an element array or a fragmented
        stream.
        """
        if isinstance(value, (list, tuple)) and len(value) > 0:
            if self._is_element_array(value[0]) or self._is_fragmented_stream(value[0]):
                return True

        return False

    def _is_element_array(self, value: Any) -> bool:
        """True when ``value`` is a batch of audio buffer refs — a list/tuple
        of refs or an already-materialized ``AudioBufferArrayValue``.
        """
        return isinstance(value, (list, tuple, AudioBufferArrayValue))

    def _is_fragmented_stream(self, value: Any) -> bool:
        """True when ``value`` is a fragmented ``StreamChunkIterator`` — one
        logical audio buffer array delivered in pieces.
        """
        return isinstance(value, StreamChunkIterator) and value.is_fragmented

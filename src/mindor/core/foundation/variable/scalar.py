from typing import TypeVar, Union, Literal, Optional, Callable, Dict, List, Any
from collections.abc import AsyncIterator
from ..streaming.iterators import StreamIterator, StreamChunkIterator
from .time import parse_time
from .size import parse_size
from .decimal import parse_decimal
from .color import parse_color
from .box import parse_box

ScalarT = TypeVar("ScalarT")

ScalarCasterKey = Literal[ "time", "size", "decimal", "color", "box" ]
ScalarCaster = Union[Callable[[Any], ScalarT], ScalarCasterKey]

_SCALAR_PARSERS: Dict[str, Callable[[Any], Any]] = {
    "time":    parse_time,
    "size":    parse_size,
    "decimal": parse_decimal,
    "color":   parse_color,
    "box":     parse_box,
}

class ScalarValueRenderer:
    async def render(
        self,
        value: Any,
        caster: ScalarCaster,
        default: Optional[ScalarT] = None,
    ) -> Optional[Union[ScalarT, List[Optional[ScalarT]], AsyncIterator[Optional[ScalarT]]]]:
        if isinstance(value, (StreamIterator, AsyncIterator)):
            async def _iterate():
                async for chunk in value:
                    yield await self._render_element(chunk, caster, default)

            # Preserve StreamChunkIterator type for downstream isinstance checks.
            if isinstance(value, StreamChunkIterator):
                return StreamChunkIterator(_iterate(), is_fragmented=value.is_fragmented)

            return _iterate()

        if isinstance(value, (list, tuple)):
            return [ await self._render_element(item, caster, default) for item in value ]

        return await self._render_element(value, caster, default)

    async def _render_element(
        self,
        value: Any,
        caster: ScalarCaster,
        default: Optional[ScalarT] = None,
    ) -> Optional[ScalarT]:
        if value is not None:
            return _SCALAR_PARSERS[caster](value) if isinstance(caster, str) else caster(value)

        return default

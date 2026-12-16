from __future__ import annotations

from typing import Dict, Any
from mindor.core.component.base import ComponentService
from mindor.core.foundation.variable.text import TextArrayValue
from mindor.core.utils.html import strip_html
from mindor.core.utils.markdown import strip_markdown
from mindor.dsl.schema.action import (
    TextProcessorActionConfig,
    TextProcessorStripFormat,
    TextProcessorTruncateMode,
)
from ..base import TextProcessorDriver, TextProcessorDriverType, register_text_processor_driver
from ..base import ComponentActionContext
from .common import TextProcessorAction
import re, unicodedata

_REGEX_FLAG_MAP = { "i": re.IGNORECASE, "s": re.DOTALL, "m": re.MULTILINE }

_WHITESPACE_RUN = re.compile(r"[ \t\r\f\v]+")
_BLANK_LINE_RUN = re.compile(r"\n[ \t]*\n(?:[ \t]*\n)+")
_HORIZONTAL_WS_RUN = re.compile(r"[ \t]+")
_NEWLINE_RUN = re.compile(r"\n{3,}")

class NativeTextProcessorAction(TextProcessorAction):
    async def _strip(self, text: str, params: Dict[str, Any]) -> str:
        def _strip() -> str:
            if params["format"] == TextProcessorStripFormat.HTML:
                result = strip_html(text, keep_links=params["keep_links"])
            elif params["format"] == TextProcessorStripFormat.MARKDOWN:
                result = strip_markdown(text, keep_links=params["keep_links"])
            else:
                result = text

            if params["collapse_whitespace"]:
                result = _WHITESPACE_RUN.sub(" ", result)
                result = _BLANK_LINE_RUN.sub("\n\n", result)
                result = "\n".join(line.strip() for line in result.split("\n"))
                result = result.strip()

            return result

        return await self._run_in_executor(_strip)

    async def _normalize(self, text: str, params: Dict[str, Any]) -> str:
        def _normalize() -> str:
            result = text

            if params["unicode_form"] is not None:
                result = unicodedata.normalize(params["unicode_form"].value, result)

            if params["collapse_whitespace"]:
                result = _HORIZONTAL_WS_RUN.sub(" ", result)

            if params["collapse_newlines"]:
                result = _NEWLINE_RUN.sub("\n\n", result)

            if params["strip"]:
                result = result.strip()

            return result

        return await self._run_in_executor(_normalize)

    async def _truncate(self, text: str, params: Dict[str, Any]) -> str:
        def _truncate() -> str:
            max_length = params["max_length"]

            if len(text) <= max_length:
                return text

            if max_length == 0:
                return ""

            marker = params["suffix"] or ""

            if len(marker) >= max_length:
                return marker[:max_length]

            keep_length = max_length - len(marker)

            if params["mode"] == TextProcessorTruncateMode.HEAD:
                return text[:keep_length] + marker

            if params["mode"] == TextProcessorTruncateMode.TAIL:
                return marker + text[-keep_length:]

            # middle: split kept length between head and tail, inserting the marker at the seam.
            head_length = keep_length // 2
            tail_length = keep_length - head_length

            return text[:head_length] + marker + text[-tail_length:]

        return await self._run_in_executor(_truncate)

    async def _replace(self, text: str, params: Dict[str, Any]) -> str:
        def _replace() -> str:
            flag_bits = 0

            for ch in params["flags"]:
                if ch not in _REGEX_FLAG_MAP:
                    raise ValueError(f"Unsupported regex flag: {ch!r} (expected any of 'i', 's', 'm').")

                flag_bits |= _REGEX_FLAG_MAP[ch]

            try:
                return re.sub(
                    params["pattern"],
                    params["replacement"],
                    text,
                    count=params["count"],
                    flags=flag_bits
                )
            except re.error as e:
                raise ValueError(f"Invalid regex pattern {params['pattern']!r}: {e}")

        return await self._run_in_executor(_replace)

    async def _concat(self, texts: TextArrayValue, params: Dict[str, Any]) -> str:
        parts = []

        async for text in texts:
            if text is not None:
                parts.append(text)

        return params["separator"].join(parts)

@register_text_processor_driver(TextProcessorDriverType.NATIVE)
class NativeTextProcessorDriver(TextProcessorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: TextProcessorActionConfig, context: ComponentActionContext) -> Any:
        return await NativeTextProcessorAction(
            self.owner,
            action
        ).run(context)

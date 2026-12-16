from __future__ import annotations

from typing import Optional, Union, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import (
    TextProcessorActionConfig,
    TextProcessorActionMethod,
    TextProcessorStripFormat,
    TextProcessorUnicodeForm,
    TextProcessorTruncateMode,
)
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.variable.text import TextArrayValue
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.logger import logging
from ..base import ComponentActionContext
from ....action.base import ComponentAction
import asyncio

class TextProcessorAction(ComponentAction):
    config: TextProcessorActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        text       = await self._prepare_input(self.config.method, context)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(self.config.method, context)

        is_single_input  = not isinstance(text, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(text, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_texts in BatchSourceIterator(text, batch_size=batch_size or 1):
                    batch_results = await self._process_batch(self.config.method, batch_texts, params)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(text, StreamChunkIterator) and text.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results = []
            async for batch_texts in BatchSourceIterator(text, batch_size=batch_size or 1):
                batch_results = await self._process_batch(self.config.method, batch_texts, params)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _prepare_input(self, method: TextProcessorActionMethod, context: ComponentActionContext) -> Any:
        if method == TextProcessorActionMethod.CONCAT:
            return await context.render_text_array(self.config.text, single_as_array=True)

        return await context.render_text(self.config.text)

    async def _resolve_params(self, method: TextProcessorActionMethod, context: ComponentActionContext) -> Dict[str, Any]:
        if method == TextProcessorActionMethod.STRIP:
            format              = await context.render_variable(self.config.format)
            keep_links          = await context.render_scalar(self.config.keep_links, bool, False)
            collapse_whitespace = await context.render_scalar(self.config.collapse_whitespace, bool, True)

            try:
                format = TextProcessorStripFormat(format) if format is not None else TextProcessorStripFormat.HTML
            except ValueError:
                raise ValueError(f"Invalid strip format: {format}")

            return {
                "format":              format,
                "keep_links":          keep_links,
                "collapse_whitespace": collapse_whitespace,
            }

        if method == TextProcessorActionMethod.NORMALIZE:
            unicode_form        = await context.render_variable(self.config.unicode_form)
            collapse_whitespace = await context.render_scalar(self.config.collapse_whitespace, bool, True)
            collapse_newlines   = await context.render_scalar(self.config.collapse_newlines, bool, True)
            strip               = await context.render_scalar(self.config.strip, bool, True)

            if unicode_form is not None:
                try:
                    unicode_form = TextProcessorUnicodeForm(unicode_form)
                except ValueError:
                    raise ValueError(f"Invalid unicode normalization form: {unicode_form}")

            return {
                "unicode_form":        unicode_form,
                "collapse_whitespace": collapse_whitespace,
                "collapse_newlines":   collapse_newlines,
                "strip":               strip,
            }

        if method == TextProcessorActionMethod.TRUNCATE:
            max_length = await context.render_scalar(self.config.max_length, int)
            mode       = await context.render_variable(self.config.mode)
            suffix     = await context.render_variable(self.config.suffix)

            if max_length is None or max_length < 0:
                raise ValueError(f"'max_length' must be a non-negative integer, got {max_length!r}")

            try:
                mode = TextProcessorTruncateMode(mode) if mode is not None else TextProcessorTruncateMode.TAIL
            except ValueError:
                raise ValueError(f"Invalid truncate mode: {mode}")

            return {
                "max_length": max_length,
                "mode":       mode,
                "suffix":     suffix,
            }

        if method == TextProcessorActionMethod.REPLACE:
            pattern     = await context.render_variable(self.config.pattern)
            replacement = await context.render_variable(self.config.replacement)
            flags       = await context.render_variable(self.config.flags)
            count       = await context.render_scalar(self.config.count, int, 0)

            if not pattern:
                raise ValueError("'pattern' is required for replace")

            return {
                "pattern":     pattern,
                "replacement": replacement if replacement is not None else "",
                "flags":       flags if flags is not None else "",
                "count":       count,
            }

        if method == TextProcessorActionMethod.CONCAT:
            separator = await context.render_variable(self.config.separator)

            return {
                "separator": separator if separator is not None else "",
            }

        raise ValueError(f"Unsupported text processor action method: {method}")

    async def _process_batch(
        self,
        method: TextProcessorActionMethod,
        texts: Union[List[Optional[str]], List[Optional[TextArrayValue]]],
        params: Dict[str, Any],
    ) -> List[Optional[str]]:
        async def _process(text: Optional[Union[str, TextArrayValue]]) -> Optional[str]:
            if text is None:
                logging.debug("Text processor (%s) skipped because no text was provided.", method)
                return None

            return await self._process(method, text, params)

        return await asyncio.gather(*[ _process(text) for text in texts ])

    async def _process(
        self,
        method: TextProcessorActionMethod,
        text: Union[str, TextArrayValue],
        params: Dict[str, Any],
    ) -> str:
        if method == TextProcessorActionMethod.STRIP:
            return await self._strip(text, params)

        if method == TextProcessorActionMethod.NORMALIZE:
            return await self._normalize(text, params)

        if method == TextProcessorActionMethod.TRUNCATE:
            return await self._truncate(text, params)

        if method == TextProcessorActionMethod.REPLACE:
            return await self._replace(text, params)

        if method == TextProcessorActionMethod.CONCAT:
            return await self._concat(text, params)

        raise ValueError(f"Unsupported text processor action method: {method}")

    @abstractmethod
    async def _strip(self, text: str, params: Dict[str, Any]) -> str:
        pass

    @abstractmethod
    async def _normalize(self, text: str, params: Dict[str, Any]) -> str:
        pass

    @abstractmethod
    async def _truncate(self, text: str, params: Dict[str, Any]) -> str:
        pass

    @abstractmethod
    async def _replace(self, text: str, params: Dict[str, Any]) -> str:
        pass

    @abstractmethod
    async def _concat(self, texts: TextArrayValue, params: Dict[str, Any]) -> str:
        pass

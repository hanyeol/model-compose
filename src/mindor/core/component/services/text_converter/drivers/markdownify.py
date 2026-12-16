from __future__ import annotations

from typing import Optional, Union, Dict, List, Tuple, Any
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import (
    TextConverterActionConfig,
    MarkdownifyHeadingStyle,
    MarkdownifyNewlineStyle,
)
from ..base import TextConverterDriver, TextConverterDriverType, register_text_converter_driver
from ..base import ComponentActionContext
from .common import TextConverterAction

# markdownify's internal option values don't match its exported constant names
# or kebab-case DSL values, so map explicitly rather than inferring from enum.
_HEADING_STYLE_VALUES = {
    MarkdownifyHeadingStyle.ATX:        "atx",
    MarkdownifyHeadingStyle.ATX_CLOSED: "atx_closed",
    MarkdownifyHeadingStyle.SETEXT:     "underlined",
}

_NEWLINE_STYLE_VALUES = {
    MarkdownifyNewlineStyle.SPACES:    "spaces",
    MarkdownifyNewlineStyle.BACKSLASH: "backslash",
}

class MarkdownifyTextConverterAction(TextConverterAction):
    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        heading_style      = await context.render_variable(self.config.heading_style)
        bullets            = await context.render_variable(self.config.bullets)
        strong_em_symbol   = await context.render_variable(self.config.strong_em_symbol)
        newline_style      = await context.render_variable(self.config.newline_style)
        code_language      = await context.render_variable(self.config.code_language)
        autolinks          = await context.render_scalar(self.config.autolinks, bool, True)
        escape_asterisks   = await context.render_scalar(self.config.escape_asterisks, bool, True)
        escape_underscores = await context.render_scalar(self.config.escape_underscores, bool, True)
        strip_tags         = await context.render_variable(self.config.strip_tags)
        convert_tags       = await context.render_variable(self.config.convert_tags)

        try:
            heading_style = MarkdownifyHeadingStyle(heading_style) if heading_style is not None else MarkdownifyHeadingStyle.ATX
        except ValueError:
            raise ValueError(f"Invalid heading style: {heading_style}")

        try:
            newline_style = MarkdownifyNewlineStyle(newline_style) if newline_style is not None else MarkdownifyNewlineStyle.SPACES
        except ValueError:
            raise ValueError(f"Invalid newline style: {newline_style}")

        if strong_em_symbol not in ("*", "_"):
            raise ValueError(f"'strong_em_symbol' must be '*' or '_', got {strong_em_symbol!r}")

        return {
            "heading_style":      heading_style,
            "bullets":            bullets if bullets is not None else "*+-",
            "strong_em_symbol":   strong_em_symbol,
            "newline_style":      newline_style,
            "code_language":      code_language if code_language is not None else "",
            "autolinks":          autolinks,
            "escape_asterisks":   escape_asterisks,
            "escape_underscores": escape_underscores,
            "strip_tags":         strip_tags,
            "convert_tags":       convert_tags,
        }

    async def _convert(self, text: str, params: Dict[str, Any]) -> str:
        def _convert() -> str:
            # Lazy import so model-compose stays usable without markdownify installed
            # when no text-converter(markdownify) component is active.
            from markdownify import markdownify

            return markdownify(
                text,
                heading_style=_HEADING_STYLE_VALUES[params["heading_style"]],
                bullets=params["bullets"],
                strong_em_symbol=params["strong_em_symbol"],
                newline_style=_NEWLINE_STYLE_VALUES[params["newline_style"]],
                code_language=params["code_language"],
                autolinks=params["autolinks"],
                escape_asterisks=params["escape_asterisks"],
                escape_underscores=params["escape_underscores"],
                strip=params["strip_tags"],
                convert=params["convert_tags"],
            )

        return await self._run_in_executor(_convert)

@register_text_converter_driver(TextConverterDriverType.MARKDOWNIFY)
class MarkdownifyTextConverterDriver(TextConverterDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "markdownify" ]

    async def _run(self, action: TextConverterActionConfig, context: ComponentActionContext) -> Any:
        return await MarkdownifyTextConverterAction(
            self.owner,
            action
        ).run(context)

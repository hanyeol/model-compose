from typing import Union, Literal, Optional, List
from enum import Enum
from pydantic import Field
from .common import CommonTextConverterActionConfig

class MarkdownifyHeadingStyle(str, Enum):
    ATX        = "atx"
    ATX_CLOSED = "atx-closed"
    SETEXT     = "setext"

class MarkdownifyNewlineStyle(str, Enum):
    SPACES    = "spaces"
    BACKSLASH = "backslash"

class MarkdownifyTextConverterActionConfig(CommonTextConverterActionConfig):
    heading_style: Union[MarkdownifyHeadingStyle, str] = Field(default=MarkdownifyHeadingStyle.ATX, description="Markdown heading style.")
    bullets: str = Field(default="*+-", description="Bullet characters cycled through for nested list levels.")
    strong_em_symbol: Union[Literal["*", "_"], str] = Field(default="*", description="Symbol used to emit bold/italic emphasis.")
    newline_style: Union[MarkdownifyNewlineStyle, str] = Field(default=MarkdownifyNewlineStyle.SPACES, description="How soft line breaks (`<br>`) are rendered.")
    code_language: str = Field(default="", description="Default language hint applied to fenced code blocks when the HTML does not specify one.")
    autolinks: Union[bool, str] = Field(default=True, description="Render anchor tags whose text matches their href as `<url>` autolinks.")
    escape_asterisks: Union[bool, str] = Field(default=True, description="Escape literal `*` characters in the output.")
    escape_underscores: Union[bool, str] = Field(default=True, description="Escape literal `_` characters in the output.")
    strip_tags: Optional[List[str]] = Field(default=None, description="HTML tags whose content is stripped. Mutually exclusive with `convert_tags`.")
    convert_tags: Optional[List[str]] = Field(default=None, description="HTML tags that are converted; all others are stripped. Mutually exclusive with `strip_tags`.")

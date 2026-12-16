from __future__ import annotations

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from enum import Enum
from pydantic import BaseModel, Field
from ...common import CommonActionConfig

class TextProcessorActionMethod(str, Enum):
    STRIP     = "strip"
    NORMALIZE = "normalize"
    TRUNCATE  = "truncate"
    REPLACE   = "replace"
    CONCAT    = "concat"

class TextProcessorStripFormat(str, Enum):
    HTML     = "html"
    MARKDOWN = "markdown"
    PLAIN    = "plain"

class TextProcessorUnicodeForm(str, Enum):
    NFC  = "NFC"
    NFD  = "NFD"
    NFKC = "NFKC"
    NFKD = "NFKD"

class TextProcessorTruncateMode(str, Enum):
    HEAD   = "head"
    TAIL   = "tail"
    MIDDLE = "middle"

class CommonTextProcessorActionConfig(CommonActionConfig):
    method: TextProcessorActionMethod = Field(..., description="Text processing operation this action performs.")
    text: Union[str, List[str]] = Field(..., description="Input text or list of texts to process.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of input texts processed per batch.")

class TextProcessorStripActionConfig(CommonTextProcessorActionConfig):
    method: Literal[TextProcessorActionMethod.STRIP]
    format: Union[TextProcessorStripFormat, str] = Field(default=TextProcessorStripFormat.HTML, description="Source format stripped from the text.")
    keep_links: Union[bool, str] = Field(default=False, description="Preserve link URLs as plain text when stripping HTML/markdown.")
    collapse_whitespace: Union[bool, str] = Field(default=True, description="Collapse runs of whitespace into single spaces and trim surrounding blanks.")

class TextProcessorNormalizeActionConfig(CommonTextProcessorActionConfig):
    method: Literal[TextProcessorActionMethod.NORMALIZE]
    unicode_form: Optional[Union[TextProcessorUnicodeForm, str]] = Field(default=None, description="Unicode normalization form applied to the text.")
    collapse_whitespace: Union[bool, str] = Field(default=True, description="Collapse runs of horizontal whitespace into a single space.")
    collapse_newlines: Union[bool, str] = Field(default=True, description="Collapse runs of blank lines into a single blank line.")
    strip: Union[bool, str] = Field(default=True, description="Trim leading and trailing whitespace from the result.")

class TextProcessorTruncateActionConfig(CommonTextProcessorActionConfig):
    method: Literal[TextProcessorActionMethod.TRUNCATE]
    max_length: Union[int, str] = Field(..., description="Maximum output length in characters.")
    mode: Union[TextProcessorTruncateMode, str] = Field(default=TextProcessorTruncateMode.TAIL, description="Which portion to drop when the text exceeds the budget.")
    suffix: Optional[str] = Field(default=None, description="Marker inserted in place of the dropped portion when truncation occurs.")

class TextProcessorReplaceActionConfig(CommonTextProcessorActionConfig):
    method: Literal[TextProcessorActionMethod.REPLACE]
    pattern: str = Field(..., description="Regex pattern matched against the input text.")
    replacement: str = Field(default="", description="Substitution string; backreferences like '\\1' are supported.")
    flags: str = Field(default="", description="Regex flag characters combining 'i', 's', 'm'.")
    count: Union[int, str] = Field(default=0, description="Maximum number of substitutions; 0 means unlimited.")

class TextProcessorConcatActionConfig(CommonTextProcessorActionConfig):
    method: Literal[TextProcessorActionMethod.CONCAT]
    separator: str = Field(default="", description="String inserted between adjacent texts when joining.")

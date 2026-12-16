from __future__ import annotations

import re

_CODE_FENCE_PATTERN   = re.compile(r"```[\s\S]*?```")
_CODE_INLINE_PATTERN  = re.compile(r"`([^`\n]+)`")
_IMAGE_PATTERN        = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_LINK_PATTERN         = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_HEADING_PATTERN      = re.compile(r"^#{1,6}\s+", re.MULTILINE)
_BOLD_STAR_PATTERN    = re.compile(r"\*\*([^*]+)\*\*")
_BOLD_UNDER_PATTERN   = re.compile(r"__([^_]+)__")
_ITALIC_STAR_PATTERN  = re.compile(r"(?<![*\w])\*([^*\n]+?)\*(?!\*)")
_ITALIC_UNDER_PATTERN = re.compile(r"(?<![_\w])_([^_\n]+?)_(?!_)")
_BLOCKQUOTE_PATTERN   = re.compile(r"^>\s?", re.MULTILINE)
_HR_PATTERN           = re.compile(r"^[-*_]{3,}\s*$", re.MULTILINE)
_BULLET_PATTERN       = re.compile(r"^[ \t]*[-*+]\s+", re.MULTILINE)
_ORDERED_PATTERN      = re.compile(r"^[ \t]*\d+\.\s+", re.MULTILINE)

def strip_markdown(text: str, keep_links: bool = False) -> str:
    """Strip markdown syntax, returning the surrounding plain text. Fenced code
    blocks are dropped entirely; inline code, emphasis, headings, lists, and
    quotes are flattened to their text content. With ``keep_links=True``, each
    link's URL is appended in parentheses after the link text."""
    # Strip fenced blocks first so their contents don't get re-parsed as markdown.
    text = _CODE_FENCE_PATTERN.sub("", text)
    text = _CODE_INLINE_PATTERN.sub(r"\1", text)

    # Images before links — image syntax is a superset of link syntax.
    text = _IMAGE_PATTERN.sub(r"\1", text)

    if keep_links:
        text = _LINK_PATTERN.sub(r"\1 (\2)", text)
    else:
        text = _LINK_PATTERN.sub(r"\1", text)

    text = _HEADING_PATTERN.sub("", text)
    text = _BOLD_STAR_PATTERN.sub(r"\1", text)
    text = _BOLD_UNDER_PATTERN.sub(r"\1", text)
    text = _ITALIC_STAR_PATTERN.sub(r"\1", text)
    text = _ITALIC_UNDER_PATTERN.sub(r"\1", text)
    text = _BLOCKQUOTE_PATTERN.sub("", text)
    text = _HR_PATTERN.sub("", text)
    text = _BULLET_PATTERN.sub("", text)
    text = _ORDERED_PATTERN.sub("", text)

    return text

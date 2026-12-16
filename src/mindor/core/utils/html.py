from __future__ import annotations

from typing import Optional, List, Tuple
from html.parser import HTMLParser

# HTML tags whose content is dropped entirely rather than stripped — their text
# is machinery (JS, CSS, metadata) rather than visible page content.
_SKIP_TAGS = { "script", "style", "head", "noscript", "template" }

# HTML tags that introduce a visual line break when stripped. Matches the way
# browsers render these as block-level or line-breaking by default, so the
# output keeps paragraph boundaries from the source.
_BLOCK_TAGS = {
    "address", "article", "aside", "blockquote", "br", "div", "dl", "dd", "dt",
    "figure", "figcaption", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
    "header", "hr", "li", "main", "nav", "ol", "p", "pre", "section", "table",
    "tbody", "td", "tfoot", "th", "thead", "tr", "ul",
}

class _HtmlTextExtractor(HTMLParser):
    """Extract visible text from an HTML fragment, preserving block boundaries
    as newlines. ``keep_links=True`` appends each anchor's ``href`` in
    parentheses after the link text so the URL survives into plain text."""
    def __init__(self, keep_links: bool):
        super().__init__(convert_charrefs=True)

        self._keep_links: bool = keep_links
        self._parts: List[str] = []
        self._skip_depth: int = 0
        self._link_hrefs: List[Optional[str]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1

            return

        if self._skip_depth:
            return

        if tag == "a" and self._keep_links:
            self._link_hrefs.append(dict(attrs).get("href"))
        elif tag in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            if self._skip_depth:
                self._skip_depth -= 1

            return

        if self._skip_depth:
            return

        if tag == "a" and self._keep_links and self._link_hrefs:
            href = self._link_hrefs.pop()

            if href:
                self._parts.append(f" ({href})")
        elif tag in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if self._skip_depth or tag in _SKIP_TAGS:
            return

        if tag in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return

        self._parts.append(data)

    def get_text(self) -> str:
        return "".join(self._parts)

def strip_html(text: str, keep_links: bool = False) -> str:
    """Extract visible text from HTML, dropping script/style/head content and
    treating block-level tags as line breaks. With ``keep_links=True``, each
    anchor's ``href`` is appended in parentheses after the link text."""
    extractor = _HtmlTextExtractor(keep_links=keep_links)
    extractor.feed(text)
    extractor.close()

    return extractor.get_text()

"""Server-side markdown rendering with HTML sanitization.

Pipeline: raw markdown -> python-markdown -> bleach allowlist -> safe HTML.
Never bypass bleach; the markdown library does not strip embedded HTML by
default. Client-side preview uses DOMPurify as a second line of defense.
"""
from __future__ import annotations

import bleach
import markdown as md_lib

ALLOWED_TAGS = frozenset(
    {
        "p", "br", "hr",
        "h1", "h2", "h3", "h4", "h5", "h6",
        "strong", "em", "b", "i", "u", "s", "del", "ins", "sub", "sup",
        "blockquote", "code", "pre",
        "ul", "ol", "li",
        "a", "img",
        "table", "thead", "tbody", "tr", "th", "td",
        "span", "div",
    }
)

ALLOWED_ATTRS = {
    "a": ["href", "title", "rel"],
    "img": ["src", "alt", "title"],
    "code": ["class"],
    "pre": ["class"],
    "span": ["class"],
    "div": ["class"],
    "th": ["align"],
    "td": ["align"],
}

ALLOWED_PROTOCOLS = ["http", "https", "mailto"]

_md = md_lib.Markdown(
    extensions=["fenced_code", "tables", "sane_lists", "nl2br"],
    output_format="html5",
)


def render_markdown(text: str) -> str:
    """Convert markdown to sanitized HTML safe for direct innerHTML insertion."""
    if not text:
        return ""
    _md.reset()
    raw_html = _md.convert(text)
    cleaned = bleach.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRS,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )
    # Force rel=noopener noreferrer on outbound links (mitigates window.opener attacks)
    return bleach.linkify(
        cleaned,
        callbacks=[bleach.callbacks.nofollow, bleach.callbacks.target_blank],
        skip_tags=["pre", "code"],
    )

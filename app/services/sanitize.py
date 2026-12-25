"""HTML sanitization using a strict tag allowlist and no attributes."""

import nh3

ALLOWED_TAGS = {
    "p",
    "br",
    "strong",
    "em",
    "u",
    "h1",
    "h2",
    "h3",
    "ul",
    "ol",
    "li",
}


def sanitize_html(html: str) -> str:
    """Strip disallowed tags (including scripts) and all HTML attributes."""
    return nh3.clean(html, tags=ALLOWED_TAGS, attributes={})

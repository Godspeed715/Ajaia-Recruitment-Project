"""Convert sanitized document HTML to downloadable Markdown."""

from html.parser import HTMLParser
import re


class _HtmlToMarkdownParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._list_stack: list[tuple[str, int]] = []

    def _ensure_blank_line(self) -> None:
        text = "".join(self._parts)
        if not text:
            return
        if text.endswith("\n\n"):
            return
        if text.endswith("\n"):
            self._parts.append("\n")
        else:
            self._parts.append("\n\n")

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in ("h1", "h2", "h3"):
            self._ensure_blank_line()
            self._parts.append("#" * int(tag[1]) + " ")
        elif tag == "p":
            if not self._list_stack:
                self._ensure_blank_line()
        elif tag == "br":
            self._parts.append("  \n")
        elif tag == "strong":
            self._parts.append("**")
        elif tag == "em":
            self._parts.append("*")
        elif tag == "u":
            self._parts.append("<u>")
        elif tag == "ul":
            self._ensure_blank_line()
            self._list_stack.append(("ul", 0))
        elif tag == "ol":
            self._ensure_blank_line()
            self._list_stack.append(("ol", 0))
        elif tag == "li":
            if self._parts and not "".join(self._parts).endswith("\n"):
                self._parts.append("\n")
            if self._list_stack:
                kind, count = self._list_stack[-1]
                count += 1
                self._list_stack[-1] = (kind, count)
                prefix = "- " if kind == "ul" else f"{count}. "
            else:
                prefix = "- "
            self._parts.append(prefix)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in ("h1", "h2", "h3"):
            self._parts.append("\n\n")
        elif tag == "p":
            if not self._list_stack:
                self._parts.append("\n\n")
        elif tag == "strong":
            self._parts.append("**")
        elif tag == "em":
            self._parts.append("*")
        elif tag == "u":
            self._parts.append("</u>")
        elif tag in ("ul", "ol"):
            if self._list_stack:
                self._list_stack.pop()
            self._parts.append("\n")
        elif tag == "li":
            if not "".join(self._parts).endswith("\n"):
                self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def get_markdown(self) -> str:
        raw = "".join(self._parts)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip() + "\n" if raw.strip() else ""


def html_to_markdown(title: str, content_html: str) -> str:
    parser = _HtmlToMarkdownParser()
    parser.feed(content_html)
    parser.close()
    body = parser.get_markdown()
    if body:
        return f"# {title}\n\n{body}"
    return f"# {title}\n"


def safe_export_filename(title: str, extension: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("._-")
    if not cleaned:
        cleaned = "document"
    return f"{cleaned[:80]}.{extension}"

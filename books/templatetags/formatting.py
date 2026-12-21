"""Our own template filters. Load them with {% load formatting %}."""

import re

from django import template
from django.utils.safestring import mark_safe
from markdown_it import MarkdownIt

register = template.Library()

# html=False: any HTML in the text is escaped, so a description can never run
# a script on our page. breaks=True: a single new line stays a new line.
renderer = MarkdownIt("commonmark", {"html": False, "breaks": True}).disable(
    ["code", "image"]
)

HTML_TAGS = re.compile(r"</?(p|br|b|i|u|em|strong|div|span|ul|ol|li|h[1-6])\b[^<>]*>", re.IGNORECASE)


@register.filter
def markdown(text):
    """Turn **bold** and ### headings into real formatting."""
    text = HTML_TAGS.sub(lambda tag: "\n" if tag[1].lower() in ("p", "br", "div", "li") else "", text)
    text = re.sub(r"\[([^\[\]]+)\]\[\d*\]", r"\1", text)  # [words][1] -> words
    text = re.sub(r"^(#{1,6})(?=[^#\s])", r"\1 ", text, flags=re.MULTILINE)  # ###Plot -> ### Plot

    tokens = renderer.parse(text)
    for token in tokens:
        # The page already has an h1 and h2s, so every heading inside is an h3.
        if token.type in ("heading_open", "heading_close"):
            token.tag = "h3"
    html = renderer.renderer.render(tokens, renderer.options, {})
    # Stars that were never closed properly are still there. Drop them.
    return mark_safe(re.sub(r"\*{2,}", "", html))

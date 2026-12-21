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

# A closing quote, then dash, then a name: "Wonderful!" — A Reviewer
PRAISE = re.compile(r"[”\"]\s*[—–-]\s*[A-Z]")


def add_missing_breaks(text):
    """Many descriptions lost their paragraph breaks: "people.The author".

    Start a new paragraph where a sentence ends and the next begins with no
    space between them. "U.S.A." and "e.g." are left alone, because the letters
    before the full stop must be lowercase.
    """
    text = re.sub(r"(?<=\S)”(?=[“A-Z0-9])", "”\n\n", text)
    text = re.sub(r'(?<=[.!?])"(?=[A-Z“])', '"\n\n', text)
    text = re.sub(r"(?<=[a-z]{2}[.!?])(?=[A-Z][a-z])", "\n\n", text)
    text = re.sub(r"(?<=[a-z]):(?=[A-Z0-9])", ":\n\n", text)
    return text


def set_praise_apart(html):
    """Short paragraphs that quote someone become quotes, so they stand out."""
    def replace(match):
        inner = match.group(1)
        if len(inner) < 400 and PRAISE.search(inner):
            return f'<blockquote class="praise"><p>{inner}</p></blockquote>'
        return match.group(0)
    return re.sub(r"<p>(.*?)</p>", replace, html, flags=re.DOTALL)


HTML_TAGS = re.compile(r"</?(p|br|b|i|u|em|strong|div|span|ul|ol|li|h[1-6])\b[^<>]*>", re.IGNORECASE)


@register.filter
def markdown(text):
    """Turn **bold** and ### headings into real formatting."""
    text = HTML_TAGS.sub(lambda tag: "\n" if tag[1].lower() in ("p", "br", "div", "li") else "", text)
    text = add_missing_breaks(text)
    text = re.sub(r"\[([^\[\]]+)\]\[\d*\]", r"\1", text)  # [words][1] -> words
    text = re.sub(r"^(#{1,6})(?=[^#\s])", r"\1 ", text, flags=re.MULTILINE)  # ###Plot -> ### Plot

    tokens = renderer.parse(text)
    for token in tokens:
        # The page already has an h1 and h2s, so every heading inside is an h3.
        if token.type in ("heading_open", "heading_close"):
            token.tag = "h3"
    html = renderer.renderer.render(tokens, renderer.options, {})
    # Stars that were never closed properly are still there. Drop them.
    html = re.sub(r"\*{2,}", "", html)
    return mark_safe(set_praise_apart(html))

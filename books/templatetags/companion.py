"""Nori, the cat who lives in the library.

Use it in a template with:  {% load companion %} {% nori "home" %}
Add your own lines to the lists below. One is picked at random each time.
"""

import random

from django import template

register = template.Library()

LINES = {
    "home": [
        "Come in. It's quiet here, and there are books.",
        "I saved you the comfortable chair.",
    ],
    "start": [
        "One page is enough to begin.",
        "Pick any book. I'll keep you company.",
    ],
    "waiting": [
        "I kept your place warm.",
        "The night is still long enough for a page.",
        "Just a few lines, then we can both sleep.",
    ],
    "written": [
        "Today has a page in it now.",
        "You came back. I think the book noticed.",
        "Good. Now tell me what happens next.",
    ],
    "library": [
        "Every one of these was a whole evening once.",
        "I've napped on all of them. The thick ones are best.",
        "Funny how much fits on one shelf.",
    ],
    "empty": [
        "An empty shelf is just a shelf that's listening.",
        "There's room here for something you'll love.",
    ],
    "friends": [
        "Two lamps make a warmer room than one.",
        "Books are better with someone to disagree with.",
    ],
    "lost": [
        "I looked under the sofa too. Nothing.",
        "Hm. Not on any shelf I've slept on.",
    ],
}


@register.inclusion_tag("_nori.html")
def nori(mood):
    return {"line": random.choice(LINES[mood])}

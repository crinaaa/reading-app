"""Sorts books into five sections, from their Open Library subjects.

Open Library has no neat genre field, only free-text subjects such as
"Fiction, thrillers, suspense" or "Man-woman relationships, fiction". So each
section has a list of (pattern, points). Every subject adds its points to the
sections it matches, and the section with the most points wins.

A book with too few points, or no subjects at all, gets no section. It's still
under "All books" and in the search.
To move books around, change the points and run:  python manage.py sort_books
"""

import re

from django.db import models


class Section(models.TextChoices):
    THRILLER = "thriller", "Thriller"
    SCIFI = "sci-fi", "Sci-fi"
    ROMANCE = "romance", "Romance"
    HISTORICAL = "historical", "Historical"
    PSYCHOLOGY = "psychology", "Psychology"


ABOUT = {
    Section.THRILLER: "Crimes, secrets and doors better left closed.",
    Section.SCIFI: "Other worlds, and other versions of this one.",
    Section.ROMANCE: "Letters, longing and love stories.",
    Section.HISTORICAL: "Past centuries, real and imagined.",
    Section.PSYCHOLOGY: "How people think, feel and change.",
}

ENOUGH = 2  # points a book needs to get into a section

# On equal points, the section listed first wins.
RULES = {
    Section.SCIFI: [
        (r"science[- ]fiction|\bsci-?fi\b|dystopia|cyberpunk|space opera", 4),
        (r"time travel|extraterrestrial|\baliens?\b|robots?\b|space (ships?|flight|colon)"
         r"|interplanetary|life on other planets|artificial intelligence", 2),
    ],
    Section.THRILLER: [
        (r"thriller|suspense|detective|mystery|crime fiction|\bcrime\b|spy stories|noir\b", 4),
        (r"murder|serial kill|espionage|\bspies\b|kidnapp|criminals?|horror|assassin"
         r"|private investigat|police", 2),
    ],
    Section.ROMANCE: [
        (r"\bromance\b|love stor(y|ies)|romantic (fiction|comedy|suspense)", 4),
        (r"courtship|man-woman relationships|\blove\b|marriage|weddings?\b|dating", 2),
    ],
    Section.HISTORICAL: [
        (r"historical fiction|fiction, historical|historical novel", 5),
        (r"world war|civil war|middle ages|\b1[0-9]th century|ancient (rome|greece|egypt)"
         r"|holocaust|revolution, |regency", 2),
        (r"\bhistory\b|\bhistorical\b", 2),
    ],
    Section.PSYCHOLOGY: [
        (r"^psychology|\bpsychology\b|psychotherap|psychoanaly|self-help|cognitive"
         r"|mental health|neuroscience", 4),
        (r"psychological|emotions|personality|human behavior|self-actuali[sz]ation"
         r"|interpersonal relations|\bhappiness\b|mental illness|habit", 1),
    ],
}
RULES = {
    section: [(re.compile(pattern, re.I), points) for pattern, points in rules]
    for section, rules in RULES.items()
}

# "History and criticism" is about studying a book, not about the past.
IGNORED = re.compile(r"history and criticism|criticism and interpretation|study and teaching", re.I)


def section_for(subjects):
    """The section for a book's subjects (a comma-separated text), or "" if none fits."""
    totals = dict.fromkeys(RULES, 0)
    subjects = IGNORED.sub("", subjects or "")
    for section, rules in RULES.items():
        for pattern, points in rules:
            # Repeats add up, but only to three times, so one very repetitive
            # book isn't pulled away by a side theme.
            totals[section] += points * min(3, sum(1 for _ in pattern.finditer(subjects)))
    best = max(totals, key=totals.get)  # max keeps the first on a tie
    return best if totals[best] >= ENOUGH else ""


def menu(request):
    """Gives every page the list of sections, for the Books menu."""
    return {"book_sections": Section.choices}

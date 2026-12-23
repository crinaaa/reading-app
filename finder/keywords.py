"""The free way to find a book: match the reader's words against USI's own books.

No AI and no account needed. Used when there's no Gemini key.

1. Pick the useful words from the description: drop little words like "the"
   and "about", and turn plurals into singulars ("wizards" -> "wizard").
2. Ask the database for books whose title, subjects or description contain
   any of those words (one query, most popular first).
3. Score each of those books in Python:
   - a word in the title counts 3 times, in the subjects 2, in the description 1;
   - rare words count more than common ones (the idea behind "tf-idf"):
     "castle" says more than "story", because fewer books contain it.
   - a book matching more of the different words gets a bonus.
   The 20 best matches are then shown most popular first.
4. A word no book contains is probably a typo, so it's swapped for the closest
   word that does appear ("wizzard" -> "wizard"), and the page says so.
"""

import difflib
import math
import re
from functools import reduce
from operator import add, or_

from django.core.cache import cache
from django.db.models import Case, IntegerField, Q, Value, When

from books.models import Book

RESULTS = 20
MAX_WORDS = 12        # the most useful words we search for
CANDIDATES = 400      # books we score in Python, at most
VOCABULARY_BOOKS = 3000  # typos are checked against the words of this many books
VOCABULARY_SECONDS = 60 * 60

STOPWORDS = set("""
a about above after again against all almost also although always am among an and another any
anyone anything are around as at away back be became because become becomes been before being
below between both but by came can cannot could did do does doing done down during each else even
ever every few find finds first for found from get gets getting give go goes going gone got had
has have having he her here hers herself him himself his how however i if in into is it its itself
just know like lot made make makes many may me might more most much must my myself never new no
nor not nothing now of off often on once one only or other others our out over own part people
read remember same see she should so some someone something sometimes still such than that the
their them themselves then there these they thing things think this those though through thought
to together too took under until up upon us very was way we well were what when where which
while who whom whose why will with within without would year years yet you your book books novel
story stories about read reading remember think called named kind sort lots really maybe
""".split())

WORD = re.compile(r"[a-zà-ÿ]+")


def singular(word):
    """A rough singular, so "wizards" also finds "wizard"."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ses", "xes", "ches", "shes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def keywords(description):
    """The useful words in a description, longest first (they're usually rarer)."""
    words = []
    for word in WORD.findall(description.lower()):
        if len(word) >= 3 and word not in STOPWORDS:
            word = singular(word)
            if word not in words:
                words.append(word)
    return sorted(words, key=len, reverse=True)[:MAX_WORDS]


def vocabulary():
    """Every word in the most popular books' details, kept in memory for an hour."""
    def build():
        words = set()
        books = (Book.objects.order_by("-popularity", "id")
                 .values_list("title", "subjects", "description")[:VOCABULARY_BOOKS])
        for title, subjects, text in books:
            for word in WORD.findall(f"{title} {subjects} {text[:2000]}".lower()):
                if len(word) >= 3:
                    words.add(singular(word))
        return words

    return cache.get_or_set("finder-vocabulary", build, VOCABULARY_SECONDS)


def fix_typos(words):
    """Swap words no book uses for the closest word that is used.

    Returns (words, {typo: fix}). Only words starting with the same letter and of
    a similar length are compared, which keeps it quick.
    """
    known = vocabulary()
    fixed, changes = [], {}
    for word in words:
        if word not in known and len(word) >= 4:
            similar = [k for k in known if k[0] == word[0] and abs(len(k) - len(word)) <= 2]
            best = difflib.get_close_matches(word, similar, n=1, cutoff=0.8)
            if best and best[0] not in words:
                changes[word] = best[0]
                word = best[0]
        if word not in fixed:
            fixed.append(word)
    return fixed, changes


def contains(word):
    return Q(title__icontains=word) | Q(subjects__icontains=word) | Q(description__icontains=word)


def find_books(description):
    """Returns (up to 20 suggestions, typo fixes). Suggestions are shaped like the AI's:
    title, author, year, why, book_id."""
    words, changes = fix_typos(keywords(description))
    if not words:
        return [], changes

    # One query. The database counts how many of the words each book contains
    # (one CASE WHEN per word), and we keep the books with the most, so a less
    # popular book that matches everything isn't pushed out by popular ones.
    hits = reduce(add, (
        Case(When(contains(w), then=Value(1)), default=Value(0), output_field=IntegerField())
        for w in words
    ))
    books = list(
        Book.objects.filter(reduce(or_, (contains(w) for w in words)))
        .annotate(hits=hits).order_by("-hits", "-popularity", "id")
        .prefetch_related("authors")[:CANDIDATES]
    )
    if not books:
        return [], changes

    # Match at the start of a word: "wizard" finds "wizards", "cat" doesn't find "locate".
    patterns = {w: re.compile(rf"\b{re.escape(w)}") for w in words}

    def has(w, part):
        return bool(patterns[w].search(part))

    texts = {
        book.pk: (book.title.lower(), (book.subjects or "").lower(), (book.description or "").lower())
        for book in books
    }
    # How many of these books contain each word. Rarer words get a bigger weight.
    containing = {w: sum(1 for t in texts.values() if any(has(w, part) for part in t)) for w in words}
    weight = {w: math.log(1 + len(books) / n) for w, n in containing.items() if n}

    scored = []
    for book in books:
        title, subjects, text = texts[book.pk]
        found, score = [], 0.0
        for w in words:
            points = 3 * has(w, title) + 2 * has(w, subjects) + has(w, text)
            if points:
                found.append(w)
                score += points * weight[w]
        if found:
            # Matching more of the reader's words is a bonus, not everything:
            # "castle" in a title can beat three words buried in a description.
            score *= 0.5 + len(found) / len(words)
            scored.append((score, book.popularity, book, found))

    # Pick the 20 best matches, then show them most popular first.
    scored.sort(key=lambda row: (-row[0], -row[1], row[2].pk))
    best = sorted(scored[:RESULTS], key=lambda row: (-row[1], -row[0], row[2].pk))
    return [
        {
            "title": book.title,
            "author": book.author_names,
            "year": book.first_published,
            "why": "Matches: " + ", ".join(found[:6]),
            "book_id": book.pk,
        }
        for _, _, book, found in best
    ], changes

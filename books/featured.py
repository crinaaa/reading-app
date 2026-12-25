"""The books visitors see on the home page before they log in.

To change them, edit FEATURED and restart the app. Each line has the possible
beginnings of the title (some books have more than one name) and the author's
surname, so "Twilight" can't bring up a different book called Twilight.
"""

from functools import reduce
from operator import or_

from django.core.cache import cache
from django.db.models import Q

from .models import Book, BookSearch

FEATURED = [
    (["Atomic Habits"], "Clear"),
    (["Harry Potter and the Philosopher", "Harry Potter and the Sorcerer"], "Rowling"),
    (["A Man Called Ove", "En man som heter Ove"], "Backman"),
    (["Pet Sematary"], "King"),
    (["Where the Crawdads Sing"], "Owens"),
    (["Twilight"], "Meyer"),
    (["The Silent Patient"], "Michaelides"),
]
SECONDS = 60 * 60  # how long the ids are remembered


def find_ids(books=FEATURED):
    """Ids of the listed books that are in the database, in order. One query."""
    wanted = [([t.casefold() for t in titles], author.casefold()) for titles, author in books]
    rows = list(BookSearch.objects.filter(reduce(or_, (
        Q(text__startswith=title, text__contains=author)
        for titles, author in wanted for title in titles
    ))).order_by("-popularity", "book_id").values_list("book_id", "text"))

    ids = []
    for titles, author in wanted:
        matches = [
            (pk, text) for pk, text in rows
            if text.startswith(tuple(titles)) and author in text.partition(" | ")[2]
        ]
        # The exact title first ("Twilight" before "Twilight: the graphic
        # novel"), then the most popular. sort() keeps the rows' order on a tie.
        matches.sort(key=lambda row: row[1].partition(" | ")[0] not in titles)
        if matches:
            ids.append(matches[0][0])
    return ids


def featured_books():
    """The featured books. Any that are missing are made up for with popular ones."""
    ids = cache.get_or_set("featured-books", find_ids, SECONDS)
    books = Book.objects.prefetch_related("authors").defer("description", "subjects")
    found = books.in_bulk(ids)
    result = [found[pk] for pk in ids if pk in found]
    missing = len(FEATURED) - len(result)
    if missing:
        result += books.exclude(pk__in=ids).order_by("-popularity", "title", "id")[:missing]
    return result

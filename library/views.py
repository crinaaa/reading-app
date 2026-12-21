from datetime import date

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from books.models import UserBook

from . import layout

SORTS = {
    "added": "When I read them",
    "title": "Title",
    "author": "Author",
    "colour": "Colour",
}


def library_entries(user):
    """The books that belong in someone's library: read, or being read now."""
    return user.shelf.filter(status__in=[UserBook.Status.READ, UserBook.Status.READING])


def bookcases_for(user, sort="added", highlight=None):
    """The user's library arranged in bookcases.

    highlight is a set of book ids. If it has any, the other books are faded.
    """
    entries = list(
        library_entries(user)
        .select_related("book")
        .defer("book__description", "book__subjects")
        .prefetch_related("book__authors")
    )

    def is_reading(entry):
        return entry.status == UserBook.Status.READING

    if sort == "title":
        entries.sort(key=lambda entry: entry.book.title.casefold())
    elif sort == "author":
        # "Jane Austen" sorts under Austen.
        entries.sort(key=lambda entry: (
            (entry.book.author_names.split(",")[0].split() or [""])[-1].casefold(),
            entry.book.title.casefold(),
        ))
    else:
        # Oldest first, so each finished book goes to the end of the row.
        entries.sort(key=lambda entry: (
            is_reading(entry), entry.finished_on or entry.started_on or date.min, entry.pk
        ))

    spines = [
        layout.make_spine(
            entry.book_id, entry.book.title, entry.total_pages,
            (entry.percent or 0) if is_reading(entry) else None,
        )
        for entry in entries
    ]
    if sort == "colour":
        spines.sort(key=lambda spine: spine.colour)
    if highlight:
        for spine in spines:
            spine.faded = spine.book_id not in highlight
    return layout.arrange(spines)


@login_required
def library(request):
    sort = request.GET.get("sort")
    if sort not in SORTS:
        sort = "added"

    read = request.user.shelf.filter(status=UserBook.Status.READ)
    this_year = timezone.localdate().year
    return render(request, "library/library.html", {
        "cases": bookcases_for(request.user, sort),
        "layout": layout,
        "sorts": SORTS.items(),
        "sort": sort,
        "reading": request.user.shelf.filter(status=UserBook.Status.READING)
        .select_related("book"),
        "read_count": read.count(),
        "read_this_year": read.filter(finished_on__year=this_year).count(),
        "pages": request.user.diary.aggregate(total=Sum("pages_read"))["total"] or 0,
    })

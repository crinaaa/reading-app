"""Keeps the BookSearch table in step with the books, and searches it.

- After a book or an author is saved, or a book's authors change, the signals
  at the bottom update that book's row.
- The import command adds books in bulk, which skips signals, so it rebuilds
  the whole table at the end with rebuild().
"""

from django.db import transaction
from django.db.models.signals import m2m_changed, post_save
from django.dispatch import receiver

from .models import Author, Book, BookSearch
from .sections import section_for

BATCH = 1000  # SQL Server accepts at most 2,100 values in one query


def text_for(title, author_names):
    return f"{title} | {', '.join(author_names)}".casefold()[:600]


def rows_for(books):
    return [
        BookSearch(
            book_id=book.pk, popularity=book.popularity,
            text=text_for(book.title, [author.name for author in book.authors.all()]),
            section=section_for(book.subjects),
        )
        for book in books
    ]


def refresh(book_ids):
    """Rebuild the rows of some books."""
    book_ids = list(book_ids)
    for start in range(0, len(book_ids), BATCH):
        chunk = book_ids[start:start + BATCH]
        books = Book.objects.filter(pk__in=chunk).only("id", "title", "popularity", "subjects") \
            .prefetch_related("authors")
        with transaction.atomic():
            BookSearch.objects.filter(book_id__in=chunk).delete()
            BookSearch.objects.bulk_create(rows_for(books))


def rebuild(report=None):
    """Rebuild the whole table, a batch at a time (by id, so it never skips a book)."""
    BookSearch.objects.all().delete()
    last_id, done = 0, 0
    while True:
        books = list(
            Book.objects.filter(pk__gt=last_id).order_by("pk")
            .only("id", "title", "popularity", "subjects").prefetch_related("authors")[:BATCH]
        )
        if not books:
            return done
        BookSearch.objects.bulk_create(rows_for(books))
        last_id, done = books[-1].pk, done + len(books)
        if report and done % 10_000 == 0:
            report(f"  search table: {done:,} books")


def matching_ids(query="", section=""):
    """Ids of books in a section whose title or author contains query.

    Both are optional. The most popular books come first.
    """
    rows = BookSearch.objects.order_by("-popularity", "book_id")
    if section:
        rows = rows.filter(section=section)
    if query:
        rows = rows.filter(text__contains=query.casefold())
    return rows.values_list("book_id", flat=True)


# ---------------------------------------------------------------- signals

@receiver(post_save, sender=Book)
def book_saved(sender, instance, raw=False, **kwargs):
    if not raw:  # raw: loading a fixture; the rows are rebuilt afterwards
        refresh([instance.pk])


@receiver(post_save, sender=Author)
def author_saved(sender, instance, created, raw=False, **kwargs):
    if not created and not raw:  # a renamed author changes their books' rows
        refresh(instance.books.values_list("pk", flat=True))


@receiver(m2m_changed, sender=Book.authors.through)
def authors_changed(sender, instance, action, reverse, pk_set, **kwargs):
    if action not in ("post_add", "post_remove", "post_clear"):
        return
    if not reverse:  # book.authors.add(...): instance is the book
        refresh([instance.pk])
    elif pk_set:     # author.books.add(...): pk_set holds the books
        refresh(pk_set)

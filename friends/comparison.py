"""Compares two libraries. Only sets and arithmetic, no database."""

from dataclasses import dataclass


@dataclass
class Comparison:
    both: set
    only_mine: set
    only_theirs: set
    match: int              # percent
    rated_by_both: int
    average_gap: float      # in stars, or None if there is nothing to compare


def compare(mine, theirs):
    """Each argument is a dictionary: book id -> stars, or None without a rating.

    The match is the Jaccard index: books in both libraries, divided by books in
    either library. 100 means the same books, 0 means nothing in common.
    """
    my_books, their_books = set(mine), set(theirs)
    both = my_books & their_books
    either = my_books | their_books

    gaps = [
        abs(mine[book] - theirs[book])
        for book in both
        if mine[book] is not None and theirs[book] is not None
    ]
    return Comparison(
        both=both,
        only_mine=my_books - their_books,
        only_theirs=their_books - my_books,
        match=round(100 * len(both) / len(either)) if either else 0,
        rated_by_both=len(gaps),
        average_gap=sum(gaps) / len(gaps) if gaps else None,
    )

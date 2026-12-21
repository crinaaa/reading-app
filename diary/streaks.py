"""Streaks are worked out from diary dates each time, never stored.

A stored counter would go wrong as soon as an entry is deleted or someone
misses a day. These functions don't touch the database, so they're easy to test.
"""

from datetime import timedelta

ONE_DAY = timedelta(days=1)


def current_streak(dates, today):
    """Days in a row up to today.

    If there is no entry today yet, count from yesterday: the reader still has
    until midnight to keep the streak.
    """
    dates = set(dates)
    day = today if today in dates else today - ONE_DAY
    length = 0
    while day in dates:
        length += 1
        day -= ONE_DAY
    return length


def longest_streak(dates):
    """The best run ever.

    Only start counting on days that begin a run, meaning the day before has no
    entry. Each date is then visited at most twice, so this is O(n), no sorting.
    """
    dates = set(dates)
    best = 0
    for day in dates:
        if day - ONE_DAY in dates:
            continue
        length = 1
        while day + length * ONE_DAY in dates:
            length += 1
        best = max(best, length)
    return best

"""Creates and removes guests: temporary readers with a library already filled.

Every visitor gets their own guest, so nobody sees or spoils what somebody
else did. Guests have no password, so the only way in is the button.
"""

import secrets
from datetime import timedelta

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from books.featured import find_ids
from books.models import Book, Review, UserBook
from diary.models import DiaryEntry
from friends.models import Friendship
from quizzes.models import Question

from . import data

LIFETIME = timedelta(days=1)
MAX_GUESTS = 100     # at the same moment, so nobody can fill the database
DELETE_AT_ONCE = 10  # keeps the visitor who triggers the cleaning from waiting
FRIEND = "usi-the-bear"

Status = UserBook.Status


class DemoFull(Exception):
    """There are too many guests right now."""


def expired_guests():
    return User.objects.filter(is_demo=True, date_joined__lt=timezone.now() - LIFETIME).exclude(username=FRIEND)


def delete_expired(limit=None):
    """Their shelves, reviews, diary and quizzes go with them (on_delete=CASCADE).

    Questions don't, because they normally outlive their author.
    """
    ids = list(expired_guests().order_by("date_joined").values_list("pk", flat=True)[:limit])
    Question.objects.filter(author__in=ids).delete()
    User.objects.filter(pk__in=ids).delete()
    return len(ids)


def demo_book_ids():
    """The books from data.py that this catalogue has, or popular ones if it has few."""
    ids = list(dict.fromkeys(find_ids(data.BOOKS)))
    missing = len(data.BOOKS) - len(ids)
    if missing:
        popular = Book.objects.exclude(pk__in=ids).order_by("-popularity", "id")
        # At the front, so the book being read and the wish list stay the same.
        ids = [*popular.values_list("pk", flat=True)[:missing], *ids]
    return ids


def fill_shelves(user, read, reading=None, want=()):
    """Shelves and ratings. bulk_create saves many rows with one query."""
    today = timezone.localdate()
    pages = data.PAGES
    shelf = [
        UserBook(
            user=user, book_id=book, status=Status.READ,
            total_pages=pages[i % len(pages)], current_page=pages[i % len(pages)],
            finished_on=today - timedelta(days=11 * (len(read) - i)),
        )
        for i, book in enumerate(read)
    ]
    if reading:
        shelf.append(UserBook(
            user=user, book_id=reading, status=Status.READING, started_on=today - timedelta(days=8),
            total_pages=data.READING_PAGES, current_page=data.READING_NOW_AT,
        ))
    shelf += [UserBook(user=user, book_id=book, status=Status.WANT) for book in want]
    UserBook.objects.bulk_create(shelf)
    Review.objects.bulk_create([
        # user.pk makes the friend's ratings differ from the guest's.
        Review(user=user, book_id=book, rating=data.RATINGS[(i + user.pk) % len(data.RATINGS)])
        for i, book in enumerate(read)
    ])


def get_friend(read):
    """One shared friend for all guests, made the first time. Nobody can log in as it."""
    friend, created = User.objects.get_or_create(username=FRIEND, defaults={"is_demo": True})
    if created:
        friend.set_unusable_password()
        friend.save()
        # Two thirds of the guest's books and some of its own.
        own = Book.objects.exclude(pk__in=read).order_by("-popularity", "id").values_list("pk", flat=True)[:8]
        fill_shelves(friend, [*read[::3], *read[1::3], *own])
    return friend if friend.is_demo else None


@transaction.atomic
def create_guest():
    """A new guest with shelves, ratings, a diary and a friend."""
    delete_expired(DELETE_AT_ONCE)
    if User.objects.filter(is_demo=True).count() > MAX_GUESTS:
        raise DemoFull

    guest = User(username=f"guest-{secrets.token_hex(4)}", is_demo=True, daily_goal=15)
    guest.set_unusable_password()
    guest.save()

    # Finding 35 titles in the catalogue takes a moment, so remember the result.
    ids = cache.get_or_set("demo-books", demo_book_ids, 60 * 60)
    want = ids[-data.WANT:]
    rest = ids[:-data.WANT]
    if not rest:
        return guest  # an almost empty catalogue: the guest starts with empty shelves

    *read, reading = rest
    fill_shelves(guest, read, reading, want)
    today = timezone.localdate()
    DiaryEntry.objects.bulk_create([
        DiaryEntry(
            user=guest, date=today - timedelta(days=days), pages_read=pages, thoughts=thoughts,
            book_id=reading if days <= 8 or not read else read[-1],
        )
        for days, pages, thoughts in data.DIARY
    ])
    friend = get_friend(read)
    if friend:
        Friendship.objects.create(requester=friend, receiver=guest, accepted_at=timezone.now())
    return guest

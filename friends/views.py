from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from books.models import Book, Review
from library import layout
from library.views import bookcases_for, library_entries

from .comparison import compare
from .models import Friendship, friends_of

LIST_LENGTH = 30


@login_required
def friends(request):
    waiting = Friendship.objects.filter(accepted_at=None)
    return render(request, "friends/friends.html", {
        "friends": friends_of(request.user),
        "received": waiting.filter(receiver=request.user).select_related("requester"),
        "sent": waiting.filter(requester=request.user).select_related("receiver"),
    })


@login_required
@require_POST
def add_friend(request):
    if request.user.is_demo:
        messages.info(request, "Guests can't send friend requests. Create an account to add friends.")
        return redirect("friends")

    username = request.POST.get("username", "").strip()
    other = User.objects.filter(username__iexact=username, is_active=True, is_demo=False).first()

    if other is None:
        messages.error(request, f"There is no reader called “{username}”. Check the spelling.")
    elif other == request.user:
        messages.error(request, "That's you. Enter a friend's username.")
    else:
        friendship, created = Friendship.objects.get_or_create(
            pair=Friendship.pair_of(request.user, other),
            defaults={"requester": request.user, "receiver": other},
        )
        if created:
            messages.success(request, f"Request sent to {other.username}.")
        elif friendship.accepted_at:
            messages.info(request, f"You and {other.username} are already friends.")
        elif friendship.receiver_id == request.user.pk:
            # They had already asked us, so both sides want this.
            accept(friendship)
            messages.success(request, f"You and {other.username} are now friends.")
        else:
            messages.info(request, f"{other.username} hasn't answered your request yet.")
    return redirect("friends")


def accept(friendship):
    friendship.accepted_at = timezone.now()
    friendship.save()


@login_required
@require_POST
def accept_request(request, friendship_id):
    # Only the receiver can accept. The sender would get "not found".
    friendship = get_object_or_404(
        Friendship, pk=friendship_id, receiver=request.user, accepted_at=None
    )
    accept(friendship)
    messages.success(request, f"You and {friendship.requester.username} are now friends.")
    return redirect("friends")


@login_required
@require_POST
def remove_friendship(request, username):
    """Cancels a request, declines one, or ends a friendship."""
    other = get_object_or_404(User, username=username)
    friendship = get_object_or_404(Friendship, pair=Friendship.pair_of(request.user, other))
    if friendship.accepted_at:
        text = f"{other.username} is no longer your friend."
    elif friendship.requester_id == request.user.pk:
        text = "Request cancelled."
    else:
        text = "Request declined."
    friendship.delete()
    messages.success(request, text)
    return redirect("friends")


def ratings_for(user, book_ids):
    """Book id -> stars for every book in the library. None means not rated."""
    ratings = dict.fromkeys(book_ids)
    reviews = Review.objects.filter(user=user, rating__isnull=False)
    # Oldest first, so the newest rating of a book is the one that stays.
    for review in reviews.order_by("created_at", "id").only("book_id", "rating"):
        if review.book_id in ratings:
            ratings[review.book_id] = review.stars
    return ratings


@login_required
def compare_libraries(request, username):
    # Looking them up among our friends means strangers get "not found".
    friend = get_object_or_404(friends_of(request.user), username=username)
    if not friend.share_library:
        return render(request, "friends/hidden.html", {"friend": friend})

    mine = ratings_for(request.user, library_entries(request.user).values_list("book_id", flat=True))
    theirs = ratings_for(friend, library_entries(friend).values_list("book_id", flat=True))
    result = compare(mine, theirs)

    def rows(book_ids, sort_by):
        """Books with both ratings, best rated first."""
        best = sorted(book_ids, key=lambda book: (-(sort_by[book] or 0), book))[:LIST_LENGTH]
        books = Book.objects.defer("description", "subjects").in_bulk(best)
        return [
            {"book": books[book], "mine": mine.get(book), "theirs": theirs.get(book)}
            for book in best
        ]

    return render(request, "friends/compare.html", {
        "friend": friend,
        "result": result,
        "total": len(result.both | result.only_mine | result.only_theirs),
        "both": rows(result.both, theirs),
        "only_theirs": rows(result.only_theirs, theirs),
        "only_mine": rows(result.only_mine, mine),
        "layout": layout,
        "my_cases": bookcases_for(request.user, highlight=result.both),
        "their_cases": bookcases_for(friend, highlight=result.both),
    })


def waiting_requests(request):
    """Context processor: gives every page the number shown in the menu."""
    if not request.user.is_authenticated:
        return {}
    count = Friendship.objects.filter(receiver=request.user, accepted_at=None).count()
    return {"waiting_requests": count}

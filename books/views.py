"""A view receives a request and returns a page (or a redirect)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from diary.models import reading_stats

from . import search
from .forms import ProgressForm, ReviewForm
from .models import Book, Review, UserBook

BOOKS_PER_PAGE = 24
REVIEWS_SHOWN = 50


def home(request):
    if request.user.is_authenticated:
        return redirect("my_shelves")
    books = Book.objects.order_by("-popularity", "title", "id").prefetch_related("authors")[:6]
    return render(request, "books/home.html", {"books": books})


def book_list(request):
    query = request.GET.get("q", "").strip()
    if query:
        # Search the slim BookSearch table (see books/search.py), then load
        # only the 24 books on this page.
        page = Paginator(search.matching_ids(query), BOOKS_PER_PAGE).get_page(request.GET.get("page"))
        found = (
            Book.objects.prefetch_related("authors").defer("description", "subjects")
            .in_bulk(list(page.object_list))
        )
        page.object_list = [found[pk] for pk in page.object_list if pk in found]
    else:
        # prefetch_related loads all authors in one extra query, not one per book.
        # defer: descriptions are long, and this page doesn't show them.
        books = (
            Book.objects.order_by("-popularity", "title", "id")
            .prefetch_related("authors")
            .defer("description", "subjects")
        )
        page = Paginator(books, BOOKS_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "books/book_list.html", {"page": page, "query": query})


def show_book(request, book, progress_form=None, review_form=None):
    """Draw the book page. A view passes in a form only if it has errors to show."""
    context = {
        "book": book,
        "statuses": UserBook.Status.choices,
        "summary": book.rating_summary(),
        "reviews": book.reviews.select_related("user")[:REVIEWS_SHOWN],
        "quiz_count": book.questions.count(),
    }
    if request.user.is_authenticated:
        entry = UserBook.objects.filter(user=request.user, book=book).first()
        context["entry"] = entry
        if entry:
            context["progress_form"] = progress_form or ProgressForm(instance=entry)
            context["review_form"] = review_form or ReviewForm()
            context["has_reviewed"] = book.reviews.filter(user=request.user).exists()
    return render(request, "books/book_detail.html", context)


def book_detail(request, book_id):
    return show_book(request, get_object_or_404(Book, pk=book_id))


@login_required
def my_shelves(request):
    entries = request.user.shelf.select_related("book").prefetch_related("book__authors")
    # Group the rows by status in Python, so one query fills all four shelves.
    by_status = {status: [] for status in UserBook.Status.values}
    for entry in entries:
        by_status[entry.status].append(entry)
    shelves = [
        {"code": code, "label": label, "entries": by_status[code]}
        for code, label in UserBook.Status.choices
    ]
    return render(request, "books/my_shelves.html", {
        "shelves": shelves,
        "stats": reading_stats(request.user),
    })


# Views that change data accept only POST. Every one of them looks up the shelf
# row through request.user, so nobody can change another reader's shelves.


@login_required
@require_POST
def set_status(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    status = request.POST.get("status")
    if status not in UserBook.Status.values:
        return HttpResponseBadRequest("Unknown shelf.")

    entry = UserBook.objects.filter(user=request.user, book=book).first()
    if entry is None:
        entry = UserBook(user=request.user, book=book)
    entry.move_to(status)
    entry.save()
    messages.success(request, f"“{book.title}” is on your “{entry.get_status_display()}” shelf.")
    return redirect("book_detail", book_id=book.pk)


@login_required
@require_POST
def update_progress(request, book_id):
    entry = get_object_or_404(UserBook, user=request.user, book_id=book_id)
    form = ProgressForm(request.POST, instance=entry)
    if form.is_valid():
        form.save()
        messages.success(request, "Progress saved.")
        return redirect("book_detail", book_id=book_id)
    return show_book(request, entry.book, progress_form=form)


@login_required
@require_POST
def remove_book(request, book_id):
    entry = get_object_or_404(UserBook, user=request.user, book_id=book_id)
    entry.delete()
    messages.success(request, f"“{entry.book.title}” was removed from your shelves.")
    return redirect("my_shelves")


@login_required
@require_POST
def add_review(request, book_id):
    entry = get_object_or_404(UserBook, user=request.user, book_id=book_id)
    if not entry.can_review:
        raise Http404("Finish the book, or mark it as not finished, before reviewing it.")
    form = ReviewForm(request.POST, instance=Review(user=request.user, book=entry.book))
    if form.is_valid():
        form.save()
        messages.success(request, "Review saved.")
        return redirect("book_detail", book_id=book_id)
    return show_book(request, entry.book, review_form=form)


@login_required
def edit_review(request, review_id):
    # Looking it up through request.user means you can only edit your own.
    review = get_object_or_404(request.user.reviews.select_related("book"), pk=review_id)
    form = ReviewForm(request.POST or None, instance=review)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Review updated.")
        return redirect("book_detail", book_id=review.book_id)
    return render(request, "books/edit_review.html", {"form": form, "review": review})


@login_required
@require_POST
def delete_review(request, review_id):
    review = get_object_or_404(request.user.reviews, pk=review_id)
    review.delete()
    messages.success(request, "Review deleted.")
    return redirect("book_detail", book_id=review.book_id)

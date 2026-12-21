"""A view receives a request and returns a page (or a redirect)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ProgressForm
from .models import Book, UserBook

BOOKS_PER_PAGE = 24


def home(request):
    if request.user.is_authenticated:
        return redirect("my_shelves")
    books = Book.objects.order_by("-popularity", "title", "id").prefetch_related("authors")[:6]
    return render(request, "books/home.html", {"books": books})


def book_list(request):
    query = request.GET.get("q", "").strip()
    # prefetch_related loads all authors in one extra query, not one per book.
    # defer: descriptions are long, and this page doesn't show them.
    books = (
        Book.objects.order_by("-popularity", "title", "id")
        .prefetch_related("authors")
        .defer("description", "subjects")
    )
    if query:
        # A subquery (WHERE id IN ...) instead of a join, so a book with two
        # matching authors appears only once.
        by_author = Book.authors.through.objects.filter(author__name__icontains=query)
        books = books.filter(Q(title__icontains=query) | Q(pk__in=by_author.values("book_id")))
    page = Paginator(books, BOOKS_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "books/book_list.html", {"page": page, "query": query})


def show_book(request, book, form=None):
    """Draw the book page. Shared by the two views below."""
    entry = None
    if request.user.is_authenticated:
        entry = UserBook.objects.filter(user=request.user, book=book).first()
    if entry and form is None:
        form = ProgressForm(instance=entry)
    context = {"book": book, "entry": entry, "form": form, "statuses": UserBook.Status.choices}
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
    return render(request, "books/my_shelves.html", {"shelves": shelves})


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
    return show_book(request, entry.book, form)


@login_required
@require_POST
def remove_book(request, book_id):
    entry = get_object_or_404(UserBook, user=request.user, book_id=book_id)
    entry.delete()
    messages.success(request, f"“{entry.book.title}” was removed from your shelves.")
    return redirect("my_shelves")

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from books.models import UserBook

from .forms import DiaryForm
from .models import DiaryEntry, reading_stats

ENTRIES_PER_PAGE = 20


@login_required
def diary(request):
    started = request.user.shelf.exclude(status=UserBook.Status.WANT)

    if request.method == "POST":
        form = DiaryForm(request.POST, user=request.user, instance=DiaryEntry(user=request.user))
        if form.is_valid():
            save_entry(form)
            streak = reading_stats(request.user)["current"]
            messages.success(
                request, f"Entry saved. Your streak is {streak} day{'' if streak == 1 else 's'}."
            )
            return redirect("diary")
    else:
        # Pre-select the book from ?book=, or the one being read now.
        book_id = request.GET.get("book")
        if not book_id:
            reading = started.filter(status=UserBook.Status.READING).first()
            book_id = reading.book_id if reading else None
        form = DiaryForm(user=request.user, initial={"book": book_id})

    entries = request.user.diary.select_related("book").defer("book__description", "book__subjects")
    page = Paginator(entries, ENTRIES_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "diary/diary.html", {
        "form": form,
        "page": page,
        "stats": reading_stats(request.user),
        "can_write": started.exists(),
    })


# atomic: save the entry and move the bookmark together, or do neither.
@transaction.atomic
def save_entry(form):
    entry = form.save()
    if form.cleaned_data["move_bookmark"]:
        shelf_row = UserBook.objects.filter(
            user=entry.user, book=entry.book, status=UserBook.Status.READING
        ).first()
        if shelf_row:
            shelf_row.move_forward(entry.pages_read)
            shelf_row.save()


@login_required
def edit_entry(request, entry_id):
    # Looking it up through request.user keeps other people's diaries private.
    entry = get_object_or_404(request.user.diary, pk=entry_id)
    form = DiaryForm(request.POST or None, user=request.user, instance=entry)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Entry updated.")
        return redirect("diary")
    return render(request, "diary/edit_entry.html", {"form": form, "entry": entry})


@login_required
@require_POST
def delete_entry(request, entry_id):
    get_object_or_404(request.user.diary, pk=entry_id).delete()
    messages.success(request, "Entry deleted.")
    return redirect("diary")

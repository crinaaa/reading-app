from datetime import datetime, time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from books.models import Book

from . import agent, keywords
from .forms import FindForm
from .models import Search

RECENT = 8


def searches_left(user):
    """How many more searches this reader may run today."""
    today = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
    todays = Search.objects.filter(created_at__gte=today)
    if todays.count() >= settings.FINDER_PER_DAY:
        return 0  # the whole site's limit, to keep the cost safe
    return max(0, settings.FINDER_PER_USER_PER_DAY - todays.filter(user=user).count())


@login_required
def find(request):
    on = agent.available()
    left = searches_left(request.user) if on else 0
    form = FindForm(request.POST or None)

    if request.method == "POST" and not on and form.is_valid():
        # No AI key: the free search through USI's own books. No daily limit.
        description = form.cleaned_data["description"]
        suggestions, corrections = keywords.find_books(description)
        search = Search.objects.create(
            user=request.user, description=description, method=Search.Method.KEYWORDS,
            suggestions=suggestions, corrections=corrections,
        )
        return redirect("search_result", search_id=search.pk)

    if request.method == "POST" and on and form.is_valid():
        if left < 1:
            messages.error(request, "That's all the searches for today. Try again tomorrow.")
        else:
            description = form.cleaned_data["description"]
            try:
                suggestions, usage = agent.find_books(description)
            except agent.FinderError as error:
                messages.error(request, str(error))
            else:
                search = Search.objects.create(
                    user=request.user, description=description, suggestions=suggestions,
                    input_tokens=usage["input_tokens"], output_tokens=usage["output_tokens"],
                    catalogue_lookups=usage["lookups"],
                )
                return redirect("search_result", search_id=search.pk)

    return render(request, "finder/find.html", {
        "form": form,
        "on": on,
        "left": left,
        "recent": request.user.searches.all()[:RECENT],
    })


@login_required
def search_result(request, search_id):
    # Through request.user: your searches are private.
    search = get_object_or_404(request.user.searches, pk=search_id)
    ids = [s["book_id"] for s in search.suggestions if s.get("book_id")]
    books = Book.objects.prefetch_related("authors").defer("description", "subjects").in_bulk(ids)
    suggestions = [{**s, "book": books.get(s.get("book_id"))} for s in search.suggestions]
    return render(request, "finder/result.html", {
        "search": search,
        "suggestions": suggestions,
        "in_usi": sum(1 for s in suggestions if s["book"]),
    })

from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from books.models import Book

from .streaks import current_streak, longest_streak


class DiaryEntry(models.Model):
    """What someone read on one day, and what they thought. Private."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="diary"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="diary_entries")
    date = models.DateField()
    pages_read = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5000)]
    )
    thoughts = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name_plural = "diary entries"
        indexes = [models.Index(fields=["user", "date"], name="diary_user_date")]

    def __str__(self):
        return f"{self.user}, {self.date}: {self.book}"


def reading_stats(user):
    """Everything the streak box and its calendar show."""
    # localdate() uses the reader's own time zone (see accounts/middleware.py).
    today = timezone.localdate()
    # SELECT date, SUM(pages_read) ... GROUP BY date
    pages_by_date = dict(
        user.diary.order_by("date").values("date").annotate(pages=Sum("pages_read"))
        .values_list("date", "pages")
    )
    current = current_streak(pages_by_date, today)
    # The streak ends today, or yesterday if today has no entry yet.
    last = today if today in pages_by_date else today - timedelta(days=1)
    return {
        "current": current,
        "longest": longest_streak(pages_by_date),
        "pages_today": pages_by_date.get(today, 0),
        "wrote_today": today in pages_by_date,
        "goal": user.daily_goal,
        # For static/streak.js. "start" is the first day of the streak that's
        # still going, or None. Older days are in "written" but don't glow.
        "calendar": {
            "today": today.isoformat(),
            "start": (last - timedelta(days=current - 1)).isoformat() if current else None,
            "written": {day.isoformat(): pages for day, pages in pages_by_date.items()},
        },
    }

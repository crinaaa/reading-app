from django.conf import settings
from django.db import models


class Search(models.Model):
    """One "find a book" search: what the reader described, and what came back.

    Kept so readers can see their recent searches, and to count the daily limit.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="searches"
    )
    class Method(models.TextChoices):
        AI = "ai", "AI"
        KEYWORDS = "words", "Matching words"

    description = models.TextField()
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.AI)
    # A list of {"title", "author", "year", "why", "book_id"}, best match first.
    suggestions = models.JSONField(default=list)
    # Typos the free search fixed, like {"wizzard": "wizard"}.
    corrections = models.JSONField(default=dict, blank=True)
    # How much the AI was used, to keep an eye on the cost.
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    catalogue_lookups = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "searches"

    def __str__(self):
        return f"{self.user}: {self.description[:50]}"

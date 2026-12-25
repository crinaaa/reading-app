"""Check, fix or delete any question or flashcard at /admin/."""

from django.contrib import admin

from .models import Flashcard, Generated, Question


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["text", "book", "difficulty", "source", "has_spoilers", "author"]
    list_filter = ["source", "difficulty", "has_spoilers"]
    search_fields = ["text", "book__title"]
    autocomplete_fields = ["book", "author"]


@admin.register(Flashcard)
class FlashcardAdmin(admin.ModelAdmin):
    list_display = ["front", "book", "source", "has_spoilers", "author"]
    list_filter = ["source", "has_spoilers"]
    search_fields = ["front", "book__title"]
    autocomplete_fields = ["book", "author"]


@admin.register(Generated)
class GeneratedAdmin(admin.ModelAdmin):
    """Delete a row here to let a book be generated again."""
    list_display = ["book", "version", "questions_added", "cards_added", "created_at"]
    autocomplete_fields = ["book"]

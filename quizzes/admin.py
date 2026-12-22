"""Lets you check, fix or delete any reader's question at /admin/."""

from django.contrib import admin

from .models import Question


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["text", "book", "difficulty", "has_spoilers", "author"]
    list_filter = ["difficulty", "has_spoilers"]
    search_fields = ["text", "book__title"]
    autocomplete_fields = ["book", "author"]

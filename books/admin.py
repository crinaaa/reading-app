"""Makes our tables editable at /admin/."""

from django.contrib import admin

from .models import Author, Book, Review, UserBook


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ["title", "author_names", "first_published"]
    search_fields = ["title", "authors__name"]
    autocomplete_fields = ["authors"]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("authors")


@admin.register(UserBook)
class UserBookAdmin(admin.ModelAdmin):
    list_display = ["user", "book", "status", "updated_at"]
    list_filter = ["status"]
    autocomplete_fields = ["user", "book"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["user", "book", "stars", "has_spoilers", "updated_at"]
    autocomplete_fields = ["user", "book"]

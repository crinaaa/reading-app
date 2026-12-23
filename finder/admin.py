from django.contrib import admin

from .models import Search


@admin.register(Search)
class SearchAdmin(admin.ModelAdmin):
    """See what readers searched for, and how much each search used."""
    list_display = ["description", "user", "catalogue_lookups", "input_tokens",
                    "output_tokens", "created_at"]
    search_fields = ["description"]
    readonly_fields = ["created_at"]

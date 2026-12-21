from django.contrib import admin

from .models import Friendship


@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ["requester", "receiver", "accepted_at"]
    autocomplete_fields = ["requester", "receiver"]

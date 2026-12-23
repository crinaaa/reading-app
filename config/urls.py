"""The front door: decides which app handles each address."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("friends/", include("friends.urls")),
    path("library/", include("library.urls")),
    path("diary/", include("diary.urls")),
    path("find/", include("finder.urls")),
    path("", include("quizzes.urls")),
    path("", include("books.urls")),
]

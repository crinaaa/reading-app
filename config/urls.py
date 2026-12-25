"""The front door: decides which app handles each address."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("privacy/", TemplateView.as_view(template_name="privacy.html"), name="privacy"),
    path("accounts/", include("accounts.urls")),
    path("friends/", include("friends.urls")),
    path("library/", include("library.urls")),
    path("diary/", include("diary.urls")),
    path("demo/", include("demo.urls")),
    path("", include("quizzes.urls")),
    path("", include("books.urls")),
]

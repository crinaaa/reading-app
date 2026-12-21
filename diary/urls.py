from django.urls import path

from . import views

urlpatterns = [
    path("", views.diary, name="diary"),
    path("<int:entry_id>/edit/", views.edit_entry, name="edit_entry"),
    path("<int:entry_id>/delete/", views.delete_entry, name="delete_entry"),
]

from django.urls import path, re_path

from . import covers, views

urlpatterns = [
    path("", views.home, name="home"),
    path("books/", views.book_list, name="book_list"),
    path("books/<int:book_id>/", views.book_detail, name="book_detail"),
    path("books/<int:book_id>/status/", views.set_status, name="set_status"),
    path("books/<int:book_id>/progress/", views.update_progress, name="update_progress"),
    path("books/<int:book_id>/remove/", views.remove_book, name="remove_book"),
    path("books/<int:book_id>/review/", views.add_review, name="add_review"),
    path("reviews/<int:review_id>/edit/", views.edit_review, name="edit_review"),
    path("reviews/<int:review_id>/delete/", views.delete_review, name="delete_review"),
    re_path(r"^covers/(?P<cover_id>[0-9]+)-(?P<size>[ML])\.jpg$", covers.cover, name="cover"),
    path("shelves/", views.my_shelves, name="my_shelves"),
]

from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("books/", views.book_list, name="book_list"),
    path("books/<int:book_id>/", views.book_detail, name="book_detail"),
    path("books/<int:book_id>/status/", views.set_status, name="set_status"),
    path("books/<int:book_id>/progress/", views.update_progress, name="update_progress"),
    path("books/<int:book_id>/remove/", views.remove_book, name="remove_book"),
    path("books/<int:book_id>/review/", views.save_review, name="save_review"),
    path("books/<int:book_id>/review/delete/", views.delete_review, name="delete_review"),
    path("shelves/", views.my_shelves, name="my_shelves"),
]

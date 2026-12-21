from django.urls import path

from . import views

urlpatterns = [
    path("", views.friends, name="friends"),
    path("add/", views.add_friend, name="add_friend"),
    path("requests/<int:friendship_id>/accept/", views.accept_request, name="accept_request"),
    path("with/<str:username>/", views.compare_libraries, name="compare_libraries"),
    path("with/<str:username>/remove/", views.remove_friendship, name="remove_friendship"),
]

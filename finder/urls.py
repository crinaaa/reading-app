from django.urls import path

from . import views

urlpatterns = [
    path("", views.find, name="find"),
    path("<int:search_id>/", views.search_result, name="search_result"),
]

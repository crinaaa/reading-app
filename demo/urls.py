from django.urls import path

from . import views

urlpatterns = [
    path("", views.start_demo, name="start_demo"),
]

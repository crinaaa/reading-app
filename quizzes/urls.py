from django.urls import path

from . import views

urlpatterns = [
    path("books/<int:book_id>/quiz/", views.quiz_start, name="quiz_start"),
    path("books/<int:book_id>/flashcards/", views.flashcards, name="flashcards"),
    path("books/<int:book_id>/questions/", views.my_questions, name="my_questions"),
    path("quizzes/<int:attempt_id>/", views.take_quiz, name="take_quiz"),
    path("questions/<int:question_id>/edit/", views.edit_question, name="edit_question"),
    path("questions/<int:question_id>/delete/", views.delete_question, name="delete_question"),
]

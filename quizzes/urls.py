from django.urls import path

from . import views

urlpatterns = [
    path("books/<int:book_id>/quiz/", views.quiz_start, name="quiz_start"),
    path("books/<int:book_id>/flashcards/", views.flashcards, name="flashcards"),
    path("books/<int:book_id>/questions/", views.my_questions, name="my_questions"),
    path("books/<int:book_id>/my-cards/", views.my_cards, name="my_cards"),
    path("quizzes/<int:attempt_id>/", views.take_quiz, name="take_quiz"),
    path("quizzes/<int:attempt_id>/save/<int:number>/", views.save_answer_as_card,
         name="save_answer_as_card"),
    path("questions/<int:question_id>/edit/", views.edit_question, name="edit_question"),
    path("questions/<int:question_id>/delete/", views.delete_question, name="delete_question"),
    path("questions/<int:question_id>/to-card/", views.question_to_card, name="question_to_card"),
    path("cards/<int:card_id>/edit/", views.edit_card, name="edit_card"),
    path("cards/<int:card_id>/delete/", views.delete_card, name="delete_card"),
]

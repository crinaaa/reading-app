"""The question bank, and every quiz someone has taken."""

import random

from django.conf import settings
from django.db import models

from books.models import Book


class Question(models.Model):
    """A multiple-choice question about one book, written by a reader."""

    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="questions")
    # Empty for the sample questions that come with the app.
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="questions",
    )
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    text = models.CharField("question", max_length=300)
    # One column per answer keeps the table simple to read in SSMS.
    correct_answer = models.CharField(max_length=200)
    wrong_answer_1 = models.CharField(max_length=200)
    wrong_answer_2 = models.CharField(max_length=200)
    wrong_answer_3 = models.CharField(max_length=200)
    explanation = models.TextField(blank=True)
    has_spoilers = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["book", "difficulty", "id"]
        indexes = [models.Index(fields=["book", "difficulty"], name="question_book_difficulty")]

    def __str__(self):
        return self.text

    @property
    def wrong_answers(self):
        return [self.wrong_answer_1, self.wrong_answer_2, self.wrong_answer_3]

    def shuffled(self, rng=random):
        """A copy for one quiz: the answers in random order, and where the right one is."""
        options = [self.correct_answer, *self.wrong_answers]
        rng.shuffle(options)
        return {
            "id": self.pk,
            "text": self.text,
            "options": options,
            "correct": options.index(self.correct_answer),
            "explanation": self.explanation,
        }


class QuizAttempt(models.Model):
    """One quiz someone took.

    The questions are copied in, with their answers already shuffled. Then the
    marking stays correct even if the author edits or deletes a question later.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="quiz_attempts")
    difficulty = models.CharField(max_length=10, choices=Question.Difficulty.choices)
    questions = models.JSONField()  # a list made by Question.shuffled()
    answers = models.JSONField(null=True, blank=True)  # the chosen option for each question
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} on {self.book}"

    @property
    def total(self):
        return len(self.questions)

    @property
    def finished(self):
        return self.finished_at is not None

    def mark(self, chosen):
        """chosen is a list with one option number (or None) per question."""
        self.answers = chosen
        self.score = sum(
            1 for question, answer in zip(self.questions, chosen) if answer == question["correct"]
        )

    def review(self):
        """Each question with the reader's answer, for the results page."""
        return [
            {**question, "chosen": answer, "right": answer == question["correct"]}
            for question, answer in zip(self.questions, self.answers or [])
        ]

"""Questions, flashcards, and every quiz someone has taken.

Who can see what:
- The app's own questions and cards (author is empty) are shared by everyone.
  They come from the starter set or from the book's details.
- A reader's own questions and cards (author is set) are private to them.
"""

import random

from django.conf import settings
from django.db import models
from django.db.models import Q

from books.models import Book


class Source(models.TextChoices):
    SAMPLE = "sample", "About the story"
    BOOK_DATA = "data", "From the book's details"
    READER = "reader", "Written by you"


class Which(models.TextChoices):
    """Which questions a reader wants to use."""
    APP = "app", "The app's"
    MINE = "mine", "Mine"
    BOTH = "both", "Both"


class BankQuerySet(models.QuerySet):
    """Shared by questions and flashcards, so both follow the same privacy rule."""

    def app(self):
        return self.filter(author__isnull=True)

    def visible_to(self, user, which=Which.BOTH):
        # Never anyone else's: other readers' questions match neither filter.
        app, mine = Q(author__isnull=True), Q(author=user)
        return self.filter({Which.APP: app, Which.MINE: mine}.get(which, app | mine))


class Question(models.Model):
    """A multiple-choice question about one book."""

    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="questions")
    # Empty for the app's questions, which everyone shares.
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="questions",
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.READER)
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

    objects = BankQuerySet.as_manager()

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
            "spoilers": self.has_spoilers,
        }


class Flashcard(models.Model):
    """A card to study with: a prompt on the front, the answer on the back."""

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="flashcards")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name="flashcards",
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.READER)
    front = models.CharField(max_length=300)
    back = models.CharField(max_length=600)
    has_spoilers = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = BankQuerySet.as_manager()

    class Meta:
        ordering = ["book", "id"]
        indexes = [models.Index(fields=["book", "author"], name="flashcard_book_author")]

    def __str__(self):
        return self.front


class Generated(models.Model):
    """Which books already have the app's own questions.

    One row per book, so each book is done once, even if two people open its
    quiz at the same moment.
    """

    book = models.OneToOneField(Book, on_delete=models.CASCADE, related_name="generated")
    version = models.PositiveSmallIntegerField(default=1)  # see VERSION in generate.py
    questions_added = models.PositiveSmallIntegerField(default=0)
    cards_added = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.book}, version {self.version}"


class QuizAttempt(models.Model):
    """One quiz someone took.

    The questions are copied in, with their answers already shuffled. Then the
    marking stays correct even if the author edits or deletes a question later.
    """

    MIXED = "mixed"  # questions from every level
    LEVELS = [(MIXED, "Mixed"), *Question.Difficulty.choices]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="quiz_attempts")
    difficulty = models.CharField(max_length=10, choices=LEVELS)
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
            1 for question, answer in zip(self.questions, chosen, strict=False) if answer == question["correct"]
        )

    def review(self):
        """Each question with the reader's answer, for the results page."""
        return [
            {**question, "chosen": answer, "right": answer == question["correct"]}
            for question, answer in zip(self.questions, self.answers or [], strict=False)
        ]

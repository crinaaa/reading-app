"""Run with: python manage.py load_sample_questions"""

from django.core.management.base import BaseCommand
from django.db import transaction

from books.models import Book
from quizzes.models import Question
from quizzes.sample_questions import SAMPLE_QUESTIONS


class Command(BaseCommand):
    help = "Adds starter questions for a few classics. Safe to run again."

    @transaction.atomic
    def handle(self, *args, **options):
        added, missing = 0, set()
        for (title, author, difficulty, spoilers, text,
             right, wrong_1, wrong_2, wrong_3, explanation) in SAMPLE_QUESTIONS:
            book = (
                Book.objects.filter(title__iexact=title, authors__name__iexact=author)
                .order_by("-popularity", "id").first()
            )
            if book is None:
                missing.add(title)
                continue
            _, created = Question.objects.get_or_create(
                book=book, text=text,
                defaults={
                    "difficulty": difficulty, "has_spoilers": spoilers,
                    "correct_answer": right, "wrong_answer_1": wrong_1,
                    "wrong_answer_2": wrong_2, "wrong_answer_3": wrong_3,
                    "explanation": explanation,
                },
            )
            added += created
        if missing:
            self.stdout.write(f"Not in your database, skipped: {', '.join(sorted(missing))}")
        self.stdout.write(self.style.SUCCESS(f"Added {added} questions."))

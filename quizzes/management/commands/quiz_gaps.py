"""python manage.py quiz_gaps          the 50 most popular books without story questions
python manage.py quiz_gaps 200      ...or another number
"""

from django.core.management.base import BaseCommand

from books.models import Book
from quizzes.sample_questions import samples_for


class Command(BaseCommand):
    help = "Lists the most popular books that don't have questions about the story yet."

    def add_arguments(self, parser):
        parser.add_argument("count", nargs="?", type=int, default=50)

    def handle(self, *args, count, **options):
        shown = 0
        books = Book.objects.order_by("-popularity", "id").only("id", "title").prefetch_related("authors")
        for book in books[:count + 200]:
            if shown == count:
                break
            if not samples_for(book.title, [author.name for author in book.authors.all()]):
                shown += 1
                self.stdout.write(f"{book.title} | {book.author_names}")
        self.stdout.write(self.style.SUCCESS(f"{Book.objects.count():,} books in total."))

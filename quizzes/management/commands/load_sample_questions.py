"""python manage.py load_sample_questions

Not needed any more: a book gets its questions the first time someone opens its
quiz. This does it in advance for the books in sample_questions.py.
"""

from django.core.management.base import BaseCommand

from books.models import Book
from quizzes.generate import ensure_book_data
from quizzes.sample_questions import samples_for


class Command(BaseCommand):
    help = "Makes the questions for the books with hand-written ones. Safe to run again."

    def handle(self, *args, **options):
        done = []
        books = Book.objects.order_by("-popularity", "id").only("id", "title", "first_published", "description")
        for book in books.prefetch_related("authors")[:5000]:
            if samples_for(book.title, [author.name for author in book.authors.all()]):
                ensure_book_data(book)
                done.append(book.title)
        self.stdout.write(self.style.SUCCESS(f"{len(done)} books have story questions: {', '.join(done)}"))

"""Run with: python manage.py load_sample_books"""

import csv
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from books.models import Author, Book

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample_books.csv"


class Command(BaseCommand):
    help = "Adds the sample books. Safe to run again: existing books are skipped."

    # atomic: if any row fails, nothing is saved.
    @transaction.atomic
    def handle(self, *args, **options):
        added = 0
        with open(DATA_FILE, encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file, delimiter="|"):
                author, _ = Author.objects.get_or_create(name=row["author"])
                if Book.objects.filter(title=row["title"], authors=author).exists():
                    continue
                book = Book.objects.create(
                    title=row["title"], first_published=int(row["year"])
                )
                book.authors.add(author)
                added += 1
        self.stdout.write(self.style.SUCCESS(f"Added {added} books. Total: {Book.objects.count()}."))

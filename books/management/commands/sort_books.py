"""python manage.py sort_books

Rebuilds the search table and sorts every book into its section again. Run it
after changing the rules in books/sections.py.
"""

from django.core.management.base import BaseCommand
from django.db.models import Count

from books import search
from books.models import BookSearch
from books.sections import Section


class Command(BaseCommand):
    help = "Sort every book into its section again."

    def handle(self, *args, **options):
        total = search.rebuild(report=self.stdout.write)
        counts = dict(
            BookSearch.objects.order_by().values_list("section").annotate(n=Count("book_id"))
        )
        for code, label in [*Section.choices, ("", "No section")]:
            self.stdout.write(f"  {label}: {counts.get(code, 0):,}")
        self.stdout.write(self.style.SUCCESS(f"Sorted {total:,} books."))

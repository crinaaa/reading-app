"""Tests the import with tiny files in the same format as the real ones."""

import gzip
import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .management.commands.import_openlibrary import clean_description
from .models import Author, Book, UserBook


def work(title, *author_keys, **extra):
    return {
        "title": title,
        "description": f"About {title}",
        "authors": [{"author": {"key": key}, "type": {"key": "/type/author_role"}} for key in author_keys],
        **extra,
    }


class ImportTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

        self.write_records("authors", "/type/author", {
            "/authors/OL1A": {"name": "Frank Herbert"},
            "/authors/OL2A": {"name": "Émile Zola"},
            "/authors/OL9A": {"name": "Nobody needs me"},
        })
        self.write_records("works", "/type/work", {
            "/works/OL1W": work(
                "Dune", "/authors/OL1A", covers=[-1, 55], subjects=["Deserts", "Politics"],
                description={"type": "/type/text", "value": "Sand."},
            ),
            "/works/OL2W": work("Germinal", "/authors/OL2A", first_publish_date="March 1885"),
            "/works/OL3W": work("DUNE", "/authors/OL1A"),
            "/works/OL4W": {"title": "No description", "authors": []},
            "/works/OL5W": work("No readers", "/authors/OL1A"),
            "/works/OL6W": work("Lost author", "/authors/OL404A"),
        })
        self.write("ratings", [
            f"/works/OL{number}W\t\t5\t2024-01-01"
            for number, readers in [(1, 5), (2, 3), (3, 2), (4, 9), (6, 4)]
            for _ in range(readers)
        ])

    def write(self, name, lines):
        with gzip.open(self.folder / f"ol_dump_{name}_2026-11-30.txt.gz", "wt", encoding="utf-8") as file:
            file.write("\n".join(lines) + "\n")

    def write_records(self, name, kind, records):
        self.write(name, [
            f"{kind}\t{key}\t1\t2024-01-01T00:00:00\t{json.dumps({'key': key, **data})}"
            for key, data in records.items()
        ])

    def run_import(self, **options):
        call_command("import_openlibrary", str(self.folder), stdout=StringIO(), **options)

    def test_keeps_only_usable_books(self):
        self.run_import()
        self.assertEqual({b.title for b in Book.objects.all()}, {"Dune", "Germinal"})
        dune = Book.objects.get(title="Dune")
        self.assertEqual(
            (dune.description, dune.subjects, dune.cover_id, dune.popularity),
            ("Sand.", "Deserts, Politics", 55, 5),
        )
        germinal = Book.objects.get(title="Germinal")
        self.assertEqual((germinal.first_published, germinal.author_names), (1885, "Émile Zola"))
        self.assertFalse(Author.objects.filter(name="Nobody needs me").exists())

    def test_limit_keeps_the_most_popular(self):
        self.run_import(limit=1)
        self.assertEqual([b.title for b in Book.objects.all()], ["Dune"])

    def test_running_again_adds_nothing(self):
        self.run_import()
        self.run_import()
        self.assertEqual((Book.objects.count(), Author.objects.count()), (2, 2))

    def test_sample_book_stays_on_the_shelf(self):
        book = Book.objects.create(title="Dune", first_published=1965)
        book.authors.add(Author.objects.create(name="Frank Herbert"))
        user = User.objects.create_user("ana", "ana@example.com", "test-pass-91")
        UserBook.objects.create(user=user, book=book, status="read")

        self.run_import()

        self.assertEqual(Book.objects.filter(title="Dune").count(), 1)
        book.refresh_from_db()
        self.assertEqual((book.description, book.first_published), ("Sand.", 1965))
        self.assertEqual(Author.objects.filter(name="Frank Herbert").count(), 1)
        self.assertEqual(user.shelf.get().book, book)

    def test_works_together_with_the_sample_books(self):
        call_command("load_sample_books", stdout=StringIO())
        self.run_import()
        count = Book.objects.count()
        call_command("load_sample_books", stdout=StringIO())
        self.assertEqual(Book.objects.count(), count)

    def test_partly_downloaded_file(self):
        path = self.folder / "ol_dump_works_2026-11-30.txt.gz"
        path.write_bytes(path.read_bytes()[:-20])
        with self.assertRaisesMessage(CommandError, "partly downloaded"):
            self.run_import()

    def test_missing_file(self):
        (self.folder / "ol_dump_authors_2026-11-30.txt.gz").unlink()
        with self.assertRaisesMessage(CommandError, "ol_dump_authors"):
            self.run_import()

    def test_description_cleaning(self):
        raw = "A [desert](http://x.y) story. ([source][1])\r\n\r\n----------\r\n[1]: http://x.y"
        self.assertEqual(clean_description(raw), "A desert story.")

    def test_pages_show_the_imported_details(self):
        self.run_import()
        dune = Book.objects.get(title="Dune")
        response = self.client.get(reverse("book_detail", args=[dune.pk]))
        self.assertContains(response, "Sand.")
        self.assertContains(response, "/covers/55-L.jpg")
        titles = [b.title for b in self.client.get(reverse("book_list")).context["page"]]
        self.assertEqual(titles, ["Dune", "Germinal"])  # most popular first

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .. import search
from ..models import Author, Book, BookSearch


def book(title, author, popularity=0):
    made = Book.objects.create(title=title, popularity=popularity)
    made.authors.add(Author.objects.get_or_create(name=author)[0])
    return made


class SearchTableTests(TestCase):
    def setUp(self):
        self.hobbit = book("The Hobbit", "J. R. R. Tolkien", popularity=50)
        self.rings = book("The Lord of the Rings", "J. R. R. Tolkien", popularity=90)
        self.dune = book("Dune", "Frank Herbert", popularity=70)

    def text(self, book):
        return BookSearch.objects.get(book=book).text

    def test_rows_follow_books_and_authors(self):
        self.assertEqual(self.text(self.hobbit), "the hobbit | j. r. r. tolkien")
        self.hobbit.title = "The Hobbit, or There and Back Again"
        self.hobbit.save()
        self.assertIn("there and back again", self.text(self.hobbit))
        tolkien = Author.objects.get(name="J. R. R. Tolkien")
        tolkien.name = "John Ronald Reuel Tolkien"
        tolkien.save()
        self.assertIn("john ronald", self.text(self.rings))
        frank = Author.objects.get(name="Frank Herbert")
        frank.books.add(self.hobbit)  # from the author's side
        self.assertIn("frank herbert", self.text(self.hobbit))
        self.dune.delete()
        self.assertFalse(BookSearch.objects.filter(book_id=self.dune.pk).exists())

    def test_matching_by_title_or_author_most_popular_first(self):
        self.assertEqual(list(search.matching_ids("TOLKIEN")), [self.rings.pk, self.hobbit.pk])
        self.assertEqual(list(search.matching_ids("dun")), [self.dune.pk])
        self.assertEqual(list(search.matching_ids("nothing like this")), [])

    def test_rebuild_after_a_bulk_import(self):
        Book.objects.bulk_create([Book(title=f"Bulk {n}") for n in range(2500)])  # no signals
        self.assertEqual(BookSearch.objects.count(), 3)
        self.assertEqual(search.rebuild(), 2503)
        self.assertEqual(BookSearch.objects.count(), 2503)
        self.assertEqual(len(search.matching_ids("bulk 249")), 11)  # 249, 2490...2499


class BookListSearchTests(TestCase):
    def setUp(self):
        for n in range(30):
            book(f"Castle {n}", "Someone", popularity=n)
        book("Dune", "Frank Herbert", popularity=99)

    def test_results_and_pages(self):
        response = self.client.get(reverse("book_list"), {"q": "castle"})
        self.assertContains(response, "30 books matching")
        titles = [b.title for b in response.context["page"]]
        self.assertEqual(titles[:2], ["Castle 29", "Castle 28"])
        self.assertEqual(len(titles), 24)
        second = self.client.get(reverse("book_list"), {"q": "castle", "page": 2})
        self.assertEqual(len(list(second.context["page"])), 6)

    def test_finds_by_author(self):
        self.assertContains(self.client.get(reverse("book_list"), {"q": "herbert"}), "Dune")

    def test_never_reads_the_wide_books_table_to_search(self):
        with CaptureQueriesContext(connection) as queries:
            self.client.get(reverse("book_list"), {"q": "castle"})
        searches = [q["sql"] for q in queries if "LIKE" in q["sql"]]
        self.assertTrue(searches)
        self.assertTrue(all("books_booksearch" in sql and "description" not in sql
                            for sql in searches))

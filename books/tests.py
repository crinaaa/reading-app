from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Author, Book, UserBook

Status = UserBook.Status


class ShelfTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "ana@example.com", "test-pass-91")
        self.dan = User.objects.create_user("dan", "dan@example.com", "test-pass-92")
        self.book = Book.objects.create(title="Dune", first_published=1965)
        self.book.authors.add(Author.objects.create(name="Frank Herbert"))
        self.client.force_login(self.ana)

    def post(self, name, **data):
        return self.client.post(reverse(name, args=[self.book.pk]), data)

    def entry(self):
        return UserBook.objects.get(user=self.ana, book=self.book)

    def test_changing_shelf_keeps_a_single_row(self):
        for status in Status.values:
            self.post("set_status", status=status)
            self.assertEqual(self.entry().status, status)

    def test_database_refuses_duplicates(self):
        UserBook.objects.create(user=self.ana, book=self.book, status=Status.WANT)
        with self.assertRaises(IntegrityError), transaction.atomic():
            UserBook.objects.create(user=self.ana, book=self.book, status=Status.READ)

    def test_dates_follow_the_shelf(self):
        today = timezone.localdate()
        self.post("set_status", status=Status.READING)
        self.assertEqual((self.entry().started_on, self.entry().finished_on), (today, None))
        self.post("set_status", status=Status.READ)
        self.assertEqual((self.entry().started_on, self.entry().finished_on), (today, today))
        self.post("set_status", status=Status.READING)
        self.assertIsNone(self.entry().finished_on)

    def test_unknown_shelf_is_rejected(self):
        self.assertEqual(self.post("set_status", status="burned").status_code, 400)
        self.assertFalse(UserBook.objects.exists())

    def test_progress(self):
        self.post("set_status", status=Status.READING)
        self.post("update_progress", current_page=150, total_pages=600)
        self.assertEqual(self.entry().percent, 25)
        response = self.post("update_progress", current_page=700, total_pages=600)
        self.assertContains(response, "past the last page")
        self.assertEqual(self.entry().current_page, 150)

    def test_readers_cannot_touch_each_others_shelves(self):
        UserBook.objects.create(user=self.dan, book=self.book, status=Status.READ)
        self.assertNotContains(self.client.get(reverse("my_shelves")), "Dune")
        self.assertEqual(self.post("remove_book").status_code, 404)
        self.assertTrue(UserBook.objects.filter(user=self.dan).exists())

    def test_remove(self):
        self.post("set_status", status=Status.WANT)
        self.post("remove_book")
        self.assertFalse(UserBook.objects.exists())

    def test_shelving_needs_login_and_post(self):
        self.assertEqual(
            self.client.get(reverse("set_status", args=[self.book.pk])).status_code, 405
        )
        self.client.logout()
        self.assertIn(reverse("login"), self.post("set_status", status=Status.READ).url)

    def test_search_by_title_or_author(self):
        for query in ["dun", "herbert"]:
            self.assertContains(self.client.get(reverse("book_list"), {"q": query}), "Dune")
        self.assertNotContains(self.client.get(reverse("book_list"), {"q": "zzz"}), "Dune")


class SampleBooksTests(TestCase):
    def test_loading_twice_adds_nothing_new(self):
        call_command("load_sample_books", stdout=StringIO())
        count = Book.objects.count()
        self.assertGreaterEqual(count, 200)
        call_command("load_sample_books", stdout=StringIO())
        self.assertEqual(Book.objects.count(), count)

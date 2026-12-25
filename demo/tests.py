from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from books.models import Book, Review
from friends.models import Friendship
from quizzes.models import Question

from .guests import FRIEND, delete_expired


class DemoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_sample_books", verbosity=0, stdout=StringIO())

    def setUp(self):
        cache.clear()

    def start(self):
        self.client.logout()
        response = self.client.post(reverse("start_demo"))
        self.assertRedirects(response, reverse("library"))
        return User.objects.get(pk=self.client.session["_auth_user_id"])

    def test_guest_gets_a_full_library(self):
        guest = self.start()
        self.assertTrue(guest.is_demo)
        self.assertFalse(guest.has_usable_password())
        self.assertEqual(guest.shelf.filter(status="read").count(), 30)
        self.assertEqual(guest.shelf.get(status="reading").book.title, "Frankenstein")
        self.assertEqual(guest.shelf.filter(status="want").count(), 4)
        response = self.client.get(reverse("diary"))
        self.assertEqual(response.context["stats"]["current"], 9)

    def test_every_page_opens_for_a_guest(self):
        guest = self.start()
        book = guest.shelf.get(status="reading").book
        for url in [
            reverse("my_shelves"), reverse("library"), reverse("diary"), reverse("friends"), reverse("settings"),
            reverse("compare_libraries", args=[FRIEND]), reverse("quiz_start", args=[book.pk]),
            reverse("book_detail", args=[book.pk]),
        ]:
            response = self.client.get(url)
            self.assertContains(response, "visiting as a guest", msg_prefix=url)

    def test_the_button_is_on_the_home_page_and_links_dont_start_it(self):
        self.assertContains(self.client.get(reverse("home")), "Try the demo")
        self.assertEqual(self.client.get(reverse("start_demo")).status_code, 405)
        self.assertFalse(User.objects.exists())

    def test_each_visitor_gets_their_own_guest_but_shares_the_friend(self):
        one, two = self.start(), self.start()
        self.assertNotEqual(one, two)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(Friendship.objects.filter(requester__username=FRIEND).count(), 2)

    def test_a_logged_in_reader_keeps_their_account(self):
        ana = User.objects.create_user("ana", "a-long-test-phrase-42")
        self.client.force_login(ana)
        self.client.post(reverse("start_demo"))
        self.assertEqual(self.client.session["_auth_user_id"], str(ana.pk))
        self.assertEqual(User.objects.count(), 1)

    def test_other_readers_never_see_guest_reviews_or_ratings(self):
        guest = self.start()
        book = guest.shelf.filter(status="read").first().book
        Review.objects.create(user=guest, book=book, rating=4, text="Written by a guest")
        page = reverse("book_detail", args=[book.pk])
        self.assertContains(self.client.get(page), "Written by a guest")
        self.client.logout()
        self.assertNotContains(self.client.get(page), "Written by a guest")
        self.assertEqual(book.rating_summary()["count"], 0)

    def test_guests_and_readers_cant_send_each_other_requests(self):
        ana = User.objects.create_user("ana", "a-long-test-phrase-42")
        guest = self.start()
        self.client.post(reverse("add_friend"), {"username": "ana"})
        self.client.force_login(ana)
        self.client.post(reverse("add_friend"), {"username": guest.username})
        self.assertFalse(Friendship.objects.filter(pair=Friendship.pair_of(ana, guest)).exists())

    def test_a_guest_can_sign_up(self):
        self.start()
        self.assertEqual(self.client.get(reverse("signup")).status_code, 200)
        self.client.post(reverse("signup"), {
            "username": "ana", "password1": "a-long-test-phrase-42", "password2": "a-long-test-phrase-42",
        })
        ana = User.objects.get(username="ana")
        self.assertFalse(ana.is_demo)
        self.assertEqual(self.client.session["_auth_user_id"], str(ana.pk))
        self.assertFalse(self.client.session.get_expire_at_browser_close())
        self.assertGreater(self.client.session.get_expiry_age(), 60 * 60 * 24 * 7)

    def test_old_guests_are_deleted_with_everything_they_made(self):
        ana = User.objects.create_user("ana", "a-long-test-phrase-42")
        old, new = self.start(), self.start()
        Question.objects.create(
            book=Book.objects.first(), author=old, source="reader", difficulty="easy", text="Who?",
            correct_answer="A", wrong_answer_1="B", wrong_answer_2="C", wrong_answer_3="D",
        )
        long_ago = timezone.now() - timedelta(days=2)
        User.objects.exclude(pk=new.pk).update(date_joined=long_ago)
        self.assertEqual(delete_expired(), 1)
        self.assertEqual(set(User.objects.values_list("username", flat=True)), {ana.username, new.username, FRIEND})
        self.assertFalse(Review.objects.filter(user_id=old.pk).exists())
        self.assertFalse(Question.objects.filter(text="Who?").exists())

    def test_there_is_a_limit(self):
        self.start()
        self.client.logout()
        with patch("demo.guests.MAX_GUESTS", 1):
            response = self.client.post(reverse("start_demo"), follow=True)
        self.assertContains(response, "The demo is full right now")
        self.assertEqual(User.objects.count(), 2)

    def test_starting_it_takes_few_queries(self):
        self.start()
        self.client.logout()
        with CaptureQueriesContext(connection) as queries:
            self.client.post(reverse("start_demo"))
        self.assertLess(len(queries), 30)


class SmallCatalogueTests(TestCase):
    def test_works_without_the_listed_books(self):
        cache.clear()
        for number in range(3):
            Book.objects.create(title=f"Book {number}")
        self.assertRedirects(self.client.post(reverse("start_demo")), reverse("library"))

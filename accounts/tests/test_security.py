from datetime import timedelta

from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from books.models import Book, Review, UserBook
from diary.models import DiaryEntry
from friends.models import Friendship
from quizzes.models import Question

from ..models import LoginFailure, User
from ..throttle import PER_ADDRESS, PER_READER, client_address

PASSWORD = "a-long-test-phrase-42"
BLOCKED = "Too many wrong passwords"


class LoginLimitTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", PASSWORD)

    def log_in(self, username="ana", password="wrong", address="203.0.113.5", page="login"):
        return self.client.post(
            reverse(page), {"username": username, "password": password}, REMOTE_ADDR=address
        )

    def fail(self, times, **kwargs):
        for _ in range(times):
            self.assertNotContains(self.log_in(**kwargs), BLOCKED)

    def test_blocked_after_five_even_with_the_right_password(self):
        self.fail(PER_READER)
        self.assertContains(self.log_in(password=PASSWORD), BLOCKED)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_changing_capitals_doesnt_help(self):
        self.fail(PER_READER)
        self.assertContains(self.log_in(username="ANA"), BLOCKED)

    def test_the_reader_can_still_log_in_from_elsewhere(self):
        self.fail(PER_READER)
        response = self.log_in(password=PASSWORD, address="198.51.100.7")
        self.assertRedirects(response, reverse("my_shelves"))

    def test_one_address_cant_try_many_readers(self):
        for number in range(PER_ADDRESS):
            self.fail(1, username=f"reader{number}")
        self.assertContains(self.log_in(username="somebody-new"), BLOCKED)

    def test_over_after_fifteen_minutes_and_cleaned_up(self):
        self.fail(PER_READER)
        LoginFailure.objects.update(created_at=timezone.now() - timedelta(minutes=16))
        self.fail(1)
        self.assertEqual(LoginFailure.objects.count(), 2)
        self.assertRedirects(self.log_in(password=PASSWORD), reverse("my_shelves"))

    def test_a_correct_password_resets_the_count(self):
        self.fail(PER_READER - 1)
        self.log_in(password=PASSWORD)
        self.client.logout()
        self.fail(PER_READER)

    def test_admin_login_has_the_same_limit(self):
        self.fail(PER_READER, page="admin:login")
        self.assertContains(self.log_in(page="admin:login"), BLOCKED)

    def test_no_username_or_address_is_stored(self):
        self.fail(1)
        stored = str(list(LoginFailure.objects.values()))
        self.assertNotIn("ana", stored)
        self.assertNotIn("203.0.113.5", stored)

    def test_an_empty_or_strange_form_doesnt_crash(self):
        for username in ("", "\u0130\u00df\u4e66" * 40, "x" * 500):
            self.assertEqual(self.log_in(username=username).status_code, 200)


class ClientAddressTests(SimpleTestCase):
    def address(self, forwarded=None):
        extra = {"HTTP_X_FORWARDED_FOR": forwarded} if forwarded is not None else {}
        return client_address(RequestFactory().get("/", REMOTE_ADDR="10.0.0.1", **extra))

    def test_the_header_is_ignored_away_from_azure(self):
        self.assertEqual(self.address("203.0.113.5"), "10.0.0.1")

    @override_settings(AZURE_HOST="usi.example")
    def test_on_azure_only_the_last_part_counts(self):
        self.assertEqual(self.address("1.2.3.4, 203.0.113.5:51234"), "203.0.113.5")
        self.assertEqual(self.address("203.0.113.5"), "203.0.113.5")
        self.assertEqual(self.address("[2001:db8:1:2:3::4]:443"), "2001:db8:1:2::/64")
        self.assertEqual(self.address("2001:db8:1:2:9::9"), "2001:db8:1:2::/64")
        self.assertEqual(self.address("nonsense"), "unknown")
        self.assertEqual(self.address(), "10.0.0.1")


class DeleteAccountTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", PASSWORD)
        self.dan = User.objects.create_user("dan", PASSWORD)
        self.book = Book.objects.create(title="Dune")
        for user in (self.ana, self.dan):
            UserBook.objects.create(user=user, book=self.book, status="read")
            Review.objects.create(user=user, book=self.book, rating=16)
            DiaryEntry.objects.create(
                user=user, book=self.book, date=timezone.localdate(), pages_read=5, thoughts="Sand"
            )
            Question.objects.create(
                book=self.book, author=user, source="reader", difficulty="easy", text="Who?",
                correct_answer="A", wrong_answer_1="B", wrong_answer_2="C", wrong_answer_3="D",
            )
        Friendship.objects.create(requester=self.ana, receiver=self.dan, accepted_at=timezone.now())
        self.client.force_login(self.ana)
        self.url = reverse("delete_account")

    def test_deletes_everything_of_mine_and_nothing_else(self):
        response = self.client.post(self.url, {"password": PASSWORD}, follow=True)
        self.assertContains(response, "everything in it was deleted")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(list(User.objects.all()), [self.dan])
        for model in (UserBook, Review, DiaryEntry, Question):
            self.assertEqual(model.objects.count(), 1, model)
        self.assertFalse(Friendship.objects.exists())
        self.assertTrue(Book.objects.exists())

    def test_needs_the_password_and_a_post(self):
        self.client.get(self.url, {"password": PASSWORD})
        self.assertContains(self.client.post(self.url, {"password": "wrong"}), "not your password")
        self.assertEqual(User.objects.count(), 2)

    def test_not_for_admins_guests_or_strangers(self):
        for field in ("is_staff", "is_demo"):
            User.objects.filter(pk=self.ana.pk).update(is_staff=False, is_demo=False)
            User.objects.filter(pk=self.ana.pk).update(**{field: True})
            self.assertRedirects(self.client.post(self.url, {"password": PASSWORD}), reverse("settings"))
            self.assertNotContains(self.client.get(reverse("settings")), self.url)
        self.client.logout()
        self.assertEqual(self.client.post(self.url, {"password": PASSWORD}).status_code, 302)
        self.assertEqual(User.objects.count(), 2)


class PrivacyTests(TestCase):
    def test_linked_from_every_page(self):
        self.assertContains(self.client.get(reverse("home")), reverse("privacy"))
        self.assertContains(self.client.get(reverse("privacy")), "Who can see it")

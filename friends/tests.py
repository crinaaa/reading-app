from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from books.models import Book, Review, UserBook

from .comparison import compare
from .models import Friendship, friends_of


class ComparisonTests(SimpleTestCase):
    def test_sets_and_match(self):
        result = compare({1: None, 2: None, 3: None}, {2: None, 3: None, 4: None})
        self.assertEqual((result.both, result.only_mine, result.only_theirs), ({2, 3}, {1}, {4}))
        self.assertEqual(result.match, 50)

    def test_extremes(self):
        self.assertEqual(compare({}, {}).match, 0)
        self.assertEqual(compare({1: 5}, {2: 5}).match, 0)
        self.assertEqual(compare({1: 5}, {1: 2}).match, 100)

    def test_gap_uses_only_books_rated_by_both(self):
        result = compare({1: 5, 2: 3.5, 3: 1}, {1: 4, 2: 4, 3: None})
        self.assertEqual((result.rated_by_both, result.average_gap), (2, 0.75))
        self.assertIsNone(compare({1: 5}, {1: None}).average_gap)


class FriendTests(TestCase):
    def setUp(self):
        self.ana, self.dan, self.eva = (
            User.objects.create_user(name, f"{name}@example.com", "test-pass-91")
            for name in ("ana", "dan", "eva")
        )
        self.client.force_login(self.ana)

    def add(self, username):
        return self.client.post(reverse("add_friend"), {"username": username}, follow=True)

    def befriend(self, user, other):
        return Friendship.objects.create(
            requester=user, receiver=other, accepted_at=timezone.now()
        )

    def compare_page(self, username="dan"):
        return self.client.get(reverse("compare_libraries", args=[username]))

    def shelve(self, user, title, status="read", rating=None):
        book, _ = Book.objects.get_or_create(title=title)
        UserBook.objects.create(user=user, book=book, status=status)
        if rating:
            Review.objects.create(user=user, book=book, rating=rating)

    def test_request_then_accept(self):
        self.add("DAN")  # capital letters don't matter
        self.assertFalse(friends_of(self.ana).exists())
        request = Friendship.objects.get()

        # The sender can't accept their own request.
        url = reverse("accept_request", args=[request.pk])
        self.assertEqual(self.client.post(url).status_code, 404)

        self.client.force_login(self.dan)
        self.assertContains(self.client.get(reverse("friends")), "Friends (1)")
        self.client.post(url)
        self.assertEqual(friends_of(self.ana).get(), self.dan)
        self.assertEqual(friends_of(self.dan).get(), self.ana)

    def test_asking_someone_who_already_asked_you_makes_you_friends(self):
        Friendship.objects.create(requester=self.dan, receiver=self.ana)
        self.add("dan")
        self.assertEqual(friends_of(self.ana).get(), self.dan)
        self.assertEqual(Friendship.objects.count(), 1)

    def test_requests_that_make_no_sense(self):
        self.assertContains(self.add("nobody"), "no reader called")
        self.assertContains(self.add("ana"), "That&#x27;s you")
        self.add("dan")
        self.add("dan")
        self.assertEqual(Friendship.objects.count(), 1)

    def test_database_refuses_a_second_row_in_the_other_direction(self):
        self.befriend(self.ana, self.dan)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.befriend(self.dan, self.ana)

    def test_remove(self):
        self.befriend(self.dan, self.ana)
        self.client.post(reverse("remove_friendship", args=["dan"]))
        self.assertFalse(friends_of(self.dan).exists())
        self.assertEqual(self.compare_page().status_code, 404)

    def test_cannot_remove_other_peoples_friendships(self):
        self.befriend(self.dan, self.eva)
        self.client.post(reverse("remove_friendship", args=["dan"]))
        self.assertEqual(Friendship.objects.count(), 1)

    def test_strangers_and_waiting_requests_see_nothing(self):
        self.assertEqual(self.compare_page().status_code, 404)
        self.add("dan")
        self.assertEqual(self.compare_page().status_code, 404)

    def test_hidden_library(self):
        self.befriend(self.ana, self.dan)
        self.shelve(self.dan, "Secret book")
        User.objects.filter(pk=self.dan.pk).update(share_library=False)
        response = self.compare_page()
        self.assertContains(response, "keeps their library private")
        self.assertNotContains(response, "Secret book")

    def test_comparison_page(self):
        self.befriend(self.ana, self.dan)
        self.shelve(self.ana, "Dune", rating=4)
        # A newer review replaces the first rating in the comparison.
        Review.objects.create(user=self.ana, book=Book.objects.get(), rating=20)
        self.shelve(self.dan, "Dune", rating=16)
        self.shelve(self.ana, "Emma")
        self.shelve(self.dan, "It", rating=8)
        self.shelve(self.dan, "Circe", rating=18)
        self.shelve(self.dan, "Wanted", status="want")
        self.shelve(self.dan, "Gave up", status="dnf")

        response = self.compare_page()
        context = response.context
        self.assertEqual(context["result"].match, 25)
        self.assertEqual(context["result"].average_gap, 1)
        self.assertEqual([r["book"].title for r in context["both"]], ["Dune"])
        self.assertEqual([r["book"].title for r in context["only_theirs"]], ["Circe", "It"])
        self.assertEqual([r["book"].title for r in context["only_mine"]], ["Emma"])
        self.assertNotContains(response, "Wanted")
        self.assertNotContains(response, "Gave up")

    def test_empty_libraries(self):
        self.befriend(self.ana, self.dan)
        self.assertEqual(self.compare_page().status_code, 200)

    def test_needs_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("friends")).status_code, 302)
        self.assertEqual(self.compare_page().status_code, 302)

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Book, Review, UserBook


class ReviewTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "ana@example.com", "test-pass-91")
        self.dan = User.objects.create_user("dan", "dan@example.com", "test-pass-92")
        self.book = Book.objects.create(title="Dune")
        self.shelf = UserBook.objects.create(user=self.ana, book=self.book, status="read")
        self.client.force_login(self.ana)

    def review(self, **data):
        return self.client.post(reverse("save_review", args=[self.book.pk]), data)

    def page(self):
        return self.client.get(reverse("book_detail", args=[self.book.pk]))

    def test_quarter_stars_are_stored_as_whole_numbers(self):
        self.review(stars="4.25", text="Good")
        review = Review.objects.get()
        self.assertEqual((review.rating, review.stars), (17, 4.25))

    def test_saving_again_edits_the_same_review(self):
        self.review(stars="4", text="Good")
        self.review(stars="2", text="Changed my mind")
        self.assertEqual(Review.objects.get().stars, 2)

    def test_stars_or_text_alone_are_enough_but_not_neither(self):
        self.review(stars="0", text="")
        self.assertFalse(Review.objects.exists())
        self.review(stars="0", text="No stars, just words")
        self.assertIsNone(Review.objects.get().rating)
        self.review(stars="3", text="")
        self.assertEqual(Review.objects.get().stars, 3)

    def test_bad_ratings_are_rejected(self):
        for stars in ["5.25", "-1", "3.1", "abc"]:
            self.review(stars=stars, text="x")
        self.assertFalse(Review.objects.exists())
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.ana, book=self.book, rating=21)

    def test_only_books_you_read_or_gave_up_on(self):
        for status, code in [("want", 404), ("reading", 404), ("dnf", 302)]:
            UserBook.objects.filter(pk=self.shelf.pk).update(status=status)
            self.assertEqual(self.review(stars="3").status_code, code)

    def test_average_ignores_reviews_without_stars(self):
        Review.objects.create(user=self.ana, book=self.book, rating=17)
        Review.objects.create(user=self.dan, book=self.book, rating=20)
        third = User.objects.create_user("eva", "eva@example.com", "test-pass-93")
        Review.objects.create(user=third, book=self.book, text="Words only")
        summary = self.book.rating_summary()
        self.assertEqual((summary["average"], summary["count"]), (4.625, 2))

    def test_spoilers_are_hidden_behind_a_click(self):
        Review.objects.create(user=self.dan, book=self.book, text="He wins", has_spoilers=True)
        self.assertContains(self.page(), "<summary>Contains spoilers")

    def test_text_is_escaped(self):
        Review.objects.create(user=self.dan, book=self.book, text="<script>alert(1)</script>")
        self.assertNotContains(self.page(), "<script>alert(1)")

    def test_delete_removes_only_your_own(self):
        Review.objects.create(user=self.dan, book=self.book, rating=4)
        url = reverse("delete_review", args=[self.book.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.review(stars="3")
        self.client.post(url)
        self.assertEqual(Review.objects.get().user, self.dan)

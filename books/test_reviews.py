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
        return self.client.post(reverse("add_review", args=[self.book.pk]), data)

    def page(self):
        return self.client.get(reverse("book_detail", args=[self.book.pk]))

    def test_quarter_stars_are_stored_as_whole_numbers(self):
        self.review(stars="4.25", text="Good")
        review = Review.objects.get()
        self.assertEqual((review.rating, review.stars), (17, 4.25))

    def test_several_reviews_of_the_same_book(self):
        self.review(stars="4", text="Good")
        self.review(stars="2", text="Worse the second time")
        self.assertEqual(Review.objects.count(), 2)
        self.assertContains(self.page(), "Good")
        self.assertContains(self.page(), "Worse the second time")
        self.assertContains(self.page(), "Add another review")

    def test_only_the_newest_rating_of_each_reader_counts(self):
        self.review(stars="1", text="")
        self.review(stars="5", text="")
        self.review(stars="0", text="Words only")
        Review.objects.create(user=self.dan, book=self.book, rating=16)
        summary = self.book.rating_summary()
        self.assertEqual((summary["average"], summary["count"]), (4.5, 2))

    def test_edit_and_delete_only_your_own(self):
        self.review(stars="4", text="Good")
        self.review(stars="2", text="Bad")
        mine = Review.objects.get(text="Good")
        self.assertContains(self.client.get(reverse("edit_review", args=[mine.pk])), 'value="4.0"')
        self.client.post(reverse("edit_review", args=[mine.pk]), {"stars": "3.75", "text": "Fine"})
        mine.refresh_from_db()
        self.assertEqual((mine.stars, mine.text), (3.75, "Fine"))
        self.client.post(reverse("delete_review", args=[mine.pk]))
        self.assertEqual(Review.objects.get().text, "Bad")

        theirs = Review.objects.create(user=self.dan, book=self.book, rating=4)
        for name in ("edit_review", "delete_review"):
            self.assertEqual(self.client.post(reverse(name, args=[theirs.pk])).status_code, 404)

    def test_stars_or_text_alone_are_enough_but_not_neither(self):
        self.review(stars="0", text="")
        self.assertFalse(Review.objects.exists())
        self.review(stars="0", text="No stars, just words")
        self.review(stars="3", text="")
        self.assertEqual({r.stars for r in Review.objects.all()}, {None, 3})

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

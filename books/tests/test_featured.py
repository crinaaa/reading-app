from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from ..models import Author, Book


def book(title, author, popularity=0):
    made = Book.objects.create(title=title, popularity=popularity)
    made.authors.add(Author.objects.get_or_create(name=author)[0])
    return made


class FeaturedTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def titles(self):
        return [b.title for b in self.client.get(reverse("home")).context["books"]]

    def test_the_chosen_books_in_order(self):
        expected = [
            ("Atomic Habits", "James Clear"),
            ("Harry Potter and the Philosopher's Stone", "J. K. Rowling"),
            ("A Man Called Ove", "Fredrik Backman"), ("Pet Sematary", "Stephen King"),
            ("Where the Crawdads Sing", "Delia Owens"), ("Twilight", "Stephenie Meyer"),
            ("The Silent Patient", "Alex Michaelides"),
        ]
        for title, author in reversed(expected):
            book(title, author)
        book("Very popular", "Someone", 9999)
        book("Twilight", "Someone Else", 9999)
        book("Twilight: the graphic novel", "Stephenie Meyer", 9999)
        self.assertEqual(self.titles(), [title for title, _ in expected])

    def test_missing_books_are_replaced_with_popular_ones(self):
        for n in range(10):
            book(f"Popular {n}", "Someone", 100 - n)
        book("Pet Sematary", "Stephen King")
        self.assertEqual(self.titles(), ["Pet Sematary", *(f"Popular {n}" for n in range(6))])

    def test_an_empty_database(self):
        self.assertEqual(self.titles(), [])

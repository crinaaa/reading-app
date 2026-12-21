from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from accounts.models import User
from books.models import Author, Book, UserBook

from . import layout


def spines(count, pages=300):
    return [layout.make_spine(n, f"Book {n}", pages) for n in range(count)]


class LayoutTests(SimpleTestCase):
    def test_empty_library_is_one_empty_bookcase(self):
        cases = layout.arrange([])
        self.assertEqual([len(case) for case in cases], [layout.SHELVES_PER_CASE])

    def test_longer_books_are_thicker_within_limits(self):
        widths = [layout.make_spine(1, "X", pages).width for pages in (10, 300, 500, 9000)]
        self.assertEqual(widths, sorted(widths))
        self.assertEqual((widths[0], widths[-1]), (layout.THINNEST, layout.THICKEST))

    def test_the_same_title_always_looks_the_same(self):
        self.assertEqual(layout.make_spine(1, "Dune"), layout.make_spine(1, "Dune"))

    def test_nothing_is_lost_overlaps_or_sticks_out(self):
        books = [layout.make_spine(n, f"Book {n}", n * 13 % 1200) for n in range(200)]
        cases = layout.arrange(books)
        placed = []
        for case in cases:
            self.assertEqual(len(case), layout.SHELVES_PER_CASE)
            for shelf in case:
                edge = layout.SIDE
                for spine in shelf.spines:
                    self.assertEqual(spine.x, edge)
                    self.assertEqual(spine.y + spine.height, shelf.y)
                    self.assertLess(spine.height, layout.SHELF_HEIGHT)
                    edge += spine.width
                    placed.append(spine.book_id)
                self.assertLessEqual(edge, layout.CASE_WIDTH - layout.SIDE)
                if shelf.decoration:
                    self.assertLessEqual(edge, shelf.decoration_x)
        self.assertEqual(placed, list(range(200)))

    def test_long_titles_are_shortened(self):
        for title in ["A" * 200, "Many short words " * 20]:
            for pages, count in [(50, 1), (500, 2)]:
                spine = layout.make_spine(1, title, pages)
                self.assertEqual(len(spine.lines), count)
                self.assertTrue(spine.lines[-1].endswith("…"))
                for line in spine.lines:
                    self.assertLess(
                        len(line) * spine.font_size * layout.LETTER_WIDTH, spine.height
                    )

    def test_ribbon_shows_progress(self):
        finished, start, end = (layout.make_spine(1, "X", 300, p) for p in (None, 0, 100))
        self.assertEqual(finished.ribbon, 0)
        self.assertLess(start.ribbon, end.ribbon)
        self.assertLess(end.ribbon, end.height)


    def test_ribbon_never_covers_the_title(self):
        for pages in (50, 329, 500, 900):
            spine = layout.make_spine(1, "The Lion, the Witch and the Wardrobe", pages, 66)
            half_text = 8 * (len(spine.lines) - 1) + spine.font_size // 2
            self.assertLessEqual(spine.middle_x + half_text, spine.ribbon_x)


class LibraryPageTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "ana@example.com", "test-pass-91")
        self.client.force_login(self.ana)

    def add(self, title, author, status, user=None):
        book = Book.objects.create(title=title)
        book.authors.add(Author.objects.create(name=author))
        UserBook.objects.create(user=user or self.ana, book=book, status=status)

    def titles(self, **query):
        response = self.client.get(reverse("library"), query)
        return [s.title for case in response.context["cases"] for shelf in case for s in shelf.spines]

    def test_shows_only_my_read_and_current_books(self):
        dan = User.objects.create_user("dan", "dan@example.com", "test-pass-92")
        self.add("Reading", "A", "reading")
        self.add("Read", "A", "read")
        self.add("Want", "A", "want")
        self.add("Gave up", "A", "dnf")
        self.add("Not mine", "A", "read", user=dan)
        self.assertEqual(self.titles(), ["Read", "Reading"])

    def test_sorting(self):
        self.add("Zoo", "Jane Austen", "read")
        self.add("Ant", "Émile Zola", "read")
        self.assertEqual(self.titles(sort="title"), ["Ant", "Zoo"])
        self.assertEqual(self.titles(sort="author"), ["Zoo", "Ant"])
        self.assertEqual(len(self.titles(sort="colour")), 2)
        self.assertEqual(self.titles(sort="nonsense"), ["Zoo", "Ant"])

    def test_titles_are_escaped(self):
        self.add("<script>x</script>", "A", "read")
        self.assertNotContains(self.client.get(reverse("library")), "<script>x")

    def test_needs_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("library")).status_code, 302)

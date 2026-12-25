from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from accounts.models import User

from ..models import Author, Book, BookSearch
from ..sections import Section, section_for


class RuleTests(SimpleTestCase):
    def test_typical_open_library_subjects(self):
        for subjects, section in [
            ("Fiction, thrillers, suspense, Missing persons, Marriage, fiction", "thriller"),
            ("Science fiction, Horror tales, Monsters, fiction", "sci-fi"),
            ("Fiction, romance, general, Courtship, Sisters, Psychological fiction", "romance"),
            ("World War, 1939-1945, Fiction, historical, France, History", "historical"),
            ("Decision making, Reasoning, Psychology, Cognitive psychology", "psychology"),
            ("Fantasy fiction, Dragons, Wizards", ""),
        ]:
            self.assertEqual(section_for(subjects), section, subjects)

    def test_nothing_known_means_no_section(self):
        self.assertEqual(section_for(""), "")
        self.assertEqual(section_for(None), "")
        self.assertEqual(section_for("English literature, History and criticism"), "")


class SectionPageTests(TestCase):
    def setUp(self):
        for title, subjects, popularity in [
            ("Gone Girl", "Thrillers", 5), ("The Moonstone", "Detective stories", 9),
            ("Dune", "Science fiction", 7),
        ]:
            book = Book.objects.create(title=title, subjects=subjects, popularity=popularity)
            book.authors.add(Author.objects.create(name=f"Author of {title}"))
        self.url = reverse("book_list")

    def titles(self, **query):
        return [book.title for book in self.client.get(self.url, query).context["page"]]

    def test_one_section_most_popular_first(self):
        self.assertEqual(self.titles(section="thriller"), ["The Moonstone", "Gone Girl"])
        self.assertEqual(self.titles(), ["The Moonstone", "Dune", "Gone Girl"])
        self.assertEqual(self.titles(section="nonsense"), ["The Moonstone", "Dune", "Gone Girl"])

    def test_search_inside_a_section(self):
        self.assertEqual(self.titles(section="thriller", q="girl"), ["Gone Girl"])
        response = self.client.get(self.url, {"section": "thriller", "q": "dune"})
        self.assertContains(response, "Search every section")
        self.assertContains(response, '<input type="hidden" name="section" value="thriller">')

    def test_a_book_moves_when_its_subjects_change(self):
        dune = Book.objects.get(title="Dune")
        dune.subjects = "Love stories"
        dune.save()
        self.assertEqual(BookSearch.objects.get(book=dune).section, "romance")
        self.assertContains(self.client.get(reverse("book_detail", args=[dune.pk])),
                            f"{self.url}?section=romance")

    def test_a_book_without_a_section_is_still_listed(self):
        Book.objects.create(title="The Hobbit", subjects="Dragons")
        self.assertIn("The Hobbit", self.titles())
        self.assertNotContains(
            self.client.get(reverse("book_detail", args=[Book.objects.get(title="The Hobbit").pk])),
            "Section:")

    def test_sort_books_command(self):
        BookSearch.objects.update(section="")
        out = StringIO()
        call_command("sort_books", stdout=out)
        self.assertEqual(self.titles(section="sci-fi"), ["Dune"])
        self.assertIn("Sorted 3 books", out.getvalue())


class MenuTests(TestCase):
    def test_every_page_lists_the_sections(self):
        response = self.client.get(reverse("login"))
        for code, _label in Section.choices:
            self.assertContains(response, f"?section={code}")
        self.assertNotContains(response, "side-menu")

    def test_the_main_menu_is_for_readers(self):
        self.client.force_login(User.objects.create_user("ana", "test-pass-91"))
        response = self.client.get(reverse("book_list"))
        for name in ("my_shelves", "library", "diary", "friends", "settings", "logout"):
            self.assertContains(response, reverse(name))

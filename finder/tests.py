"""The finder is tested with a fake Gemini that follows a script, so no test
ever calls the real API."""

from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from google.genai import types

from accounts.models import User
from books.models import Author, Book

from . import agent
from .models import Search


def tool_use(name, id, **arguments):
    """One function call, as Gemini sends it."""
    return types.Part(function_call=types.FunctionCall(name=name, id=id, args=arguments))


def Response(*parts):
    """A real Gemini response object, holding the given parts."""
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(parts)))],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=100, candidates_token_count=50),
    )


def text(words):
    return types.Part.from_text(text=words)


class ScriptedGemini:
    """Gives back the prepared responses one by one, and records every request."""

    def __init__(self, *responses, error=None):
        self.responses, self.error, self.requests = list(responses), error, []
        self.models = self

    def generate_content(self, model, contents, config):
        # Copy the list: the agent keeps adding to it after this call.
        self.requests.append({"model": model, "contents": list(contents), "config": config})
        if self.error:
            raise self.error
        return self.responses.pop(0)


class RateLimited(Exception):
    code = 429


def book(title, author, year=None, popularity=0):
    made = Book.objects.create(title=title, first_published=year, popularity=popularity)
    made.authors.add(Author.objects.get_or_create(name=author)[0])
    return made


def suggestion(title, author, why="It matches.", **more):
    return {"title": title, "author": author, "why": why, **more}


class CatalogueToolTests(TestCase):
    def setUp(self):
        self.hobbit = book("The Hobbit", "J. R. R. Tolkien", 1937, popularity=10)
        book("The Hobbit Companion", "David Day", 1997)

    def test_finds_by_title_and_author_surname(self):
        found = agent.search_catalogue("hobbit", "Tolkien")
        self.assertEqual(found, [{"book_id": self.hobbit.pk, "title": "The Hobbit",
                                  "authors": "J. R. R. Tolkien", "year": 1937}])
        self.assertEqual(len(agent.search_catalogue("hobbit")), 2)

    def test_nothing_for_unknown_or_tiny_titles(self):
        self.assertEqual(agent.search_catalogue("Dune"), [])
        self.assertEqual(agent.search_catalogue("a"), [])


class AgentLoopTests(TestCase):
    def setUp(self):
        self.hobbit = book("The Hobbit", "J. R. R. Tolkien", 1937)

    @override_settings(FINDER_MODEL="test-model")
    def test_search_then_suggest(self):
        gemini = ScriptedGemini(
            Response(
                text("Let me check."),
                tool_use("search_catalogue", "t1", title="The Hobbit", author="Tolkien"),
                tool_use("search_catalogue", "t2", title="Eragon", author="Paolini"),
            ),
            Response(tool_use("give_suggestions", "t3", suggestions=[
                suggestion("The Hobbit", "J. R. R. Tolkien", year=1937, book_id=self.hobbit.pk),
                suggestion("Eragon", "Christopher Paolini", year=2002),
            ])),
        )
        suggestions, usage = agent.find_books("A small hero, a dragon, a treasure", gemini)

        self.assertEqual([s["title"] for s in suggestions], ["The Hobbit", "Eragon"])
        self.assertEqual(suggestions[0]["book_id"], self.hobbit.pk)
        self.assertIsNone(suggestions[1]["book_id"])
        self.assertEqual(usage, {"input_tokens": 200, "output_tokens": 100, "lookups": 2})

        # The second request carried the catalogue's answers back to the AI.
        second = gemini.requests[1]
        self.assertEqual(second["model"], "test-model")
        self.assertEqual(second["contents"][1].role, "model")  # its own turn is kept
        answers = [part.function_response for part in second["contents"][-1].parts]
        self.assertEqual([a.id for a in answers], ["t1", "t2"])
        self.assertEqual(answers[0].response["books"][0]["book_id"], self.hobbit.pk)
        self.assertEqual(answers[1].response["books"], [])
        self.assertIn("A small hero", gemini.requests[0]["contents"][0].parts[0].text)
        # The SDK must not run the tools by itself.
        self.assertTrue(second["config"].automatic_function_calling.disable)

    def test_a_made_up_id_is_not_trusted(self):
        other = book("Dune", "Frank Herbert")
        gemini = ScriptedGemini(Response(tool_use("give_suggestions", "t1", suggestions=[
            suggestion("The Hobbit", "Tolkien", book_id=other.pk),  # wrong id: Dune's
            suggestion("Mystery", "Nobody", book_id=99999),           # no such book
        ])))
        suggestions, _ = agent.find_books("dragon", gemini)
        self.assertEqual(suggestions[0]["book_id"], self.hobbit.pk)  # found by title instead
        self.assertIsNone(suggestions[1]["book_id"])

    def test_cleans_up_the_list(self):
        many = [suggestion(f"Book {n}", "Someone") for n in range(14)]
        many.insert(1, suggestion("book 0", "someone"))  # a repeat
        many.insert(2, suggestion("", "No title"))
        many.insert(3, "not even a dict")
        gemini = ScriptedGemini(Response(tool_use("give_suggestions", "t1", suggestions=many)))
        suggestions, _ = agent.find_books("anything", gemini)
        self.assertEqual([s["title"] for s in suggestions], [f"Book {n}" for n in range(10)])

    def test_the_last_turn_must_answer(self):
        searching = [Response(tool_use("search_catalogue", f"t{n}", title="x"))
                     for n in range(agent.MAX_TURNS - 1)]
        answer = Response(tool_use("give_suggestions", "last", suggestions=[]))
        gemini = ScriptedGemini(*searching, answer)
        self.assertEqual(agent.find_books("anything", gemini)[0], [])
        first = gemini.requests[0]["config"].tool_config.function_calling_config
        last = gemini.requests[-1]["config"].tool_config.function_calling_config
        self.assertEqual((first.mode, first.allowed_function_names), ("ANY", None))
        self.assertEqual((last.mode, last.allowed_function_names), ("ANY", ["give_suggestions"]))

    def test_errors_become_friendly(self):
        with self.assertRaisesMessage(agent.FinderError, "couldn't reach"):
            agent.find_books("anything", ScriptedGemini(error=TimeoutError()))
        with self.assertRaisesMessage(agent.FinderError, "try again in a minute"):
            agent.find_books("anything", ScriptedGemini(error=RateLimited()))
        with self.assertRaisesMessage(agent.FinderError, "confused"):
            agent.find_books("anything", ScriptedGemini(Response(text("Hmm"))))


GOOD = ([suggestion("The Hobbit", "J. R. R. Tolkien", year=1937)],
        {"input_tokens": 900, "output_tokens": 300, "lookups": 3})


@override_settings(GEMINI_API_KEY="test-key", FINDER_PER_USER_PER_DAY=2, FINDER_PER_DAY=3)
class FinderPageTests(TestCase):
    def setUp(self):
        self.hobbit = book("The Hobbit", "J. R. R. Tolkien", 1937)
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.client.force_login(self.ana)
        self.url = reverse("find")

    def search(self, text="A hobbit goes on an adventure with dwarves", result=None):
        if result is None:  # what the agent returns after checking: with the USI id
            result = ([suggestion("The Hobbit", "J. R. R. Tolkien", year=1937,
                                  book_id=self.hobbit.pk)], GOOD[1])
        with mock.patch("finder.agent.find_books", return_value=result) as fake:
            response = self.client.post(self.url, {"description": text}, follow=True)
        return response, fake

    def test_search_and_see_the_results(self):
        response, fake = self.search()
        fake.assert_called_once_with("A hobbit goes on an adventure with dwarves")
        search = Search.objects.get()
        self.assertEqual((search.user, search.input_tokens, search.catalogue_lookups),
                         (self.ana, 900, 3))
        self.assertContains(response, "Open in USI")
        self.assertContains(response, reverse("book_detail", args=[self.hobbit.pk]))
        self.assertContains(self.client.get(self.url), "Your recent searches")

    def test_books_not_in_usi_link_to_open_library(self):
        response, _ = self.search(result=([suggestion("Eragon", "Christopher Paolini")], GOOD[1]))
        self.assertContains(response, "Not in USI yet")
        self.assertContains(response, "openlibrary.org/search?q=Eragon")

    def test_description_too_short(self):
        response, fake = self.search("dragon")
        fake.assert_not_called()
        self.assertFalse(Search.objects.exists())

    def test_daily_limits(self):
        self.search()
        self.search()
        response, fake = self.search()
        fake.assert_not_called()
        self.assertContains(response, "all the searches for today")
        dan = User.objects.create_user("dan", "test-pass-92")
        self.client.force_login(dan)
        self.search()
        response, fake = self.search()  # the whole site's limit of 3 is reached
        fake.assert_not_called()

    def test_a_failed_search_isnt_saved_or_counted(self):
        with mock.patch("finder.agent.find_books", side_effect=agent.FinderError("Try later.")):
            response = self.client.post(self.url, {"description": "A long enough description"})
        self.assertContains(response, "Try later.")
        self.assertFalse(Search.objects.exists())

    def test_searches_are_private(self):
        self.search()
        search = Search.objects.get()
        self.client.force_login(User.objects.create_user("dan", "test-pass-92"))
        self.assertEqual(self.client.get(reverse("search_result", args=[search.pk])).status_code, 404)
        self.assertNotContains(self.client.get(self.url), "A hobbit goes")

    def test_needs_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    @override_settings(GEMINI_API_KEY="")
    def test_without_a_key_it_searches_the_database(self):
        page = self.client.get(self.url)
        self.assertNotContains(page, "Gemini")
        self.assertContains(page, "titles, subjects and descriptions")
        response, fake = self.search()
        fake.assert_not_called()  # no AI
        search = Search.objects.get()
        self.assertEqual(search.method, "words")
        self.assertContains(response, "Books that match your words")
        self.assertContains(response, "The Hobbit")

    @override_settings(GEMINI_API_KEY="", FINDER_PER_USER_PER_DAY=1)
    def test_the_free_search_has_no_daily_limit(self):
        for _ in range(3):
            self.search()
        self.assertEqual(Search.objects.count(), 3)


class KeywordTests(TestCase):
    """The free search through USI's own books."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # the word list is cached; each test has its own books
        self.potter = Book.objects.create(
            title="Harry Potter and the Philosopher's Stone", popularity=50,
            subjects="Wizards, Magic, Schools, Boarding schools",
            description="Harry learns on his eleventh birthday that he is a wizard and goes "
                        "to Hogwarts, a school of magic in a castle.")
        self.potter.authors.add(Author.objects.create(name="J. K. Rowling"))
        self.earthsea = Book.objects.create(
            title="A Wizard of Earthsea", popularity=10, subjects="Wizards, Islands",
            description="A boy with a gift for magic is sent to an island school.")
        self.dune = Book.objects.create(
            title="Dune", popularity=90, subjects="Deserts, Politics",
            description="A noble family takes over a desert planet.")
        self.cats = Book.objects.create(
            title="Locations", popularity=99, description="A guide to locating anything.")

    def titles(self, text):
        from . import keywords
        return [s["title"] for s in keywords.find_books(text)[0]]

    def test_keywords(self):
        from .keywords import keywords
        self.assertEqual(
            keywords("A boy who finds out he is a WIZARD and goes to a school in a castle"),
            ["wizard", "school", "castle", "boy"])
        self.assertEqual(keywords("Wizards, stories and libraries"), ["library", "wizard"])
        self.assertEqual(keywords("the a of and"), [])

    def test_best_match_first(self):
        titles = self.titles("a boy wizard at a school in a castle")
        self.assertEqual(titles[:2], ["Harry Potter and the Philosopher's Stone",
                                      "A Wizard of Earthsea"])
        self.assertNotIn("Dune", titles)

    def test_rare_words_and_the_title_count_more(self):
        self.assertEqual(self.titles("desert")[0], "Dune")
        self.assertEqual(self.titles("island")[0], "A Wizard of Earthsea")

    def test_whole_words_only_at_the_start(self):
        # "cat" must not match "Locations" or "locating".
        self.assertEqual(self.titles("a cat"), [])

    def test_result_shape(self):
        from . import keywords
        first = keywords.find_books("wizard castle")[0][0]
        self.assertEqual(first, {
            "title": "Harry Potter and the Philosopher's Stone", "author": "J. K. Rowling",
            "year": None, "why": "Matches: wizard, castle", "book_id": self.potter.pk,
        })

    def test_nothing_found(self):
        self.assertEqual(self.titles("submarine volcano"), [])

    def test_typos_are_fixed(self):
        from . import keywords
        suggestions, changes = keywords.find_books("castle, boy, wizzard, magic")
        self.assertEqual(changes, {"wizzard": "wizard"})
        self.assertEqual(suggestions[0]["title"], "Harry Potter and the Philosopher's Stone")
        self.assertIn("wizard", suggestions[0]["why"])
        # Real words are left alone, even rare ones.
        self.assertEqual(keywords.fix_typos(["castle", "zzzzzz"]), (["castle", "zzzzzz"], {}))

    def test_a_word_in_the_title_can_beat_more_words_in_a_description(self):
        Book.objects.create(title="The Phantom Tollbooth", description=(
            "A bored boy drives through a magic tollbooth and visits a castle in the air."))
        Book.objects.create(title="Howl's Moving Castle", subjects="Magic, Wizards",
                            description="Sophie is cursed by a witch.")
        titles = self.titles("castle, boy, magic")
        self.assertLess(titles.index("Howl's Moving Castle"), titles.index("The Phantom Tollbooth"))

    def test_best_matches_arent_crowded_out_by_popular_books(self):
        from . import keywords
        for n in range(30):
            Book.objects.create(title=f"Popular {n}", popularity=1000 + n,
                                description="A story about a castle.")
        rare = Book.objects.create(title="Hidden gem", popularity=0,
                                   description="A wizard in a castle teaches a boy magic.")
        with mock.patch.object(keywords, "CANDIDATES", 5):
            titles = self.titles("wizard castle boy magic")
        self.assertIn(rare.title, titles)

    def test_the_page_says_what_it_fixed(self):
        user = User.objects.create_user("ana", "test-pass-91")
        self.client.force_login(user)
        with override_settings(GEMINI_API_KEY=""):
            response = self.client.post(reverse("find"), {"description": "a wizzard in a castle"},
                                        follow=True)
        self.assertContains(response, "Searched instead:")
        self.assertContains(response, "<strong>wizard</strong> for “wizzard”", html=False)

    def test_twenty_best_matches_most_popular_first(self):
        from . import keywords
        for n in range(25):
            Book.objects.create(title=f"Castle {n}", popularity=n, description="A castle.")
        Book.objects.create(title="Famous Castle", popularity=500, description="A castle by the sea.")
        Book.objects.create(title="Unrelated but famous", popularity=9999, description="A desert.")
        titles = self.titles("castle")
        self.assertEqual(len(titles), keywords.RESULTS)
        self.assertEqual(titles[0], "Famous Castle")
        self.assertNotIn("Unrelated but famous", titles)
        popularity = [Book.objects.get(title=t).popularity for t in titles]
        self.assertEqual(popularity, sorted(popularity, reverse=True))


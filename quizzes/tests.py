import random
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from books.models import Author, Book, UserBook

from .models import Flashcard, Generated, Question, QuizAttempt


def make_question(book, text="Who?", difficulty="easy", spoilers=False, author=None):
    return Question.objects.create(
        book=book, author=author, text=text, difficulty=difficulty, has_spoilers=spoilers,
        correct_answer="Right", wrong_answer_1="Wrong 1", wrong_answer_2="Wrong 2",
        wrong_answer_3="Wrong 3",
    )


class QuestionModelTests(TestCase):
    def test_shuffled_keeps_track_of_the_right_answer(self):
        question = make_question(Book.objects.create(title="Dune"))
        for seed in range(20):
            copy = question.shuffled(random.Random(seed))
            self.assertEqual(copy["options"][copy["correct"]], "Right")
            self.assertEqual(sorted(copy["options"]), ["Right", "Wrong 1", "Wrong 2", "Wrong 3"])


class QuizTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.dan = User.objects.create_user("dan", "test-pass-92")
        self.book = Book.objects.create(title="Dune")
        self.client.force_login(self.ana)

    def start(self, **data):
        form = {"difficulty": "easy", "length": 5, **data}
        return self.client.post(reverse("quiz_start", args=[self.book.pk]), form)

    def answer(self, attempt, picks):
        data = {f"q{n}": pick for n, pick in enumerate(picks)}
        return self.client.post(reverse("take_quiz", args=[attempt.pk]), data)

    def test_quiz_uses_the_chosen_level_and_length(self):
        for n in range(8):
            make_question(self.book, f"Easy {n}")
        make_question(self.book, "Hard one", difficulty="hard")
        self.start(length=5)
        attempt = QuizAttempt.objects.get()
        self.assertEqual(attempt.total, 5)
        self.assertTrue(all(q["text"].startswith("Easy") for q in attempt.questions))

    def test_small_bank_gives_every_question(self):
        make_question(self.book, "Only one")
        self.start(length=10)
        self.assertEqual(QuizAttempt.objects.get().total, 1)

    def test_spoilers_only_when_asked(self):
        make_question(self.book, "Safe")
        make_question(self.book, "Spoiler", spoilers=True)
        self.start(length=10)
        self.assertEqual([q["text"] for q in QuizAttempt.objects.get().questions], ["Safe"])
        self.start(length=10, spoilers="on")
        self.assertEqual(QuizAttempt.objects.first().total, 2)

    def test_empty_level_shows_a_message(self):
        response = self.start(difficulty="hard")
        self.assertContains(response, "no questions for that choice")
        self.assertFalse(QuizAttempt.objects.exists())

    def test_marking_and_results(self):
        for n in range(3):
            make_question(self.book, f"Q{n}")
        self.start()
        attempt = QuizAttempt.objects.get()
        right = [q["correct"] for q in attempt.questions]
        wrong = (right[1] + 1) % 4
        self.answer(attempt, [right[0], wrong])  # third one skipped
        attempt.refresh_from_db()
        self.assertEqual((attempt.score, attempt.answers), (1, [right[0], wrong, None]))
        response = self.client.get(reverse("take_quiz", args=[attempt.pk]))
        self.assertContains(response, "1/3")
        self.assertContains(response, "Skipped")

    def test_odd_answers_count_as_skipped(self):
        make_question(self.book)
        self.start()
        attempt = QuizAttempt.objects.get()
        self.answer(attempt, ["99"])
        attempt.refresh_from_db()
        self.assertEqual(attempt.answers, [None])

    def test_a_finished_quiz_cant_be_answered_again(self):
        make_question(self.book)
        self.start()
        attempt = QuizAttempt.objects.get()
        right = attempt.questions[0]["correct"]
        self.answer(attempt, [(right + 1) % 4])
        self.answer(attempt, [right])
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)

    def test_marking_survives_the_question_being_deleted(self):
        question = make_question(self.book)
        self.start()
        question.delete()
        attempt = QuizAttempt.objects.get()
        self.answer(attempt, [attempt.questions[0]["correct"]])
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 1)

    def test_other_peoples_quizzes_are_private(self):
        make_question(self.book)
        self.start()
        attempt = QuizAttempt.objects.get()
        self.client.force_login(self.dan)
        self.assertEqual(self.client.get(reverse("take_quiz", args=[attempt.pk])).status_code, 404)

    def test_flashcards(self):
        Flashcard.objects.create(book=self.book, front="App card", back="A")
        Flashcard.objects.create(book=self.book, front="Spoiler card", back="B", has_spoilers=True)
        Flashcard.objects.create(book=self.book, author=self.ana, front="My card", back="C")
        url = reverse("flashcards", args=[self.book.pk])
        response = self.client.get(url, {"which": "mine"})
        self.assertContains(response, "My card")
        self.assertNotContains(response, "App card")
        self.assertNotContains(self.client.get(url), "Spoiler card")
        self.assertContains(self.client.get(url, {"spoilers": "1"}), "Spoiler card")

    def test_spoilers_are_on_by_default_once_you_have_read_it(self):
        Flashcard.objects.create(book=self.book, front="Spoiler card", back="B", has_spoilers=True)
        UserBook.objects.create(user=self.ana, book=self.book, status="read")
        self.assertContains(self.client.get(reverse("flashcards", args=[self.book.pk])), "Spoiler card")

    def test_needs_login(self):
        self.client.logout()
        for name in ("quiz_start", "flashcards", "my_questions", "my_cards"):
            self.assertEqual(self.client.get(reverse(name, args=[self.book.pk])).status_code, 302)


class WritingQuestionsTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.book = Book.objects.create(title="Dune")
        self.client.force_login(self.ana)
        self.url = reverse("my_questions", args=[self.book.pk])

    def add(self, **changes):
        data = {
            "difficulty": "medium", "text": "Who rules Arrakis first?",
            "correct_answer": "The Harkonnens", "wrong_answer_1": "The Atreides",
            "wrong_answer_2": "The Fremen", "wrong_answer_3": "The Emperor", **changes,
        }
        return self.client.post(self.url, data)

    def test_anyone_can_write_and_it_is_private(self):
        self.add()
        question = Question.objects.get()
        self.assertEqual((question.author, question.source), (self.ana, "reader"))

    def test_answers_must_all_differ(self):
        UserBook.objects.create(user=self.ana, book=self.book, status="read")
        self.assertContains(self.add(wrong_answer_2=" the harkonnens "), "must all be different")
        self.assertFalse(Question.objects.exists())

    def test_edit_and_delete_only_your_own(self):
        dan = User.objects.create_user("dan", "test-pass-92")
        theirs = make_question(self.book, author=dan)
        mine = make_question(self.book, "Mine", author=self.ana)
        for name in ("edit_question", "delete_question"):
            self.assertEqual(self.client.post(reverse(name, args=[theirs.pk])).status_code, 404)
        self.client.post(reverse("delete_question", args=[mine.pk]))
        self.assertEqual(list(Question.objects.all()), [theirs])


class SampleQuestionsTests(TestCase):
    def test_loads_once_for_books_that_exist(self):
        book = Book.objects.create(title="The Hobbit")
        book.authors.add(Author.objects.create(name="J. R. R. Tolkien"))
        call_command("load_sample_questions", stdout=StringIO())
        count = book.questions.count()
        self.assertGreater(count, 3)
        call_command("load_sample_questions", stdout=StringIO())
        self.assertEqual(Question.objects.count(), count)


class PrivacyTests(TestCase):
    """Your own questions and cards are only ever shown to you."""

    def setUp(self):
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.dan = User.objects.create_user("dan", "test-pass-92")
        self.book = Book.objects.create(title="Dune")
        self.app = make_question(self.book, "App question")
        self.anas = make_question(self.book, "Ana's question", author=self.ana)
        self.dans = make_question(self.book, "Dan's question", author=self.dan)

    def texts(self, user, which):
        return sorted(q.text for q in Question.objects.visible_to(user, which))

    def test_visible_to(self):
        self.assertEqual(self.texts(self.ana, "app"), ["App question"])
        self.assertEqual(self.texts(self.ana, "mine"), ["Ana's question"])
        self.assertEqual(self.texts(self.ana, "both"), ["Ana's question", "App question"])
        self.assertNotIn("Dan's question", self.texts(self.ana, "nonsense"))

    def test_quizzes_never_use_someone_elses_questions(self):
        self.client.force_login(self.ana)
        for which in ("app", "mine", "both"):
            self.client.post(reverse("quiz_start", args=[self.book.pk]),
                             {"which": which, "difficulty": "easy", "length": 10})
        used = {q["text"] for attempt in QuizAttempt.objects.all() for q in attempt.questions}
        self.assertEqual(used, {"App question", "Ana's question"})

    def test_my_questions_page_shows_only_mine(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("my_questions", args=[self.book.pk]))
        self.assertContains(response, "Ana&#x27;s question")
        self.assertNotContains(response, "Dan&#x27;s question")

    def test_cards_are_private_too(self):
        Flashcard.objects.create(book=self.book, author=self.dan, front="Dan's card", back="x")
        self.client.force_login(self.ana)
        response = self.client.get(reverse("flashcards", args=[self.book.pk]))
        self.assertNotContains(response, "Dan&#x27;s card")
        card = Flashcard.objects.get()
        for name in ("edit_card", "delete_card"):
            self.assertEqual(self.client.post(reverse(name, args=[card.pk])).status_code, 404)

    def test_book_page_counts_only_the_apps_questions(self):
        self.client.force_login(self.ana)
        response = self.client.get(reverse("book_detail", args=[self.book.pk]))
        self.assertContains(response, "1 question so far")


def classic(title="Pride and Prejudice", author="Jane Austen", year=1813, popularity=100,
            subjects="Courtship, Sisters, England, Fiction, Social classes", description=""):
    book = Book.objects.create(title=title, first_published=year, popularity=popularity,
                               subjects=subjects, description=description)
    book.authors.add(Author.objects.get_or_create(name=author)[0])
    return book


AUSTEN = (
    "Mr Bennet has five daughters and no son. When the rich Bingley rents Netherfield, "
    "Mrs Bennet sees a husband for Jane. His friend Darcy seems proud to Elizabeth. "
    "Meanwhile the charming Wickham tells a sad story about Darcy. "
    "Later Lydia runs away, and the family is in danger of disgrace."
)


class BookDataTests(TestCase):
    """The simple questions, for books without hand-written ones."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.book = classic("Persuasion", "Jane Austen", 1817, description=(
            "Anne Elliot gave up the man she loved. Eight years later, he comes back."))
        classic("Emma", "Jane Austen", 1815, 90)
        for n, name in enumerate(["Charles Dickens", "Leo Tolstoy", "Mary Shelley",
                                  "George Orwell", "Homer"]):
            classic(f"Book {n}", name, 1850 + n * 20, 50 - n)

    def test_simple_questions_are_right(self):
        from .generate import make_questions
        questions, cards = make_questions(self.book, random.Random(1))
        self.assertEqual([q.correct_answer for q in questions], ["Jane Austen", "Emma", "The 1810s"])
        for q in questions:
            self.assertEqual(len({a.casefold() for a in [q.correct_answer, *q.wrong_answers]}), 4)
        self.assertEqual(len(cards), 3)

    def test_generated_once_and_shared(self):
        from .generate import ensure_book_data
        ensure_book_data(self.book)
        ensure_book_data(self.book)
        self.assertEqual(self.book.questions.count(), 3)
        self.assertEqual(Generated.objects.get().questions_added, 3)
        self.assertTrue(all(q.source == "data" and q.author is None for q in self.book.questions.all()))

    def test_a_new_version_replaces_only_the_automatic_ones(self):
        from . import generate
        book = classic("Dracula", "Bram Stoker", 1897)
        Generated.objects.create(book=book, version=1)
        old = make_question(book, "Which name is missing?")
        Question.objects.filter(pk=old.pk).update(source="data")
        mine = make_question(book, "Mine", author=User.objects.create_user("ana", "x-pass-1"))
        generate.ensure_book_data(book)
        self.assertEqual(Generated.objects.get(book=book).version, generate.VERSION)
        self.assertFalse(Question.objects.filter(pk=old.pk).exists())
        self.assertTrue(Question.objects.filter(pk=mine.pk).exists())
        self.assertGreaterEqual(book.questions.app().count(), 10)

    def test_a_bare_book_still_works(self):
        bare = Book.objects.create(title="Untitled")
        self.client.force_login(User.objects.create_user("ana", "test-pass-91"))
        response = self.client.get(reverse("quiz_start", args=[bare.pk]))
        self.assertContains(response, "We don't have questions about this story yet")

    def test_description_cleaning(self):
        from .generate import plain_description
        raw = "A **bold** [story](http://x.y) by *her*.\r\n\r\n----------\r\nContains: [1]: http://x"
        self.assertEqual(plain_description(raw), "A bold story by her .")


class CardTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.book = Book.objects.create(title="Dune")
        self.client.force_login(self.ana)

    def test_make_edit_delete_a_card(self):
        self.client.post(reverse("my_cards", args=[self.book.pk]),
                         {"front": "Planet?", "back": "Arrakis"})
        card = Flashcard.objects.get()
        self.assertEqual((card.author, card.source), (self.ana, "reader"))
        self.client.post(reverse("edit_card", args=[card.pk]), {"front": "Planet?", "back": "Dune"})
        card.refresh_from_db()
        self.assertEqual(card.back, "Dune")
        self.client.post(reverse("delete_card", args=[card.pk]))
        self.assertFalse(Flashcard.objects.exists())

    def test_turn_my_question_into_a_card_once(self):
        question = make_question(self.book, "Who?", author=self.ana)
        for _ in range(2):
            self.client.post(reverse("question_to_card", args=[question.pk]))
        card = Flashcard.objects.get()
        self.assertEqual((card.front, card.back, card.author), ("Who?", "Right", self.ana))

    def test_save_a_quiz_answer_as_a_card(self):
        make_question(self.book, "Who?", spoilers=True)
        self.client.post(reverse("quiz_start", args=[self.book.pk]),
                         {"difficulty": "easy", "length": 5, "spoilers": "on"})
        attempt = QuizAttempt.objects.get()
        self.client.post(reverse("take_quiz", args=[attempt.pk]), {"q0": "0"})
        page = self.client.get(reverse("take_quiz", args=[attempt.pk]))
        self.assertContains(page, "Save as a flashcard")
        self.client.post(reverse("save_answer_as_card", args=[attempt.pk, 0]))
        card = Flashcard.objects.get()
        self.assertEqual((card.front, card.back, card.has_spoilers), ("Who?", "Right", True))
        self.assertEqual(
            self.client.post(reverse("save_answer_as_card", args=[attempt.pk, 5])).status_code, 404)

    def test_cant_save_from_someone_elses_quiz(self):
        make_question(self.book)
        self.client.post(reverse("quiz_start", args=[self.book.pk]), {"difficulty": "easy", "length": 5})
        attempt = QuizAttempt.objects.get()
        self.client.post(reverse("take_quiz", args=[attempt.pk]), {"q0": "0"})
        self.client.force_login(User.objects.create_user("dan", "test-pass-92"))
        response = self.client.post(reverse("save_answer_as_card", args=[attempt.pk, 0]))
        self.assertEqual(response.status_code, 404)


class MixedLevelTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.client.force_login(self.ana)
        self.book = Book.objects.create(title="Dune")
        make_question(self.book, "Hard one", difficulty="hard")
        make_question(self.book, "Easy one", difficulty="easy")

    def test_mixed_uses_every_level_easy_first(self):
        self.client.post(reverse("quiz_start", args=[self.book.pk]), {"difficulty": "mixed", "length": 5})
        attempt = QuizAttempt.objects.get()
        self.assertEqual([q["text"] for q in attempt.questions], ["Easy one", "Hard one"])
        self.client.post(reverse("take_quiz", args=[attempt.pk]), {})
        self.assertContains(self.client.get(reverse("take_quiz", args=[attempt.pk])), "mixed questions")

    def test_mixed_is_chosen_and_counted(self):
        response = self.client.get(reverse("quiz_start", args=[self.book.pk]))
        self.assertContains(response, 'value="mixed" checked')
        self.assertEqual(response.context["counts"]["mixed"]["app"]["all"], 2)


class StoryQuestionTests(TestCase):
    def test_every_question_is_proper(self):
        from .sample_questions import questions_by_book
        for title, rows in questions_by_book().items():
            for (_, _, level, _spoilers, text, *answers, _explanation) in rows:
                self.assertEqual(len({a.casefold() for a in answers}), 4, text)
                self.assertTrue(all(answers), text)
                self.assertIn(level, ("easy", "medium", "hard"), text)
                self.assertTrue(text.endswith("?") and len(text) <= 300, text)
            texts = [row[4] for row in rows]
            self.assertEqual(len(texts), len(set(texts)), title)
            self.assertGreaterEqual(sum(not row[3] for row in rows), 10, title)

    def test_found_under_other_titles_but_not_other_authors(self):
        from .sample_questions import samples_for
        for title, author in [
            ("Harry Potter and the Sorcerer\u2019s Stone", "J.K. Rowling"), ("1984", "George Orwell"),
            ("Le petit prince", "Antoine de Saint-Exupery"),
            ("Frankenstein; or, The Modern Prometheus", "Mary Shelley"),
            ("The Art of War", "孙武 (Sun Tzu)"), ("Ikigai", "Héctor García"),
            ("The Subtle Art of Not Giving a F*ck", "Mark Manson"),
            ("Dracula: a mystery story", "Bram Stoker"), ("Jane Eyre", "Charlotte Bront\u00eb"),
        ]:
            self.assertGreaterEqual(len(samples_for(title, [author])), 10, title)
        self.assertEqual(samples_for("Twilight", ["Someone Else"]), [])

    def test_story_books_get_only_story_questions(self):
        from .generate import ensure_book_data
        book = classic("Twilight", "Stephenie Meyer", 2005)
        make_question(book, "Mine from the admin")
        ensure_book_data(book)
        self.assertTrue(book.questions.filter(text="Mine from the admin").exists())
        self.assertFalse(book.questions.filter(source="data").exists())
        self.assertGreaterEqual(book.questions.filter(source="sample").count(), 10)

    def test_quiz_gaps(self):
        classic("Twilight", "Stephenie Meyer", 2005)
        classic("Emma", "Jane Austen", 1815)
        out = StringIO()
        call_command("quiz_gaps", stdout=out)
        self.assertIn("Emma | Jane Austen", out.getvalue())
        self.assertNotIn("Twilight", out.getvalue())

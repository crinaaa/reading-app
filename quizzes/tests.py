import random
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from books.models import Author, Book, UserBook

from .models import Question, QuizAttempt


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
        self.assertContains(response, "no questions at this level")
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
        make_question(self.book, "Easy card")
        make_question(self.book, "Hard card", difficulty="hard")
        make_question(self.book, "Spoiler card", spoilers=True)
        url = reverse("flashcards", args=[self.book.pk])
        response = self.client.get(url, {"difficulty": "hard"})
        self.assertContains(response, "Hard card")
        self.assertNotContains(response, "Easy card")
        self.assertNotContains(self.client.get(url), "Spoiler card")
        self.assertContains(self.client.get(url, {"spoilers": "1"}), "Spoiler card")

    def test_spoilers_are_on_by_default_once_you_have_read_it(self):
        make_question(self.book, "Spoiler card", spoilers=True)
        UserBook.objects.create(user=self.ana, book=self.book, status="read")
        self.assertContains(self.client.get(reverse("flashcards", args=[self.book.pk])), "Spoiler card")

    def test_needs_login(self):
        self.client.logout()
        for name in ("quiz_start", "flashcards", "my_questions"):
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

    def test_only_readers_who_started_the_book(self):
        UserBook.objects.create(user=self.ana, book=self.book, status="want")
        self.assertEqual(self.add().status_code, 404)
        UserBook.objects.filter(user=self.ana).update(status="reading")
        self.add()
        self.assertEqual(Question.objects.get().author, self.ana)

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

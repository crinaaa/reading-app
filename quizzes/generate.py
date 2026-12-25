"""Gives every book its questions and flashcards the first time they're needed.

- Books in sample_questions.py and story_questions.py get their hand-written
  questions about the story, and nothing else.
- Every other book gets a few simple ones from what the database knows: who
  wrote it, another book by the same author, and when it came out.

Nothing here calls the internet.
"""

import random
import re
from datetime import date

from django.core.cache import cache
from django.db import IntegrityError, transaction

from books.models import Book

from .models import Flashcard, Generated, Question, Source
from .sample_questions import samples_for

# Raise this when the rules below change: books generated with an older
# version get their questions made again the next time someone opens them.
VERSION = 3

POOL_SIZE = 600  # how many popular books wrong answers are taken from
POOL_SECONDS = 60 * 60

SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z“\"])")


# ---------------------------------------------------------------- helpers

def plain_description(text):
    """The description as plain sentences: no links, Markdown or "source" notes."""
    text = re.split(r"\n\s*-{3,}|\(\[source\]|\bAlso contained in\b", text or "")[0]
    text = re.sub(r"<[^>]+>", " ", text)                     # HTML tags
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)     # [words](link) -> words
    text = re.sub(r"\[([^\]]*)\]\[\d*\]", r"\1", text)       # [words][1] -> words
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[*_#>`]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences_of(text):
    return [s.strip() for s in SENTENCE_END.split(plain_description(text)) if s.strip()]


def different(options, avoid):
    """options without any that match something in avoid, ignoring case and repeats."""
    seen = {a.casefold() for a in avoid}
    result = []
    for option in options:
        key = option.casefold()
        if key not in seen:
            seen.add(key)
            result.append(option)
    return result


def popular_pool():
    """Authors and titles of popular books, kept in memory for an hour.

    One database query per hour instead of several per book.
    """
    def build():
        books = (
            Book.objects.order_by("-popularity", "id").prefetch_related("authors")
            .only("id", "title", "first_published")[:POOL_SIZE]
        )
        authors, titles = {}, []
        for book in books:
            names = [author.name for author in book.authors.all()]
            for name in names:
                # (name, year of one of their books), so wrong answers can come
                # from the same era as the right one.
                authors.setdefault(name.casefold(), (name, book.first_published))
            titles.append((book.title, [n.casefold() for n in names]))
        return {
            "authors": list(authors.values()),
            "titles": titles,
        }

    return cache.get_or_set("quiz-popular-pool", build, POOL_SECONDS)


# ---------------------------------------------------------------- questions

def question(book, difficulty, text, right, wrong, explanation=""):
    return Question(
        book=book, author=None, source=Source.BOOK_DATA, difficulty=difficulty,
        text=text[:300], correct_answer=right[:200],
        wrong_answer_1=wrong[0][:200], wrong_answer_2=wrong[1][:200],
        wrong_answer_3=wrong[2][:200], explanation=explanation,
    )


def card(book, front, back):
    return Flashcard(
        book=book, author=None, source=Source.BOOK_DATA, front=front[:300], back=back[:600]
    )


def same_era_first(authors, year, rng):
    """Author names in random order, those writing within 60 years of year first.

    A 1925 novel with a 2005 author among the answers would be too easy.
    """
    close, far = [], []
    for name, their_year in authors:
        near = year and their_year and abs(their_year - year) <= 60
        (close if near else far).append(name)
    rng.shuffle(close)
    rng.shuffle(far)
    return close + far


def who_wrote(book, names, pool, rng):
    wrong = different(same_era_first(pool["authors"], book.first_published, rng), names)
    if not names or len(wrong) < 3:
        return None
    return question(
        book, Question.Difficulty.EASY, f"Who wrote “{book.title}”?",
        names[0], wrong[:3], f"“{book.title}” is by {book.author_names}.",
    )


def other_book_by(book, names, pool, rng):
    """Which of these is also by the same author? Only if we know another of their books."""
    if not names:
        return None
    other = (
        Book.objects.filter(authors__name=names[0]).exclude(pk=book.pk)
        .exclude(title__iexact=book.title).order_by("-popularity", "id")
        .values_list("title", flat=True).first()
    )
    if not other:
        return None
    author = names[0].casefold()
    candidates = [title for title, by in pool["titles"] if author not in by]
    wrong = different(rng.sample(candidates, min(30, len(candidates))), [other, book.title])
    if len(wrong) < 3:
        return None
    return question(
        book, Question.Difficulty.EASY,
        f"Which of these books is also by {names[0]}, the author of “{book.title}”?",
        other, wrong[:3], f"{names[0]} also wrote “{other}”.",
    )


def decade(book, rng):
    year = book.first_published
    if not year or year < 1000:
        return None
    this = year // 10 * 10
    latest = date.today().year // 10 * 10
    choices = [d for d in range(this - 50, min(this + 60, latest + 10), 10) if d != this and d > 0]
    if len(choices) < 3:
        return None
    wrong = sorted(rng.sample(choices, 3))
    return question(
        book, Question.Difficulty.MEDIUM, f"In which decade was “{book.title}” first published?",
        f"The {this}s", [f"The {d}s" for d in wrong], f"It first came out in {year}.",
    )


def about_the_story(book, names):
    """The hand-written questions, and a flashcard for each."""
    questions, cards = [], []
    for level, spoilers, text, right, wrong, explanation in samples_for(book.title, names):
        questions.append(Question(
            book=book, author=None, source=Source.SAMPLE, difficulty=level, text=text,
            correct_answer=right, wrong_answer_1=wrong[0], wrong_answer_2=wrong[1],
            wrong_answer_3=wrong[2], explanation=explanation, has_spoilers=spoilers,
        ))
        cards.append(Flashcard(
            book=book, author=None, source=Source.SAMPLE, front=text,
            back=f"{right}. {explanation}" if explanation else right, has_spoilers=spoilers,
        ))
    return questions, cards


def make_questions(book, rng=None):
    """Unsaved questions and flashcards for one book. Saving is up to the caller."""
    names = [author.name for author in book.authors.all()]
    questions, cards = about_the_story(book, names)
    if questions:
        return questions, cards

    rng = rng or random.Random()
    pool = popular_pool()
    made = [who_wrote(book, names, pool, rng), other_book_by(book, names, pool, rng), decade(book, rng)]
    questions = [question for question in made if question]
    if names:
        cards.append(card(book, f"Who wrote “{book.title}”?", book.author_names))
    if book.first_published:
        cards.append(card(book, f"When was “{book.title}” first published?", str(book.first_published)))
    opening = " ".join(sentences_of(book.description)[:2])
    if len(opening) >= 40:
        cards.append(card(book, f"What is “{book.title}” about?", opening))
    return questions, cards


# ---------------------------------------------------------------- saving

def ensure_book_data(book):
    """Make sure the book has the app's questions and cards. Cheap once done.

    Called when someone opens a quiz or flashcards page. The first visit makes
    and saves them; later visits only check one row.
    """
    marker = Generated.objects.filter(book=book).first()
    if marker and marker.version >= VERSION:
        return marker

    questions, cards = make_questions(book)
    try:
        with transaction.atomic():
            if marker:
                marker.version = VERSION
            else:
                # One row per book: a second, simultaneous visit stops here.
                marker = Generated(book=book, version=VERSION)
            marker.save()  # first, so a second visit stops before adding anything
            # Replace only what an older version made from the book's details.
            # Everything else stays: readers' own, and any added in the admin.
            book.questions.filter(source=Source.BOOK_DATA).delete()
            book.flashcards.filter(source=Source.BOOK_DATA).delete()
            have = set(book.questions.app().values_list("text", flat=True))
            questions = [q for q in questions if q.text not in have]
            have = set(book.flashcards.app().values_list("front", flat=True))
            cards = [c for c in cards if c.front not in have]
            marker.questions_added, marker.cards_added = len(questions), len(cards)
            marker.save()
            Question.objects.bulk_create(questions)
            Flashcard.objects.bulk_create(cards)
    except IntegrityError:
        # Someone else generated them at the same moment. Theirs are kept.
        marker = Generated.objects.get(book=book)
    return marker

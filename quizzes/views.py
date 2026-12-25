import random

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from books.models import Book, UserBook

from .forms import FlashcardForm, QuestionForm, QuizSetupForm
from .generate import ensure_book_data
from .models import Flashcard, Question, QuizAttempt, Source, Which

Difficulty = Question.Difficulty
LEVEL_INFO = {
    QuizAttempt.MIXED: "A bit of everything",
    Difficulty.EASY: "The main story",
    Difficulty.MEDIUM: "Characters and events",
    Difficulty.HARD: "Small details",
}


def questions_for(book, user, which=Which.BOTH, difficulty=None, spoilers=False):
    """The questions this reader may use: the app's, their own, or both."""
    questions = book.questions.visible_to(user, which)
    if difficulty and difficulty != QuizAttempt.MIXED:
        questions = questions.filter(difficulty=difficulty)
    if not spoilers:
        questions = questions.filter(has_spoilers=False)
    return questions


def finished_reading(user, book):
    """Spoilers are switched on by default only for books you've finished."""
    return UserBook.objects.filter(user=user, book=book, status=UserBook.Status.READ).exists()


def level_counts(book, user):
    """Question counts for every choice on the start page, from one GROUP BY query.

    {"easy": {"app": {"all": 5, "safe": 4}, "mine": {...}, "both": {...}}, ...}
    "safe" counts only questions without spoilers. The page's script picks the
    right number when the reader changes their choices.
    """
    rows = (
        book.questions.visible_to(user).values("difficulty", "has_spoilers")
        .annotate(app=Count("id", filter=Q(author__isnull=True)),
                  mine=Count("id", filter=Q(author=user)))
    )
    counts = {
        level: {which: {"all": 0, "safe": 0} for which in Which.values}
        for level, _ in QuizAttempt.LEVELS
    }
    for row in rows:
        for which, n in ((Which.APP, row["app"]), (Which.MINE, row["mine"]),
                         (Which.BOTH, row["app"] + row["mine"])):
            for level in (row["difficulty"], QuizAttempt.MIXED):
                counts[level][which]["all"] += n
                if not row["has_spoilers"]:
                    counts[level][which]["safe"] += n
    return counts


@login_required
def quiz_start(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    ensure_book_data(book)  # the first visit writes the app's questions for this book
    initial_spoilers = finished_reading(request.user, book)
    form = QuizSetupForm(
        request.POST or None,
        initial={"which": Which.BOTH, "difficulty": QuizAttempt.MIXED, "length": 5,
                 "spoilers": initial_spoilers},
    )

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        pool = list(questions_for(book, request.user, data["which"], data["difficulty"],
                                  data["spoilers"]))
        if not pool:
            messages.error(request, "There are no questions for that choice yet. "
                                    "Try another level, or write your own.")
        else:
            # random.sample picks without repeats; fewer questions if the bank is small.
            chosen = random.sample(pool, min(data["length"], len(pool)))
            chosen.sort(key=lambda question: Difficulty.values.index(question.difficulty))
            attempt = QuizAttempt.objects.create(
                user=request.user, book=book, difficulty=data["difficulty"],
                questions=[question.shuffled() for question in chosen],
            )
            return redirect("take_quiz", attempt_id=attempt.pk)

    counts = level_counts(book, request.user)
    which = form["which"].value() or Which.BOTH
    spoilers = form.data.get("spoilers") == "on" if form.is_bound else initial_spoilers
    best = (
        request.user.quiz_attempts.filter(book=book, finished_at__isnull=False)
        .order_by("-score", "-finished_at").first()
    )
    return render(request, "quizzes/start.html", {
        "book": book,
        "form": form,
        "levels": [
            {"code": code, "label": label, "about": LEVEL_INFO[code],
             "count": counts[code].get(which, counts[code][Which.BOTH])["all" if spoilers else "safe"]}
            for code, label in QuizAttempt.LEVELS
        ],
        "counts": counts,
        "best": best,
        "has_story": book.questions.filter(source=Source.SAMPLE).exists(),
    })


@login_required
def take_quiz(request, attempt_id):
    # Through request.user, so nobody can see or answer someone else's quiz.
    attempt = get_object_or_404(request.user.quiz_attempts.select_related("book"), pk=attempt_id)
    if attempt.finished:
        return render(request, "quizzes/results.html", {
            "attempt": attempt,
            "book": attempt.book,
            "review": attempt.review(),
            "percent": round(100 * attempt.score / attempt.total),
        })

    if request.method == "POST":
        chosen = []
        for number, question in enumerate(attempt.questions):
            try:
                answer = int(request.POST.get(f"q{number}", ""))
            except ValueError:
                answer = None
            chosen.append(answer if answer in range(len(question["options"])) else None)
        attempt.mark(chosen)
        attempt.finished_at = timezone.now()
        attempt.save()
        return redirect("take_quiz", attempt_id=attempt.pk)

    return render(request, "quizzes/take.html", {"attempt": attempt, "book": attempt.book})


# ---------------------------------------------------------------- flashcards

@login_required
def flashcards(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    ensure_book_data(book)
    which = request.GET.get("which")
    if which not in Which.values:
        which = Which.BOTH
    if "spoilers" in request.GET:
        spoilers = request.GET["spoilers"] == "1"
    else:
        spoilers = finished_reading(request.user, book)
    cards = book.flashcards.visible_to(request.user, which)
    if not spoilers:
        cards = cards.filter(has_spoilers=False)
    cards = list(cards)
    random.shuffle(cards)
    return render(request, "quizzes/flashcards.html", {
        "book": book,
        "cards": cards,
        "which": which,
        "spoilers": spoilers,
        "choices": Which.choices,
    })


def copy_to_cards(user, book, front, back, spoilers):
    """Save a private card, unless the reader already has one with that front."""
    if user.flashcards.filter(book=book, front=front[:300]).exists():
        return False
    Flashcard.objects.create(
        book=book, author=user, front=front[:300], back=back[:600], has_spoilers=spoilers
    )
    return True


@login_required
def my_cards(request, book_id):
    """Write a flashcard, and see the ones you've made for this book. Only you see them."""
    book = get_object_or_404(Book, pk=book_id)
    form = FlashcardForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        card = form.save(commit=False)
        card.book, card.author = book, request.user
        card.save()
        messages.success(request, "Flashcard added.")
        return redirect("my_cards", book_id=book.pk)
    return render(request, "quizzes/my_cards.html", {
        "book": book,
        "form": form,
        "mine": request.user.flashcards.filter(book=book),
    })


@login_required
def edit_card(request, card_id):
    card = get_object_or_404(request.user.flashcards.select_related("book"), pk=card_id)
    form = FlashcardForm(request.POST or None, instance=card)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Flashcard updated.")
        return redirect("my_cards", book_id=card.book_id)
    return render(request, "quizzes/edit_card.html", {"form": form, "card": card})


@login_required
@require_POST
def delete_card(request, card_id):
    card = get_object_or_404(request.user.flashcards, pk=card_id)
    card.delete()
    messages.success(request, "Flashcard deleted.")
    return redirect("my_cards", book_id=card.book_id)


@login_required
@require_POST
def question_to_card(request, question_id):
    """Turn one of your own questions into a flashcard."""
    question = get_object_or_404(request.user.questions, pk=question_id)
    back = question.correct_answer
    if question.explanation:
        back += f". {question.explanation}"
    if copy_to_cards(request.user, question.book, question.text, back, question.has_spoilers):
        messages.success(request, "Added to your flashcards.")
    else:
        messages.info(request, "That one is already in your flashcards.")
    return redirect("my_questions", book_id=question.book_id)


@login_required
@require_POST
def save_answer_as_card(request, attempt_id, number):
    """From a quiz's results: keep a question you got wrong as a flashcard."""
    attempt = get_object_or_404(request.user.quiz_attempts, pk=attempt_id)
    if not attempt.finished or not 0 <= number < attempt.total:
        raise Http404("No such question in this quiz.")
    item = attempt.questions[number]
    back = item["options"][item["correct"]]
    if item.get("explanation"):
        back += f". {item['explanation']}"
    if copy_to_cards(request.user, attempt.book, item["text"], back, item.get("spoilers", False)):
        messages.success(request, "Added to your flashcards.")
    else:
        messages.info(request, "That one is already in your flashcards.")
    return redirect("take_quiz", attempt_id=attempt.pk)


# ---------------------------------------------------------------- your own questions

@login_required
def my_questions(request, book_id):
    """Write a question, and see the ones you've written for this book. Only you see them."""
    book = get_object_or_404(Book, pk=book_id)
    form = QuestionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        question = form.save(commit=False)
        question.book, question.author = book, request.user
        question.save()
        messages.success(request, "Question added.")
        return redirect("my_questions", book_id=book.pk)
    return render(request, "quizzes/my_questions.html", {
        "book": book,
        "form": form,
        "mine": request.user.questions.filter(book=book),
    })


@login_required
def edit_question(request, question_id):
    question = get_object_or_404(request.user.questions.select_related("book"), pk=question_id)
    form = QuestionForm(request.POST or None, instance=question)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Question updated.")
        return redirect("my_questions", book_id=question.book_id)
    return render(request, "quizzes/edit_question.html", {"form": form, "question": question})


@login_required
@require_POST
def delete_question(request, question_id):
    question = get_object_or_404(request.user.questions, pk=question_id)
    question.delete()
    messages.success(request, "Question deleted.")
    return redirect("my_questions", book_id=question.book_id)

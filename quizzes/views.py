import random

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from books.models import Book, UserBook

from .forms import QuestionForm, QuizSetupForm
from .models import Question, QuizAttempt

Difficulty = Question.Difficulty
LEVEL_INFO = {
    Difficulty.EASY: "The main story",
    Difficulty.MEDIUM: "Characters and events",
    Difficulty.HARD: "Details and themes",
}


def questions_for(book, difficulty=None, spoilers=False):
    questions = book.questions.all()
    if difficulty:
        questions = questions.filter(difficulty=difficulty)
    if not spoilers:
        questions = questions.filter(has_spoilers=False)
    return questions


def finished_reading(user, book):
    """Spoilers are switched on by default only for books you've finished."""
    return UserBook.objects.filter(user=user, book=book, status=UserBook.Status.READ).exists()


def counts_by_difficulty(book, spoilers):
    """{"easy": 4, "medium": 0, ...}: one GROUP BY query."""
    rows = questions_for(book, spoilers=spoilers).values("difficulty").annotate(n=Count("id"))
    found = {row["difficulty"]: row["n"] for row in rows}
    return {code: found.get(code, 0) for code in Difficulty.values}


@login_required
def quiz_start(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    initial_spoilers = finished_reading(request.user, book)
    form = QuizSetupForm(
        request.POST or None,
        initial={"difficulty": Difficulty.EASY, "length": 5, "spoilers": initial_spoilers},
    )

    if request.method == "POST" and form.is_valid():
        difficulty = form.cleaned_data["difficulty"]
        pool = list(questions_for(book, difficulty, form.cleaned_data["spoilers"]))
        if not pool:
            messages.error(request, "There are no questions at this level yet. Try another, or add one.")
        else:
            # random.sample picks without repeats; fewer questions if the bank is small.
            chosen = random.sample(pool, min(form.cleaned_data["length"], len(pool)))
            attempt = QuizAttempt.objects.create(
                user=request.user, book=book, difficulty=difficulty,
                questions=[question.shuffled() for question in chosen],
            )
            return redirect("take_quiz", attempt_id=attempt.pk)

    spoilers = form.data.get("spoilers") == "on" if form.is_bound else initial_spoilers
    counts = counts_by_difficulty(book, spoilers)
    best = (
        request.user.quiz_attempts.filter(book=book, finished_at__isnull=False)
        .order_by("-score", "-finished_at").first()
    )
    return render(request, "quizzes/start.html", {
        "book": book,
        "form": form,
        "levels": [
            {"code": code, "label": label, "count": counts[code], "about": LEVEL_INFO[code]}
            for code, label in Difficulty.choices
        ],
        "best": best,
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


@login_required
def flashcards(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    difficulty = request.GET.get("difficulty")
    if difficulty not in Difficulty.values:
        difficulty = None  # all levels
    if "spoilers" in request.GET:
        spoilers = request.GET["spoilers"] == "1"
    else:
        spoilers = finished_reading(request.user, book)
    cards = list(questions_for(book, difficulty, spoilers))
    random.shuffle(cards)
    return render(request, "quizzes/flashcards.html", {
        "book": book,
        "cards": cards,
        "difficulty": difficulty,
        "spoilers": spoilers,
        "difficulties": Difficulty.choices,
    })


def can_write_questions(user, book):
    """Only readers who have started the book. "Want to read" doesn't count."""
    return (
        UserBook.objects.filter(user=user, book=book)
        .exclude(status=UserBook.Status.WANT).exists()
    )


@login_required
def my_questions(request, book_id):
    """Write a question, and see the ones you've written for this book."""
    book = get_object_or_404(Book, pk=book_id)
    allowed = can_write_questions(request.user, book)
    form = QuestionForm(request.POST or None)

    if request.method == "POST":
        if not allowed:
            raise Http404("Start reading this book before writing questions about it.")
        if form.is_valid():
            question = form.save(commit=False)
            question.book, question.author = book, request.user
            question.save()
            messages.success(request, "Question added. Thank you!")
            return redirect("my_questions", book_id=book.pk)

    return render(request, "quizzes/my_questions.html", {
        "book": book,
        "form": form,
        "allowed": allowed,
        "mine": book.questions.filter(author=request.user),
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

"""Deletes accounts together with everything they made."""

from django.db import transaction

from quizzes.models import Question

from .models import User


@transaction.atomic
def delete_accounts(ids):
    """Shelves, reviews, diary, quizzes, cards and friendships go by themselves
    (on_delete=CASCADE). Questions don't: the database would only empty their
    author field, and they are private."""
    Question.objects.filter(author__in=ids).delete()
    User.objects.filter(pk__in=ids).delete()

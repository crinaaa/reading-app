from django.conf import settings
from django.db import models
from django.db.models import F, Q

from accounts.models import User


class Friendship(models.Model):
    """A friend request. It becomes a friendship when accepted_at is filled in."""

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="requests_sent"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="requests_received"
    )
    # Both ids, smallest first, such as "3-17". Because it is unique, two people
    # can never have two rows, even if both send a request at the same moment.
    pair = models.CharField(max_length=50, unique=True, editable=False)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(requester=F("receiver")), name="no_friendship_with_yourself"
            ),
        ]

    def __str__(self):
        return f"{self.requester} and {self.receiver}"

    def save(self, *args, **kwargs):
        self.pair = self.pair_of(self.requester, self.receiver)
        super().save(*args, **kwargs)

    @staticmethod
    def pair_of(user, other):
        low, high = sorted([user.pk, other.pk])
        return f"{low}-{high}"


def friends_of(user):
    """Everyone who is friends with this user, whoever sent the request."""
    accepted = Friendship.objects.filter(accepted_at__isnull=False)
    return User.objects.filter(
        Q(pk__in=accepted.filter(requester=user).values("receiver_id"))
        | Q(pk__in=accepted.filter(receiver=user).values("requester_id"))
    ).order_by("username")

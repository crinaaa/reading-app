from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def default_timezone():
    return settings.TIME_ZONE


class ReaderManager(UserManager):
    """Django's own manager expects an email address. Ours never asks for one."""

    def _create_user(self, username, password, **extra_fields):
        if not username:
            raise ValueError("A username is required.")
        user = self.model(username=self.model.normalize_username(username), **extra_fields)
        user.set_password(password)  # stores a hash, never the password itself
        user.save(using=self._db)
        return user

    def create_user(self, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(username, password, **extra_fields)

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(username, password, **extra_fields)


class User(AbstractUser):
    """A reader.

    AbstractUser already has username, a hashed password and more. We store
    no email address at all: less personal data to look after.
    """

    email = None  # removes the field that AbstractUser would add
    REQUIRED_FIELDS = []  # createsuperuser asks only for a username and password
    objects = ReaderManager()

    # Decides when a new day starts, which matters for streaks.
    timezone = models.CharField("time zone", max_length=64, default=default_timezone)
    daily_goal = models.PositiveIntegerField(
        "daily goal", default=10, validators=[MinValueValidator(1), MaxValueValidator(2000)]
    )
    share_library = models.BooleanField("friends can see my library", default=True)
    # A temporary guest made by the "Try the demo" button. See demo/guests.py.
    is_demo = models.BooleanField("demo guest", default=False)


class LoginFailure(models.Model):
    """One wrong password. Counts for 15 minutes; see throttle.py."""

    key = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["key", "created_at"], name="login_failure_key")]

    def __str__(self):
        return f"{self.key[:8]} at {self.created_at}"

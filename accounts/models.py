from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def default_timezone():
    return settings.TIME_ZONE


class User(AbstractUser):
    """A reader.

    AbstractUser already has username, a hashed password and more. We only
    make email required and unique, so passwords can be reset later.
    """

    email = models.EmailField(unique=True)
    # Decides when a new day starts, which matters for streaks.
    timezone = models.CharField("time zone", max_length=64, default=default_timezone)
    daily_goal = models.PositiveIntegerField(
        "daily goal", default=10, validators=[MinValueValidator(1), MaxValueValidator(2000)]
    )
    share_library = models.BooleanField("friends can see my library", default=True)

    def save(self, *args, **kwargs):
        # Ana@x.com and ana@x.com must count as the same address.
        self.email = self.email.lower()
        super().save(*args, **kwargs)

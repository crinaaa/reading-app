from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """A reader.

    AbstractUser already has username, a hashed password and more. We only
    make email required and unique, so passwords can be reset later.
    """

    email = models.EmailField(unique=True)

    def save(self, *args, **kwargs):
        # Ana@x.com and ana@x.com must count as the same address.
        self.email = self.email.lower()
        super().save(*args, **kwargs)

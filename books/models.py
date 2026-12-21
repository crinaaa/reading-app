"""Each class here becomes a table, and each field becomes a column."""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Author(models.Model):
    name = models.CharField(max_length=200, db_index=True)
    openlibrary_key = models.CharField(max_length=50, unique=True, null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=300, db_index=True)
    # Many-to-many: Django creates the books_book_authors join table for us.
    authors = models.ManyToManyField(Author, related_name="books")
    first_published = models.SmallIntegerField(null=True, blank=True)
    description = models.TextField(blank=True)

    # Filled in by the import_openlibrary command.
    openlibrary_key = models.CharField(max_length=50, unique=True, null=True, blank=True)
    subjects = models.TextField(blank=True)
    cover_id = models.BigIntegerField(null=True, blank=True)
    # How many Open Library readers rated or shelved it. Used for sorting.
    popularity = models.PositiveIntegerField(default=0, db_index=True)

    class Meta:
        ordering = ["title", "id"]

    def __str__(self):
        return self.title

    @property
    def author_names(self):
        return ", ".join(author.name for author in self.authors.all())

    @property
    def cover_url(self):
        # default=false: answer "not found" instead of sending a blank image.
        if self.cover_id:
            return f"https://covers.openlibrary.org/b/id/{self.cover_id}-L.jpg?default=false"
        return ""

    @property
    def cover_style(self):
        """A number from 0 to 5 that picks a cover colour in the CSS."""
        return self.pk % 6


class UserBook(models.Model):
    """One book on one reader's shelf."""

    class Status(models.TextChoices):
        # code stored in the database, text shown to people
        READING = "reading", "Currently reading"
        WANT = "want", "Want to read"
        READ = "read", "Read"
        DNF = "dnf", "Did not finish"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shelf"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="shelved_by")
    status = models.CharField(max_length=10, choices=Status.choices)

    current_page = models.PositiveIntegerField(default=0)
    # Page counts differ between editions, so each reader enters their own.
    total_pages = models.PositiveIntegerField(null=True, blank=True)

    started_on = models.DateField(null=True, blank=True)
    finished_on = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            # The database itself refuses to shelve the same book twice.
            models.UniqueConstraint(fields=["user", "book"], name="one_shelf_per_user_and_book"),
        ]

    def __str__(self):
        return f"{self.user} - {self.book} ({self.get_status_display()})"

    def move_to(self, new_status):
        """Change shelf and keep the dates sensible. Does not save."""
        if new_status == self.status:
            return
        today = timezone.localdate()
        if new_status == self.Status.READING and self.started_on is None:
            self.started_on = today
        self.finished_on = today if new_status == self.Status.READ else None
        self.status = new_status

    @property
    def percent(self):
        """Reading progress from 0 to 100, or None if we can't know it."""
        if self.status == self.Status.READ:
            return 100
        if not self.total_pages:
            return None
        return min(100, self.current_page * 100 // self.total_pages)

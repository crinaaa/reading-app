"""Each class here becomes a table, and each field becomes a column."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from .sections import Section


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
    cover_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    # How many Open Library readers rated or shelved it. Used for sorting.
    popularity = models.PositiveIntegerField(default=0, db_index=True)

    class Meta:
        ordering = ["title", "id"]

    def __str__(self):
        return self.title

    @property
    def author_names(self):
        return ", ".join(author.name for author in self.authors.all())

    def rating_summary(self):
        """Average stars and number of readers who rated the book.

        A reader can review a book many times, for example after reading it
        again. Only their newest rating counts, so nobody counts twice.
        Demo guests don't count.
        """
        # Oldest first: in a dictionary, a later rating replaces an earlier one.
        newest = dict(
            self.reviews.filter(rating__isnull=False, user__is_demo=False).order_by("created_at", "id")
            .values_list("user_id", "rating")
        )
        count = len(newest)
        average = sum(newest.values()) / count / Review.PARTS_PER_STAR if count else None
        return {"average": average, "count": count}

    def cover_address(self, size):
        """Our own address for the cover. See books/covers.py."""
        return reverse("cover", args=[self.cover_id, size]) if self.cover_id else ""

    @property
    def cover_url(self):
        return self.cover_address("M")  # for small covers in grids and shelves

    @property
    def cover_url_large(self):
        return self.cover_address("L")  # for the book page

    @property
    def cover_style(self):
        """A number from 0 to 5 that picks a cover colour in the CSS."""
        return self.pk % 6


class BookSearch(models.Model):
    """A slim copy of each book's title and authors, just for the search box.

    Searching for a word anywhere in a title (LIKE '%word%') can't use an index,
    so the database reads every row. In books_book each row also holds the long
    description, which makes that slow. This table holds only what the search
    needs, so reading all of it is quick. Kept up to date by books/search.py.
    """

    book = models.OneToOneField(
        Book, on_delete=models.CASCADE, primary_key=True, related_name="search_row"
    )
    # "the hobbit | j. r. r. tolkien", in lowercase.
    text = models.CharField(max_length=600)
    popularity = models.PositiveIntegerField(default=0)
    # Worked out from the book's subjects; empty if none fits. See books/sections.py.
    section = models.CharField(max_length=12, choices=Section.choices, blank=True, default="")

    class Meta:
        # Lets the database jump straight to one section, already in order.
        indexes = [models.Index(fields=["section", "-popularity", "book"], name="search_by_section")]

    def __str__(self):
        return self.text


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

    def move_forward(self, pages):
        """Move the bookmark, but never past the last page. Does not save."""
        self.current_page += pages
        if self.total_pages:
            self.current_page = min(self.current_page, self.total_pages)

    @property
    def can_review(self):
        return self.status in (self.Status.READ, self.Status.DNF)

    @property
    def percent(self):
        """Reading progress from 0 to 100, or None if we can't know it."""
        if self.status == self.Status.READ:
            return 100
        if not self.total_pages:
            return None
        return min(100, self.current_page * 100 // self.total_pages)


class ReviewQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Everyone's reviews, but a demo guest's only to that guest."""
        return self.filter(Q(user__is_demo=False) | Q(user_id=user.pk))


class Review(models.Model):
    """One reader's opinion of a book. Everyone can see it.

    There can be several for the same book, one for each time they read it.
    """

    PARTS_PER_STAR = 4

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews")
    # Counted in quarter stars, 1 to 20, so 4.25 stars is 17. Whole numbers
    # avoid rounding problems. Empty means "no rating".
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    text = models.TextField(blank=True)
    has_spoilers = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ReviewQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__isnull=True) | Q(rating__gte=1, rating__lte=20),
                name="rating_from_1_to_20",
            ),
        ]

    def __str__(self):
        return f"{self.user} on {self.book}"

    @property
    def stars(self):
        return self.rating / self.PARTS_PER_STAR if self.rating else None

"""Import popular books from the Open Library data dumps.

    python manage.py import_openlibrary C:\\path\\to\\downloads --quick
    python manage.py import_openlibrary C:\\path\\to\\downloads

The works file is far too big for memory, so files are read one line at a time:

1. Count how many readers rated or shelved each work.
2. Read the works. Keep the most popular ones that have a description.
3. Read the authors. Keep only the ones those works need.
4. Save to the database in batches.

Safe to stop and run again: books that were already imported are skipped.
"""

import gzip
import heapq
import json
import re
from collections import Counter
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import reset_queries, transaction

from books import search
from books.models import Author, Book

BATCH_SIZE = 200
QUICK_LINES = 1_000_000


def open_dump(path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return open(path, encoding="utf-8")


def read_records(path):
    """Yield (key, json_text). Columns: type, key, revision, last_modified, JSON."""
    with open_dump(path) as file:
        for line in file:
            columns = line.split("\t", 4)
            if len(columns) == 5:
                yield columns[1], columns[4]


def clean_text(value):
    """Text is stored either as "..." or as {"type": "/type/text", "value": "..."}."""
    if isinstance(value, dict):
        value = value.get("value")
    if not isinstance(value, str):
        return ""
    return value.replace("\x00", "").replace("\r\n", "\n").strip()


def clean_description(value):
    text = clean_text(value)
    # Many descriptions end with a line of dashes followed by a list of links.
    text = re.split(r"\n\s*-{4,}", text)[0]
    text = re.sub(r"\(?\[source\](\[\d+\]|\([^)]*\))\)?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # [text](link) -> text
    return text.strip()


def parse_work(json_text):
    """Return the parts of a work we need, or None if it isn't usable."""
    data = json.loads(json_text)
    title = clean_text(data.get("title"))[:250]
    description = clean_description(data.get("description"))

    author_keys = []
    for item in data.get("authors") or []:
        author = item.get("author") if isinstance(item, dict) else None
        key = author.get("key") if isinstance(author, dict) else author
        if isinstance(key, str) and key not in author_keys:
            author_keys.append(key)

    if not (title and description and author_keys):
        return None

    year = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", clean_text(data.get("first_publish_date")))
    # Deleted covers appear as -1.
    covers = [c for c in data.get("covers") or [] if isinstance(c, int) and c > 0]
    subjects = [clean_text(s) for s in data.get("subjects") or []]
    return {
        "title": title,
        "description": description,
        "authors": author_keys,
        "year": int(year.group()) if year else None,
        "cover_id": covers[0] if covers else None,
        "subjects": ", ".join(s for s in subjects[:20] if s),
    }


class Command(BaseCommand):
    help = "Imports popular books from the Open Library data dumps."

    def add_arguments(self, parser):
        parser.add_argument("folder", type=Path, help="Folder with the downloaded files")
        parser.add_argument("--limit", type=int, default=75_000, help="Most books to keep")
        parser.add_argument(
            "--quick", action="store_true",
            help="Trial run: read only the first million works, keep at most 1,000 books",
        )

    def handle(self, *args, **options):
        folder = options["folder"]
        if not folder.is_dir():
            raise CommandError(f"There is no folder at {folder}")
        limit = min(options["limit"], 1_000) if options["quick"] else options["limit"]
        if limit < 1:
            raise CommandError("--limit must be at least 1.")

        works_file = self.find(folder, "works")
        authors_file = self.find(folder, "authors")
        activity_files = [
            self.find(folder, "ratings"),
            self.find(folder, "reading-log", required=False),
        ]

        try:
            popularity = self.count_readers([f for f in activity_files if f])
            works = self.pick_works(works_file, popularity, limit, options["quick"])
            author_names = self.pick_authors(authors_file, works)
        except (EOFError, gzip.BadGzipFile) as error:
            raise CommandError(
                f"A file is damaged or only partly downloaded. Download it again. ({error})"
            ) from error

        self.save_authors(author_names)
        self.save_books(works, author_names)

    # --- Reading the files --------------------------------------------------

    def find(self, folder, name, required=True):
        matches = sorted(
            path for path in folder.glob(f"ol_dump_{name}_*")
            if path.name.endswith((".txt", ".txt.gz"))
        )
        if matches:
            return matches[-1]  # dates sort alphabetically, so this is the newest
        if required:
            raise CommandError(f"No ol_dump_{name}_... .txt.gz file in {folder}")
        self.stdout.write(f"No {name} file found. Continuing without it.")
        return None

    def count_readers(self, paths):
        popularity = Counter()
        for path in paths:
            self.stdout.write(f"Counting readers in {path.name}")
            with open_dump(path) as file:
                for line in file:
                    popularity[line.split("\t", 1)[0]] += 1
        self.stdout.write(f"  {len(popularity):,} works have readers")
        return popularity

    def pick_works(self, path, popularity, limit, quick):
        """Keep the top `limit` works using a min-heap.

        The least popular work we kept is always at heap[0], so each new work
        needs one comparison, and memory never holds more than `limit` works.
        """
        self.stdout.write(f"Reading {path.name}. The full file takes a while.")
        heap = []
        for number, (key, json_text) in enumerate(read_records(path), start=1):
            if number % 1_000_000 == 0:
                self.stdout.write(f"  {number:,} works read, {len(heap):,} kept")
            if quick and number > QUICK_LINES:
                break
            readers = popularity.get(key, 0)
            # Check popularity first: parsing JSON is the slow part.
            if readers == 0 or (len(heap) == limit and readers <= heap[0][0]):
                continue
            work = parse_work(json_text)
            if work is None:
                continue
            item = (readers, key, work)
            if len(heap) < limit:
                heapq.heappush(heap, item)
            else:
                heapq.heapreplace(heap, item)
        # Most popular first
        return sorted(heap, key=lambda item: (-item[0], item[1]))

    def pick_authors(self, path, works):
        self.stdout.write(f"Reading {path.name}")
        needed = {key for _, _, work in works for key in work["authors"]}
        names = {}
        for key, json_text in read_records(path):
            if key in needed:
                name = clean_text(json.loads(json_text).get("name"))[:190]
                if name:
                    names[key] = name
                if len(names) == len(needed):
                    break
        return names

    # --- Saving -------------------------------------------------------------

    def save_authors(self, names):
        existing = set(
            Author.objects.exclude(openlibrary_key=None).values_list("openlibrary_key", flat=True)
        )
        new = [
            Author(name=name, openlibrary_key=key)
            for key, name in names.items() if key not in existing
        ]
        Author.objects.bulk_create(new, batch_size=BATCH_SIZE)
        reset_queries()
        self.stdout.write(f"Added {len(new):,} authors")

    def save_books(self, works, author_names):
        author_ids = dict(
            Author.objects.exclude(openlibrary_key=None).values_list("openlibrary_key", "pk")
        )
        imported = set(
            Book.objects.exclude(openlibrary_key=None).values_list("openlibrary_key", flat=True)
        )
        # Books added by load_sample_books. We complete these instead of adding a
        # second copy, so they stay on people's shelves.
        samples = {
            (book.title.casefold(), author.name.casefold()): book
            for book in Book.objects.filter(openlibrary_key=None).prefetch_related("authors")
            for author in book.authors.all()
        }

        new, seen, completed, added = [], set(), 0, 0
        for readers, key, work in works:
            authors = [a for a in work["authors"] if a in author_names]
            if not authors:
                continue
            # Open Library often has the same book twice. Keep the popular one.
            same_book = (work["title"].casefold(), author_names[authors[0]].casefold())
            if same_book in seen:
                continue
            seen.add(same_book)
            if key in imported:
                continue

            fields = {
                "openlibrary_key": key,
                "description": work["description"],
                "subjects": work["subjects"],
                "cover_id": work["cover_id"],
                "popularity": readers,
            }
            links = [author_ids[a] for a in authors]
            sample = samples.get(same_book)
            if sample:
                with transaction.atomic():
                    for name, value in fields.items():
                        setattr(sample, name, value)
                    sample.save()
                    sample.authors.set(links)
                completed += 1
                continue

            book = Book(title=work["title"], first_published=work["year"], **fields)
            new.append((book, links))
            if len(new) == BATCH_SIZE:
                added += self.save_batch(new)
                new = []
                if added % 10_000 == 0:
                    self.stdout.write(f"  {added:,} books saved")
        added += self.save_batch(new)

        # Sample authors whose books now point to the imported author.
        Author.objects.filter(openlibrary_key=None, books=None).delete()

        # bulk_create skips the signals that keep the search table up to date,
        # so rebuild it once at the end. See books/search.py.
        self.stdout.write("Rebuilding the search table...")
        search.rebuild(report=self.stdout.write)

        self.stdout.write(self.style.SUCCESS(
            f"Added {added:,} books and completed {completed:,} sample books. "
            f"Total: {Book.objects.count():,}."
        ))

    @transaction.atomic
    def save_batch(self, batch):
        """All or nothing, so stopping halfway never leaves a book without authors."""
        if not batch:
            return 0
        Book.objects.bulk_create([book for book, _ in batch])
        # SQL Server doesn't hand back the new ids, so look them up by key.
        ids = dict(
            Book.objects.filter(openlibrary_key__in=[book.openlibrary_key for book, _ in batch])
            .values_list("openlibrary_key", "pk")
        )
        # The join table that Django made for the many-to-many field.
        BookAuthor = Book.authors.through
        BookAuthor.objects.bulk_create(
            [
                BookAuthor(book_id=ids[book.openlibrary_key], author_id=author_id)
                for book, links in batch
                for author_id in links
            ],
            batch_size=BATCH_SIZE,
        )
        # In debug mode Django remembers every query, which would fill memory.
        reset_queries()
        return len(batch)

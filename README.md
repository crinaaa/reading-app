# USI: Under Starlit Ink

[![Test and deploy](https://github.com/crinaaa/reading-app/actions/workflows/main_usi-reads.yml/badge.svg)](https://github.com/crinaaa/reading-app/actions/workflows/main_usi-reads.yml)

A reading tracker where your books fill an old wooden bookcase. Shelve what you
read, keep a diary, test yourself with quizzes, and compare libraries with
friends. The catalogue has over 73,000 books from Open Library.

**[Open the live site](https://usi-reads-ebeeesbkf2eqcmen.spaincentral-01.azurewebsites.net)**
and press **Try the demo**: you get a full library without signing up.
It runs on a free plan, so the first page can take a minute to wake up.

![A reader's library, drawn as a wooden bookcase with their books sorted by colour](docs/screenshots/library.jpg)

**Built with** Python, Django 5.2, SQL Server, JavaScript, HTML and CSS.
**Runs on** Azure App Service and Azure SQL, deployed with GitHub Actions.

## What it does

- **Shelves:** reading now, want to read, read, and did not finish, with page progress.
- **Reviews:** ratings in quarter stars, spoiler warnings, and a new review for each reread.
- **Library:** the books you've read become spines in a bookcase. Longer books are thicker.
- **Diary:** a private entry for each reading day, with a streak and a calendar.
- **Quizzes and flashcards:** over 800 hand-written questions about 73 popular books,
  simple automatic ones for the rest, and private ones you write yourself.
- **Friends:** see which books you share and how closely your ratings agree.

| | |
|---|---|
| ![Thriller section with book covers](docs/screenshots/books.jpg) | ![A book's page with its description](docs/screenshots/book.jpg) |
| ![Diary with the streak calendar open](docs/screenshots/diary.jpg) | ![A multiple-choice quiz](docs/screenshots/quiz.jpg) |
| ![Two libraries side by side, shared books lit up](docs/screenshots/compare.jpg) | ![The home page](docs/screenshots/home.jpg) |

It works on phones too:

<p>
  <img src="docs/screenshots/phone-library.jpg" width="240" alt="Library on a phone">
  <img src="docs/screenshots/phone-diary.jpg" width="240" alt="Diary on a phone">
  <img src="docs/screenshots/phone-quiz.jpg" width="240" alt="Quiz on a phone">
</p>

## How it fits together

```mermaid
flowchart LR
    Reader([Reader]) -->|HTTPS| App
    subgraph Azure
        App["Django app<br/>gunicorn, WhiteNoise"] --> DB[(Azure SQL)]
        App --> Covers[("Saved covers")]
    end
    App -->|first request for a cover| OL[Open Library]
    Dumps["Open Library<br/>data dumps"] -->|import command| DB
    Push[Push to main] --> Tests[GitHub Actions:<br/>lint and tests] -->|only if they pass| App
```

Each feature is its own Django app. The main tables:

```mermaid
erDiagram
    USER ||--o{ USERBOOK : shelves
    USER ||--o{ REVIEW : writes
    USER ||--o{ DIARYENTRY : writes
    USER ||--o{ QUIZATTEMPT : takes
    USER ||--o{ FRIENDSHIP : "asks or accepts"
    BOOK }o--o{ AUTHOR : "written by"
    BOOK ||--o{ USERBOOK : "is on"
    BOOK ||--o{ REVIEW : has
    BOOK ||--o{ DIARYENTRY : "is about"
    BOOK ||--o{ QUESTION : has
    BOOK ||--o{ FLASHCARD : has
    BOOK ||--o{ QUIZATTEMPT : "is about"
    BOOK ||--|| BOOKSEARCH : "is found by"
```

## Interesting problems

**Searching 73,000 books.** Looking for a word anywhere in a title
(`LIKE '%word%'`) can't use an index, so every row is read. Those rows also held
the long descriptions, which made it slow. Search now reads a slim table with
only titles and authors, kept up to date by Django signals, and the section
pages use an index on section and popularity.
([`books/search.py`](books/search.py))

**Importing files too big for memory.** The Open Library dumps are read line by
line while still compressed. A heap keeps only the most popular books, and they
are saved in batches. The import can be stopped and run again.
([`import_openlibrary.py`](books/management/commands/import_openlibrary.py))

**Streaks that can't go wrong.** A stored counter breaks when an entry is
deleted. Streaks are worked out from the diary dates each time, in O(n) with a
set, using the reader's own time zone to decide when a day ends.
([`diary/streaks.py`](diary/streaks.py))

**Covers without database queries.** The first request for a cover saves a copy.
After that it is sent with no session, user or book lookup, which saves about 50
queries on a page with 24 covers. ([`books/covers.py`](books/covers.py))

**A bookcase made of arithmetic.** Sizes, colours and positions are worked out
in plain Python and drawn as SVG by a template, so the layout is tested without
a browser. ([`library/layout.py`](library/layout.py))

**A demo nobody can spoil.** Each visitor gets their own temporary guest, filled
with a few bulk inserts and deleted after a day. Guest reviews are hidden from
real readers and don't count in ratings. ([`demo/guests.py`](demo/guests.py))

**Password guessing.** Five wrong passwords for one reader, or 30 from one
address, stop that visitor for 15 minutes. Failures are counted in the database
because the site runs several processes, and only as keyed hashes, so no address
is stored. ([`accounts/throttle.py`](accounts/throttle.py))

**Rules the database enforces.** Unique and check constraints stop duplicate
shelves, invalid ratings and double friendships, even when two requests arrive
at the same moment.

## Run it on your computer

You need Python 3.10 or newer. It starts on SQLite with 200 sample books, so
there is nothing else to install.

```
git clone https://github.com/crinaaa/reading-app.git
cd reading-app
python -m venv venv
venv\Scripts\activate          # macOS and Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_sample_books
python manage.py runserver
```

Then open http://127.0.0.1:8000.

More guides:
- [Use SQL Server and import the full catalogue](docs/database.md)
- [Put it online with Azure](docs/deployment.md)

## Tests

```
python manage.py test
```

187 tests cover the rules, the pages and the import. GitHub Actions runs them,
together with [Ruff](https://docs.astral.sh/ruff/) for code style, on every
push to `main`. The new version goes live only if everything passes.

## Where things are

| Folder | What's inside |
|---|---|
| `accounts/` | Sign up, log in, login limits, settings and deleting an account |
| `books/` | Catalogue, search, sections, shelves, reviews, covers, import |
| `library/` | The bookcase layout |
| `diary/` | Diary entries and streaks |
| `friends/` | Friend requests and comparing libraries |
| `quizzes/` | Question bank, quizzes and flashcards |
| `demo/` | Guests for the demo button |
| `templates/`, `static/` | HTML, CSS, JavaScript and fonts |
| `config/` | Settings and the main address list |
| `docs/` | Guides and screenshots |

## Credits

Book data and covers come from [Open Library](https://openlibrary.org). The
fonts are EB Garamond and Libre Caslon Display, under the
[SIL Open Font License](static/fonts).

USI is named after Usi, a teddy bear, who appears throughout the site.

Made by Crina Joldescu.

# USI: Under Starlit Ink

A web app for tracking and sharing your reading. Named after Usi, a teddy bear.

Accounts, four shelves, reading progress, quarter-star ratings, reviews, a private
reading diary that keeps your streak, a drawing
of your library, and friends to compare it with.

## Run it

You need Python 3.10 to 3.14. Open a terminal in this folder.

**1. Create a virtual environment** (a private set of packages for this project)

Windows:

    py -m venv venv
    venv\Scripts\activate

macOS or Linux:

    python3 -m venv venv
    source venv/bin/activate

If PowerShell blocks the activate script, use Command Prompt instead.

**2. Install, create the tables, add the books and start**

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py load_sample_books
    python manage.py runserver

Open http://127.0.0.1:8000 and create an account. Ctrl+C stops the server.

**3. Optional: use the admin panel**

    python manage.py createsuperuser

Then log in at http://127.0.0.1:8000/admin/ to add or edit books.

## Switch to SQL Server

The app starts on SQLite, a database in a single file, so you can run it
before installing anything else.

1. Install SQL Server and SSMS.
2. In SSMS, run `CREATE DATABASE ReadingApp;`
3. Copy `.env.example` to `.env`.
4. In `.env`, set `DB_ENGINE=sqlserver` and set `DB_HOST` to the server name
   SSMS shows when you connect.
5. Run `migrate` and `load_sample_books` again. The new database starts empty,
   so sign up again too.

On Linux, also run `sudo apt install unixodbc`. If the error mentions
`libodbc` on macOS, run `brew install unixodbc`.

If it can't connect, check that the SQL Server service is running and that
TCP/IP is enabled in SQL Server Configuration Manager.

## Import books from Open Library

1. From https://openlibrary.org/developers/dumps download the **works**,
   **authors**, **ratings** and **reading log** files into one folder. Don't
   unzip them.
2. Create the new columns:

       python manage.py migrate

3. Do a trial run with part of the works file:

       python manage.py import_openlibrary "C:\path\to\folder" --quick

4. If the books look right on the site, run it in full:

       python manage.py import_openlibrary "C:\path\to\folder"

It keeps the 75,000 most popular books that have a description. Change that
with `--limit 50000`. You can stop it and run it again: books that are already
in the database are skipped.

## Put it online

See [DEPLOY.md](DEPLOY.md) for hosting on Azure.

## Where things are

| Path | What it does |
|---|---|
| `books/models.py` | The tables. Start reading here |
| `books/views.py` | What happens when a page is opened or a button is pressed |
| `books/urls.py` | Which address runs which view |
| `templates/` | The HTML |
| `static/style.css` | The look |
| `diary/` | Diary entries and streaks. `streaks.py` is a good short read |
| `library/` | The bookcase drawing. `layout.py` decides where each book goes |
| `friends/` | Friend requests and comparing libraries. `comparison.py` does the maths |
| `quizzes/` | Question bank, quizzes and flashcards. `models.py` explains how marking works |
| `accounts/` | Sign up, log in, settings |
| `config/settings.py` | Settings, including the database |

Follow one click through the code: the button in
`templates/books/book_detail.html` sends a POST, `books/urls.py` routes it to
`set_status` in `books/views.py`, and that calls `move_to` in
`books/models.py`.

## Everyday commands

| Command | When |
|---|---|
| `python manage.py test` | After changing code |
| `python manage.py makemigrations` | After changing `models.py` |
| `python manage.py migrate` | After `makemigrations` |

## Not included yet

- Password reset by email. Until then, reset one with
  `python manage.py changepassword <username>`.
- Settings for a public website. This setup is for your own computer.

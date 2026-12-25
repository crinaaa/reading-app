# SQL Server and the full catalogue

The app starts on SQLite, a database in a single file. This guide moves it to
SQL Server and fills it with books from Open Library.

## Switch to SQL Server

1. Install SQL Server and SSMS.
2. In SSMS, run `CREATE DATABASE ReadingApp;`
3. Copy `.env.example` to `.env`.
4. In `.env`, set `DB_ENGINE=sqlserver` and set `DB_HOST` to the server name
   SSMS shows when you connect.
5. Run `python manage.py migrate` and `python manage.py load_sample_books`. The
   new database starts empty, so sign up again too.

On Linux, also run `sudo apt install unixodbc`. If the error mentions `libodbc`
on macOS, run `brew install unixodbc`.

If it can't connect, check that the SQL Server service is running and that
TCP/IP is enabled in SQL Server Configuration Manager.

## Import books from Open Library

1. From https://openlibrary.org/developers/dumps download the **works**,
   **authors**, **ratings** and **reading log** files into one folder. Don't
   unzip them.
2. Do a trial run with part of the works file:

       python manage.py import_openlibrary "C:\path\to\folder" --quick

3. If the books look right on the site, run it in full:

       python manage.py import_openlibrary "C:\path\to\folder"

It keeps the 75,000 most popular books that have a description. Change that
with `--limit 50000`. You can stop it and run it again: books that are already
in the database are skipped.

## Useful commands

| Command | What it does |
|---|---|
| `python manage.py createsuperuser` | Makes an account for the admin panel at `/admin/` |
| `python manage.py changepassword NAME` | Sets a new password for a reader |
| `python manage.py sort_books` | Sorts the books into sections again and rebuilds the search table |
| `python manage.py quiz_gaps 50` | Lists popular books without story questions |
| `python manage.py clear_demo` | Deletes demo guests older than a day |

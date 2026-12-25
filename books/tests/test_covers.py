import tempfile
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from django.test import TestCase, override_settings
from django.urls import reverse

from ..models import Book

JPEG = b"\xff\xd8\xff\xe0 a tiny pretend image"


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, limit):
        return self.data[:limit]


class CoverTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        media = override_settings(MEDIA_ROOT=folder.name)
        media.enable()
        self.addCleanup(media.disable)
        self.book = Book.objects.create(title="Dune", cover_id=55)

    def get(self, cover_id=55, size="M"):
        response = self.client.get(reverse("cover", args=[cover_id, size]))
        if hasattr(response, "streaming_content"):
            response.body = b"".join(response.streaming_content)
        return response

    @patch("books.covers.urlopen", return_value=FakeResponse(JPEG))
    def test_downloaded_once_then_kept(self, urlopen):
        first, second = self.get(), self.get()
        self.assertEqual((first.status_code, first.body), (200, JPEG))
        self.assertEqual(second.body, JPEG)
        self.assertEqual(urlopen.call_count, 1)
        self.assertIn("max-age", first["Cache-Control"])

    @patch("books.covers.urlopen", side_effect=HTTPError("u", 404, "Not found", {}, None))
    def test_missing_cover_is_remembered(self, urlopen):
        self.assertEqual(self.get().status_code, 404)
        self.assertEqual(self.get().status_code, 404)
        self.assertEqual(urlopen.call_count, 1)

    @patch("books.covers.urlopen", side_effect=URLError("offline"))
    def test_network_problem_is_tried_again_later(self, urlopen):
        self.get()
        self.get()
        self.assertEqual(urlopen.call_count, 2)

    @patch("books.covers.urlopen", return_value=FakeResponse(b"<html>not an image</html>"))
    def test_only_real_images_are_kept(self, urlopen):
        self.assertEqual(self.get().status_code, 404)

    @patch("books.covers.urlopen", return_value=FakeResponse(JPEG))
    def test_saved_covers_need_no_database(self, urlopen):
        self.get()
        with self.assertNumQueries(0):
            self.assertEqual(self.get().status_code, 200)

    @patch("books.covers.urlopen")
    def test_only_covers_of_our_books(self, urlopen):
        self.assertEqual(self.get(cover_id=999).status_code, 404)
        urlopen.assert_not_called()

    def test_sizes(self):
        self.assertIn("/55-M", self.book.cover_url)
        self.assertIn("/55-L", self.book.cover_url_large)
        self.assertEqual(Book(title="No cover").cover_url, "")

    @patch("books.covers.urlopen", return_value=FakeResponse(JPEG))
    def test_a_saved_cover_needs_no_database_queries(self, urlopen):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from accounts.models import User
        self.get()  # downloads and saves it
        # Even for a logged-in reader: no session or user lookup for a picture.
        self.client.force_login(User.objects.create_user("ana", "test-pass-91"))
        with CaptureQueriesContext(connection) as queries:
            response = self.get()
        self.assertEqual((response.status_code, len(queries)), (200, 0))
        self.assertNotIn("Cookie", response.get("Vary", ""))  # so caches can keep it

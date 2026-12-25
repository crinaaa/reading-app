"""Serves book covers, keeping a copy of each one on this computer.

The first time a cover is shown, it is downloaded from Open Library and saved
in media/covers. After that it comes from the saved file, which is instant.
"""

import os
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.conf import settings
from django.http import FileResponse, Http404
from django.views.decorators.cache import cache_control

from .models import Book

SOURCE = "https://covers.openlibrary.org/b/id/{cover_id}-{size}.jpg?default=false"
MAX_BYTES = 5 * 1024 * 1024
IMAGE_STARTS = (b"\xff\xd8", b"\x89PNG", b"GIF8", b"RIFF")  # JPEG, PNG, GIF, WebP


def cover_folder():
    folder = Path(settings.MEDIA_ROOT) / "covers"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def download(cover_id, size):
    """Returns the image bytes, or None if Open Library has no such cover."""
    request = Request(
        SOURCE.format(cover_id=cover_id, size=size),
        headers={"User-Agent": "ReadingApp/1.0 (personal project)"},
    )
    try:
        with urlopen(request, timeout=15) as response:
            data = response.read(MAX_BYTES + 1)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise
    if len(data) > MAX_BYTES or not data.startswith(IMAGE_STARTS):
        return None
    return data


def save(path, data):
    """Write to a temporary file first, so a half-written cover is never served."""
    handle, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    os.replace(temporary, path)


# Browsers may keep a cover for 30 days without asking again.
@cache_control(public=True, max_age=60 * 60 * 24 * 30)
def cover(request, cover_id, size):
    folder = cover_folder()
    image = folder / f"{cover_id}-{size}.jpg"
    missing = folder / f"{cover_id}-{size}.missing"

    # A saved cover is sent straight away, without asking the database anything.
    if not image.exists():
        if missing.exists():
            raise Http404("Open Library has no image for this cover.")
        # Only covers of books in our database, so nobody can use us to fetch others.
        if not Book.objects.filter(cover_id=cover_id).exists():
            raise Http404("No book has this cover.")
        try:
            data = download(cover_id, size)
        except OSError as error:  # includes URLError, HTTPError and timeouts
            # Open Library is slow or down. Don't remember this; try next time.
            raise Http404("Couldn't reach Open Library.") from error
        if data is None:
            missing.touch()  # remember, so we don't ask again
            raise Http404("Open Library has no image for this cover.")
        save(image, data)

    return FileResponse(open(image, "rb"), content_type="image/jpeg")

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.urls import reverse
from django.utils import timezone


class ReaderTimeZoneMiddleware:
    """Runs on every request, so "today" means today where the reader lives."""

    def __init__(self, get_response):
        self.get_response = get_response
        self._cover_prefix = None

    def cover_prefix(self):
        """ "/covers/", worked out from urls.py once instead of written by hand."""
        if self._cover_prefix is None:
            self._cover_prefix = reverse("cover", args=[1, "M"]).rsplit("/", 1)[0] + "/"
        return self._cover_prefix

    def __call__(self, request):
        # Covers don't need to know who's asking. Skipping them here means a
        # saved cover is sent without a single database query: no session and
        # no user lookup. A page with 24 covers saves about 50 queries.
        if request.path.startswith(self.cover_prefix()):
            return self.get_response(request)

        zone = None
        if request.user.is_authenticated:
            try:
                zone = ZoneInfo(request.user.timezone)
            except (ZoneInfoNotFoundError, ValueError):
                pass  # fall back to TIME_ZONE from the settings
        # override() puts the old zone back afterwards, ready for the next person.
        with timezone.override(zone):
            return self.get_response(request)

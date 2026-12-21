from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone


class ReaderTimeZoneMiddleware:
    """Runs on every request, so "today" means today where the reader lives."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        zone = None
        if request.user.is_authenticated:
            try:
                zone = ZoneInfo(request.user.timezone)
            except (ZoneInfoNotFoundError, ValueError):
                pass  # fall back to TIME_ZONE from the settings
        # override() puts the old zone back afterwards, ready for the next person.
        with timezone.override(zone):
            return self.get_response(request)

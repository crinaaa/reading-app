"""python manage.py clear_demo

Deletes guests older than a day. The demo does this by itself, a few at a time,
whenever somebody starts it, so this is only for cleaning up right away.
"""

from django.core.management.base import BaseCommand

from demo.guests import delete_expired


class Command(BaseCommand):
    help = "Delete demo guests older than a day."

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS(f"Deleted {delete_expired()} guests."))

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from .templatetags.companion import LINES, nori


class CompanionTests(SimpleTestCase):
    def test_every_mood_has_something_to_say(self):
        for mood in LINES:
            self.assertIn(nori(mood)["line"], LINES[mood])

    def test_templates_only_use_moods_that_exist(self):
        used = set()
        for path in Path(settings.BASE_DIR, "templates").rglob("*.html"):
            used.update(re.findall(r'{% nori "(\w+)" %}', path.read_text(encoding="utf-8")))
        self.assertEqual(used, set(LINES))

from django.test import TestCase
from django.urls import reverse

from ..models import User

PASSWORD = "a-long-test-phrase-42"


class SignUpTests(TestCase):
    def sign_up(self, username="ana"):
        return self.client.post(
            reverse("signup"),
            {"username": username, "password1": PASSWORD, "password2": PASSWORD},
        )

    def test_sign_up_logs_you_in(self):
        self.assertRedirects(self.sign_up(), reverse("my_shelves"))

    def test_password_is_stored_hashed(self):
        self.sign_up()
        user = User.objects.get(username="ana")
        self.assertNotIn(PASSWORD, user.password)
        self.assertTrue(user.check_password(PASSWORD))

    def test_usernames_are_unique_ignoring_case(self):
        self.sign_up()
        self.client.logout()
        self.sign_up(username="ANA")
        self.assertEqual(User.objects.count(), 1)

    def test_no_email_is_stored(self):
        self.sign_up()
        self.assertNotIn("email", [f.name for f in User._meta.get_fields()])

    def test_time_zone_is_saved_only_if_real(self):
        for name, sent, expected in [
            ("one", "Asia/Tokyo", "Asia/Tokyo"),
            ("two", "Moon/Base", "Europe/Bucharest"),
        ]:
            with self.settings(TIME_ZONE="Europe/Bucharest"):
                self.client.post(reverse("signup"), {
                    "username": name,
                    "password1": PASSWORD, "password2": PASSWORD, "timezone": sent,
                })
            self.client.logout()
            self.assertEqual(User.objects.get(username=name).timezone, expected)

    def test_settings(self):
        self.sign_up()
        url = reverse("settings")
        self.client.post(url, {"daily_goal": 25, "timezone": "Asia/Tokyo"})
        user = User.objects.get()
        self.assertEqual((user.daily_goal, user.timezone), (25, "Asia/Tokyo"))
        self.client.post(url, {"daily_goal": 0, "timezone": "Moon/Base"})
        self.assertEqual(User.objects.get().daily_goal, 25)

    def test_login_and_logout(self):
        self.sign_up()
        self.assertRedirects(self.client.post(reverse("logout")), reverse("home"))
        response = self.client.post(reverse("login"), {"username": "ana", "password": PASSWORD})
        self.assertRedirects(response, reverse("my_shelves"))


class TimeZoneMiddlewareTests(TestCase):
    def test_pages_still_use_the_readers_time_zone(self):
        from django.http import HttpResponse
        from django.test import RequestFactory
        from django.utils import timezone

        from ..middleware import ReaderTimeZoneMiddleware

        user = User.objects.create_user("ana", "test-pass-91", timezone="Asia/Tokyo")
        seen = {}
        middleware = ReaderTimeZoneMiddleware(
            lambda request: seen.setdefault(request.path, timezone.get_current_timezone_name())
            or HttpResponse()
        )
        for path in ("/diary/", "/covers/5-M.jpg"):
            request = RequestFactory().get(path)
            request.user = user
            middleware(request)
        self.assertEqual(seen["/diary/"], "Asia/Tokyo")
        self.assertNotEqual(seen["/covers/5-M.jpg"], "Asia/Tokyo")  # covers skip the lookup

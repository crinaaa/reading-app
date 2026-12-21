from django.test import TestCase
from django.urls import reverse

from .models import User

PASSWORD = "a-long-test-phrase-42"


class SignUpTests(TestCase):
    def sign_up(self, username="ana", email="ana@example.com"):
        return self.client.post(
            reverse("signup"),
            {"username": username, "email": email, "password1": PASSWORD, "password2": PASSWORD},
        )

    def test_sign_up_logs_you_in(self):
        self.assertRedirects(self.sign_up(), reverse("my_shelves"))

    def test_password_is_stored_hashed(self):
        self.sign_up()
        user = User.objects.get(username="ana")
        self.assertNotIn(PASSWORD, user.password)
        self.assertTrue(user.check_password(PASSWORD))

    def test_email_must_be_unique_ignoring_case(self):
        self.sign_up()
        self.client.logout()
        response = self.sign_up(username="other", email="ANA@example.com")
        self.assertContains(response, "already exists")
        self.assertEqual(User.objects.count(), 1)

    def test_time_zone_is_saved_only_if_real(self):
        for name, sent, expected in [
            ("one", "Asia/Tokyo", "Asia/Tokyo"),
            ("two", "Moon/Base", "Europe/Bucharest"),
        ]:
            with self.settings(TIME_ZONE="Europe/Bucharest"):
                self.client.post(reverse("signup"), {
                    "username": name, "email": f"{name}@example.com",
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

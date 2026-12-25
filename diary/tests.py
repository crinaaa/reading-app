from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from books.models import Book, UserBook

from .models import DiaryEntry, reading_stats
from .streaks import current_streak, longest_streak


def march(*days):
    return [date(2026, 3, day) for day in days]


class StreakTests(SimpleTestCase):
    def test_no_entries(self):
        self.assertEqual(current_streak([], date(2026, 3, 5)), 0)
        self.assertEqual(longest_streak([]), 0)

    def test_current_includes_today(self):
        self.assertEqual(current_streak(march(3, 4, 5), date(2026, 3, 5)), 3)

    def test_still_alive_when_today_is_missing(self):
        self.assertEqual(current_streak(march(3, 4), date(2026, 3, 5)), 2)

    def test_lost_after_a_full_missed_day(self):
        self.assertEqual(current_streak(march(2, 3), date(2026, 3, 5)), 0)

    def test_longest_ignores_gaps_and_repeats(self):
        self.assertEqual(longest_streak(march(1, 2, 2, 5, 6, 7, 10)), 3)

    def test_streak_crosses_months(self):
        dates = [date(2026, 2, 27), date(2026, 2, 28), date(2026, 3, 1)]
        self.assertEqual(current_streak(dates, date(2026, 3, 1)), 3)


class DiaryTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana",  "test-pass-91")
        self.dan = User.objects.create_user("dan",  "test-pass-92")
        self.book = Book.objects.create(title="Dune")
        self.shelf = UserBook.objects.create(
            user=self.ana, book=self.book, status="reading", current_page=100, total_pages=110
        )
        self.client.force_login(self.ana)

    def write(self, **changes):
        data = {
            "book": self.book.pk, "date": timezone.localdate(),
            "pages_read": 5, "thoughts": "Sand.", **changes,
        }
        return self.client.post(reverse("diary"), data)

    def page_now(self):
        self.shelf.refresh_from_db()
        return self.shelf.current_page

    def test_entry_starts_a_streak(self):
        self.assertRedirects(self.write(), reverse("diary"))
        stats = reading_stats(self.ana)
        self.assertEqual((stats["current"], stats["longest"], stats["pages_today"]), (1, 1, 5))

    def test_two_entries_on_one_day_count_once(self):
        self.write()
        self.write()
        stats = reading_stats(self.ana)
        self.assertEqual((stats["current"], stats["pages_today"]), (1, 10))

    def test_bookmark_moves_only_when_asked_and_stops_at_the_end(self):
        self.write()
        self.assertEqual(self.page_now(), 100)
        self.write(move_bookmark="on")
        self.assertEqual(self.page_now(), 105)
        self.write(move_bookmark="on", pages_read=50)
        self.assertEqual(self.page_now(), 110)

    def test_only_today_or_yesterday(self):
        today = timezone.localdate()
        for days, saved in [(-1, 0), (0, 1), (1, 2), (2, 2)]:
            self.write(date=today - timedelta(days=days))
            self.assertEqual(DiaryEntry.objects.count(), saved)

    def test_thoughts_and_pages_are_required(self):
        self.write(thoughts="  ")
        self.write(pages_read=0)
        self.assertFalse(DiaryEntry.objects.exists())

    def test_only_books_you_started(self):
        other = Book.objects.create(title="Emma")
        self.write(book=other.pk)
        self.assertFalse(DiaryEntry.objects.exists())

    def test_diaries_are_private(self):
        entry = DiaryEntry.objects.create(
            user=self.dan, book=self.book, date=timezone.localdate(), pages_read=1, thoughts="Secret"
        )
        self.assertNotContains(self.client.get(reverse("diary")), "Secret")
        self.assertEqual(self.client.get(reverse("edit_entry", args=[entry.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("delete_entry", args=[entry.pk])).status_code, 404)

    def test_edit_keeps_the_date(self):
        self.write()
        entry = DiaryEntry.objects.get()
        self.client.post(reverse("edit_entry", args=[entry.pk]), {
            "book": self.book.pk, "pages_read": 9, "thoughts": "New", "date": "2020-01-01",
        })
        entry.refresh_from_db()
        self.assertEqual((entry.pages_read, entry.thoughts, entry.date), (9, "New", timezone.localdate()))

    def test_delete(self):
        self.write()
        self.client.post(reverse("delete_entry", args=[DiaryEntry.objects.get().pk]))
        self.assertEqual(reading_stats(self.ana)["current"], 0)

    def test_day_follows_the_readers_time_zone(self):
        # 22:30 UTC on 4 March is already 5 March in Bucharest, but not in London.
        moment = datetime(2026, 3, 4, 22, 30, tzinfo=dt_timezone.utc)
        for zone, day in [("Europe/Bucharest", 5), ("Europe/London", 4)]:
            User.objects.filter(pk=self.ana.pk).update(timezone=zone)
            with patch("django.utils.timezone.now", return_value=moment):
                form = self.client.get(reverse("diary")).context["form"]
            self.assertEqual(form.fields["date"].initial, date(2026, 3, day))

    def entry_on(self, day, text="x"):
        return DiaryEntry.objects.create(user=self.ana, book=self.book, date=day, pages_read=1, thoughts=text)

    def browse(self, **query):
        return self.client.get(reverse("diary"), query)

    def test_archive_opens_at_the_newest_month_without_listing_entries(self):
        self.entry_on(date(2025, 3, 2), "Old spring")
        self.entry_on(date(2026, 1, 9), "Winter")
        self.entry_on(date(2026, 1, 9), "Winter again")
        response = self.browse()
        archive = response.context["archive"]
        self.assertEqual((archive["year"], archive["month"], archive["day"]), (2026, 1, None))
        self.assertEqual([y["count"] for y in archive["years"]], [2, 1])
        self.assertEqual(archive["months"][0]["count"], 2)
        self.assertNotContains(response, "Winter")

    def test_choosing_a_day_shows_only_that_day(self):
        self.entry_on(date(2026, 1, 9), "Winter")
        self.entry_on(date(2026, 1, 10), "Next day")
        response = self.browse(year=2026, month=1, day=9)
        self.assertContains(response, "Winter")
        self.assertNotContains(response, "Next day")

    def test_odd_dates_in_the_address_fall_back(self):
        self.entry_on(date(2026, 1, 9))
        for query in ({"year": "x"}, {"year": 1990, "month": 13, "day": 99}, {"month": 2}):
            archive = self.browse(**query).context["archive"]
            self.assertEqual((archive["year"], archive["month"], archive["day"]), (2026, 1, None))

    def test_archive_is_private(self):
        DiaryEntry.objects.create(user=self.dan, book=self.book, date=date(2026, 1, 9), pages_read=1, thoughts="Secret")
        self.assertEqual(self.browse(year=2026, month=1, day=9).context["archive"], {"years": []})

    def test_editing_returns_to_that_day(self):
        entry = self.entry_on(date(2026, 1, 9))
        response = self.client.post(reverse("edit_entry", args=[entry.pk]), {
            "book": self.book.pk, "pages_read": 2, "thoughts": "New",
        })
        self.assertRedirects(response, reverse("diary") + "?year=2026&month=1&day=9#archive")

    def test_odd_book_in_the_address_is_ignored(self):
        self.assertEqual(self.client.get(reverse("diary"), {"book": "abc"}).status_code, 200)


class StreakCalendarTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user("ana", "test-pass-91")
        self.book = Book.objects.create(title="Dune")
        self.today = timezone.localdate()

    def write(self, *days_ago):
        for n in days_ago:
            DiaryEntry.objects.create(user=self.ana, book=self.book, pages_read=5, thoughts="x",
                                      date=self.today - timedelta(days=n))

    def day(self, days_ago):
        return (self.today - timedelta(days=days_ago)).isoformat()

    def test_a_lost_streak_is_not_part_of_the_new_one(self):
        self.write(4, 3, 0)  # two days, a gap, then today
        stats = reading_stats(self.ana)
        self.assertEqual((stats["current"], stats["longest"]), (1, 2))
        self.assertEqual(stats["calendar"]["start"], self.day(0))
        self.assertEqual(set(stats["calendar"]["written"]), {self.day(4), self.day(3), self.day(0)})

    def test_start_when_today_has_no_entry_yet(self):
        self.write(3, 2, 1)
        self.assertEqual(reading_stats(self.ana)["calendar"]["start"], self.day(3))

    def test_no_streak_has_no_start(self):
        self.write(5)
        self.assertIsNone(reading_stats(self.ana)["calendar"]["start"])

    def test_the_flame_is_on_both_pages(self):
        self.client.force_login(self.ana)
        for name in ("my_shelves", "diary"):
            response = self.client.get(reverse(name))
            self.assertContains(response, "flame-button is-out")
            self.assertNotContains(response, "Last 4 weeks")
        self.write(0)
        self.assertContains(self.client.get(reverse("my_shelves")), "flame-button is-lit")

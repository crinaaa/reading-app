from functools import cache
from zoneinfo import available_timezones

from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


@cache
def all_timezones():
    """The ~600 time zone names. Reading them takes a while, so only do it once."""
    return frozenset(available_timezones())


@cache
def timezone_choices():
    return [(zone, zone.replace("_", " ")) for zone in sorted(all_timezones())]



class SignUpForm(UserCreationForm):
    """UserCreationForm adds both password fields and hashes the password."""

    # Filled in by a line of JavaScript in signup.html.
    timezone = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = User
        fields = ["username"]

    def save(self, commit=True):
        user = super().save(commit=False)
        # Never trust a hidden field: use it only if it is a real time zone.
        if self.cleaned_data.get("timezone") in all_timezones():
            user.timezone = self.cleaned_data["timezone"]
        if commit:
            user.save()
        return user


class SettingsForm(forms.ModelForm):
    timezone = forms.ChoiceField(
        label="Time zone",
        choices=timezone_choices,
        help_text="Your streak day ends at midnight here.",
    )

    class Meta:
        model = User
        fields = ["daily_goal", "timezone", "share_library"]
        labels = {
            "daily_goal": "Pages I want to read each day",
            "share_library": "Friends can see my library",
        }
        help_texts = {
            "daily_goal": "Any diary entry keeps your streak, even below this goal.",
            "share_library": "Your diary is always private. Reviews are always public.",
        }

from functools import cache
from zoneinfo import available_timezones

from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from . import throttle
from .models import User


@cache
def all_timezones():
    """The ~600 time zone names. Reading them takes a while, so only do it once."""
    return frozenset(available_timezones())


@cache
def timezone_choices():
    return [(zone, zone.replace("_", " ")) for zone in sorted(all_timezones())]


class LimitedLogin:
    """Added to a login form: refuses to check passwords after too many mistakes."""

    def clean(self):
        username = self.cleaned_data.get("username") or ""
        if throttle.is_blocked(self.request, username):
            # The password isn't even looked at, so a right guess gives nothing away.
            raise forms.ValidationError("Too many wrong passwords. Wait 15 minutes and try again.")
        try:
            data = super().clean()  # checks the password
        except forms.ValidationError:
            throttle.record_failure(self.request, username)
            raise
        throttle.forget_failures(self.request, username)
        return data


class LoginForm(LimitedLogin, AuthenticationForm):
    pass


class AdminLoginForm(LimitedLogin, AdminAuthenticationForm):
    pass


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


class DeleteAccountForm(forms.Form):
    """Asks for the password again, in case someone left the account open."""

    password = forms.CharField(
        strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        if not self.user.check_password(self.cleaned_data["password"]):
            raise forms.ValidationError("That's not your password.")
        return self.cleaned_data["password"]

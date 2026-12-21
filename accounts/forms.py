from zoneinfo import available_timezones

from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    """UserCreationForm adds both password fields and hashes the password."""

    # Filled in by a line of JavaScript in signup.html.
    timezone = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = User
        fields = ["username", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        # Never trust a hidden field: use it only if it is a real time zone.
        if self.cleaned_data.get("timezone") in available_timezones():
            user.timezone = self.cleaned_data["timezone"]
        if commit:
            user.save()
        return user


class SettingsForm(forms.ModelForm):
    timezone = forms.ChoiceField(
        label="Time zone",
        choices=lambda: [(zone, zone.replace("_", " ")) for zone in sorted(available_timezones())],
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

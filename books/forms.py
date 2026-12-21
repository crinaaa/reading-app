from django import forms

from .models import UserBook


class ProgressForm(forms.ModelForm):
    class Meta:
        model = UserBook
        fields = ["current_page", "total_pages"]
        labels = {"current_page": "I'm on page", "total_pages": "Pages in my edition"}

    def clean(self):
        data = super().clean()
        current, total = data.get("current_page"), data.get("total_pages")
        if total == 0:
            self.add_error("total_pages", "Enter at least 1 page.")
        elif current is not None and total and current > total:
            self.add_error("current_page", "This is past the last page of your edition.")
        return data

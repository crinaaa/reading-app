from datetime import timedelta

from django import forms
from django.db.models import Q
from django.utils import timezone

from books.models import Book, UserBook

from .models import DiaryEntry


class DiaryForm(forms.ModelForm):
    move_bookmark = forms.BooleanField(
        required=False, initial=True, label="Move my bookmark forward too"
    )

    class Meta:
        model = DiaryEntry
        fields = ["book", "date", "pages_read", "thoughts"]
        labels = {"pages_read": "Pages read", "thoughts": "Thoughts"}
        widgets = {
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "thoughts": forms.Textarea(
                attrs={"rows": 6, "placeholder": "What stayed with you after you closed the book?"}
            ),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        started = UserBook.objects.filter(user=user).exclude(status=UserBook.Status.WANT)
        self.fields["book"].queryset = Book.objects.filter(
            Q(pk__in=started.values("book_id")) | Q(pk=self.instance.book_id)
        ).defer("description", "subjects")
        self.fields["book"].empty_label = "Choose a book"

        if self.instance.pk:
            # The date can't be edited later, or streaks could be rewritten.
            del self.fields["date"]
            del self.fields["move_bookmark"]
        else:
            today = timezone.localdate()
            self.fields["date"].initial = today
            self.fields["date"].widget.attrs.update(
                {"min": str(today - timedelta(days=1)), "max": str(today)}
            )

    def clean_date(self):
        date = self.cleaned_data["date"]
        today = timezone.localdate()
        # Yesterday is allowed for people who read past midnight or forgot.
        if not today - timedelta(days=1) <= date <= today:
            raise forms.ValidationError("Choose today or yesterday.")
        return date

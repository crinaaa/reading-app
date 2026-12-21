from django import forms

from .models import Review, UserBook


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


class Slider(forms.NumberInput):
    input_type = "range"


class ReviewForm(forms.ModelForm):
    # People choose 0 to 5 stars. clean() turns that into quarter stars.
    stars = forms.DecimalField(
        label="Stars", min_value=0, max_value=5, required=False,
        widget=Slider(attrs={"step": "0.25"}),
    )
    field_order = ["stars", "text", "has_spoilers"]

    class Meta:
        model = Review
        fields = ["text", "has_spoilers"]
        labels = {"text": "Review", "has_spoilers": "This review contains spoilers"}
        help_texts = {"text": "Everyone can see your review."}
        widgets = {"text": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["stars"].initial = self.instance.stars or 0

    def clean(self):
        data = super().clean()
        if "stars" in self.errors:
            return data
        quarters = (data.get("stars") or 0) * Review.PARTS_PER_STAR
        if quarters != int(quarters):
            self.add_error("stars", "Use steps of a quarter star.")
        elif not quarters and not data.get("text"):
            raise forms.ValidationError("Give some stars or write a review.")
        self.instance.rating = int(quarters) or None
        return data

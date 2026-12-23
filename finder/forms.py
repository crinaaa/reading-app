from django import forms


class FindForm(forms.Form):
    description = forms.CharField(
        label="What do you remember about the book?",
        min_length=15, max_length=1500,
        widget=forms.Textarea(attrs={
            "rows": 5,
            "placeholder": "A boy finds out he's a wizard on his eleventh birthday and goes "
                           "to a school in a castle…",
        }),
        help_text="The plot, a character, a scene, where it's set, when you read it. "
                  "Any language. Mistakes are fine.",
    )

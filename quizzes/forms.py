from django import forms

from .models import Flashcard, Question, QuizAttempt, Which

QUIZ_LENGTHS = [(5, "5 questions"), (10, "10 questions")]


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = [
            "difficulty", "text", "correct_answer",
            "wrong_answer_1", "wrong_answer_2", "wrong_answer_3",
            "explanation", "has_spoilers",
        ]
        labels = {
            "correct_answer": "Right answer",
            "wrong_answer_1": "Wrong answer",
            "wrong_answer_2": "Another wrong answer",
            "wrong_answer_3": "One more wrong answer",
            "explanation": "Why it's right (optional)",
            "has_spoilers": "This question gives away part of the plot",
        }
        help_texts = {
            "difficulty": "Easy: the main story. Medium: characters and events. Hard: details and themes.",
            "wrong_answer_1": "Good wrong answers sound believable.",
        }
        widgets = {
            "text": forms.TextInput(attrs={"placeholder": "Who narrates the story?"}),
            "explanation": forms.Textarea(attrs={"rows": 2}),
        }

    def clean(self):
        data = super().clean()
        answers = [data.get(name, "") for name in
                   ("correct_answer", "wrong_answer_1", "wrong_answer_2", "wrong_answer_3")]
        cleaned = [answer.strip().casefold() for answer in answers if answer]
        if len(cleaned) == 4 and len(set(cleaned)) < 4:
            raise forms.ValidationError("The four answers must all be different.")
        return data


class FlashcardForm(forms.ModelForm):
    class Meta:
        model = Flashcard
        fields = ["front", "back", "has_spoilers"]
        labels = {
            "front": "Front",
            "back": "Back",
            "has_spoilers": "This card gives away part of the plot",
        }
        help_texts = {"front": "A question or a prompt. The answer goes on the back."}
        widgets = {
            "front": forms.TextInput(attrs={"placeholder": "Who narrates the story?"}),
            "back": forms.Textarea(attrs={"rows": 3}),
        }


class QuizSetupForm(forms.Form):
    which = forms.ChoiceField(
        label="Questions", choices=Which.choices, initial=Which.BOTH, widget=forms.RadioSelect,
        required=False,
    )
    difficulty = forms.ChoiceField(choices=QuizAttempt.LEVELS, widget=forms.RadioSelect)
    length = forms.TypedChoiceField(
        label="How many", choices=QUIZ_LENGTHS, coerce=int, initial=5, widget=forms.RadioSelect
    )
    spoilers = forms.BooleanField(label="Include questions with spoilers", required=False)

    def clean_which(self):
        return self.cleaned_data["which"] or Which.BOTH

from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import SignUpForm


def sign_up(request):
    if request.user.is_authenticated:
        return redirect("my_shelves")

    # A POST means the form was sent. Otherwise, show an empty form.
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("my_shelves")

    return render(request, "registration/signup.html", {"form": form})

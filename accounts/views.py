from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import SettingsForm, SignUpForm


def sign_up(request):
    # A guest from the demo may still sign up for a real account.
    if request.user.is_authenticated and not request.user.is_demo:
        return redirect("my_shelves")

    # A POST means the form was sent. Otherwise, show an empty form.
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("my_shelves")

    return render(request, "registration/signup.html", {"form": form})


@login_required
def settings(request):
    form = SettingsForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Settings saved.")
        return redirect("settings")
    return render(request, "registration/settings.html", {"form": form})

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import DeleteAccountForm, SettingsForm, SignUpForm
from .removal import delete_accounts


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


@login_required
def delete_account(request):
    # Guests are deleted by themselves. The site's own admins must use the
    # admin panel, so nobody locks themselves out of it by accident.
    if request.user.is_demo or request.user.is_staff:
        return redirect("settings")
    form = DeleteAccountForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        reader = request.user.pk
        logout(request)
        delete_accounts([reader])
        messages.success(request, "Your account and everything in it was deleted.")
        return redirect("home")
    return render(request, "registration/delete_account.html", {"form": form})

from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .guests import LIFETIME, DemoFull, create_guest


# POST only: search engines follow links, and each visit would make a guest.
@require_POST
def start_demo(request):
    if request.user.is_authenticated:
        return redirect("library")
    try:
        guest = create_guest()
    except DemoFull:
        messages.error(request, "The demo is full right now. Try again later, or create an account.")
        return redirect("home")
    login(request, guest)
    request.session.set_expiry(LIFETIME)
    return redirect("library")

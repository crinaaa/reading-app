"""Slows down people who guess passwords.

Failed logins are counted in the database, not in memory, because the live site
runs several processes and each has its own memory. Two limits:

- the same username from the same address: stops guessing one reader's password;
- the same address with any username: stops trying one password on many readers.

There is no limit on a username alone. Otherwise anyone could keep a reader out
of their own account just by failing on purpose.
"""

import ipaddress
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import LoginFailure

WINDOW = timedelta(minutes=15)
PER_READER = 5
PER_ADDRESS = 30


def client_address(request):
    """The visitor's IP address.

    On Azure every request arrives through Azure's own proxy, which adds the
    visitor's address to the end of X-Forwarded-For. Visitors can write
    anything they like before that, so only the last part is trusted.
    """
    raw = request.META.get("REMOTE_ADDR", "")
    if settings.AZURE_HOST:
        raw = request.META.get("HTTP_X_FORWARDED_FOR", raw).split(",")[-1].strip()
        if raw.startswith("["):         # [2001:db8::1]:443
            raw = raw[1:].partition("]")[0]
        elif raw.count(":") == 1:       # 203.0.113.5:51234
            raw = raw.partition(":")[0]
    try:
        address = ipaddress.ip_address(raw)
    except ValueError:
        return "unknown"
    if address.version == 6:
        # One home gets a whole block of IPv6 addresses, so count the block.
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


def fingerprint(*parts):
    """A code that stands for the parts, so no address or username is stored."""
    return salted_hmac("accounts.throttle", "|".join(parts), algorithm="sha256").hexdigest()


def keys_for(request, username):
    """(key, limit) for each of the two limits."""
    address = client_address(request)
    return [
        (fingerprint("reader", address, username.casefold()), PER_READER),
        (fingerprint("address", address), PER_ADDRESS),
    ]


def is_blocked(request, username):
    since = timezone.now() - WINDOW
    return any(
        LoginFailure.objects.filter(key=key, created_at__gte=since).count() >= limit
        for key, limit in keys_for(request, username)
    )


def record_failure(request, username):
    LoginFailure.objects.filter(created_at__lt=timezone.now() - WINDOW).delete()
    LoginFailure.objects.bulk_create([LoginFailure(key=key) for key, _ in keys_for(request, username)])


def forget_failures(request, username):
    """After a correct password, the reader's own typing mistakes don't count any more."""
    (reader_key, _), _ = keys_for(request, username)
    LoginFailure.objects.filter(key=reader_key).delete()

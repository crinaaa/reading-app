"""
Settings for the reading app.

Anything that differs between computers (passwords, database choice) lives in
a file named .env, which is never committed to Git. See .env.example.

On Azure there is no .env file. The same names are set as environment
variables in the Azure portal instead. See DEPLOY.md.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# READING_ENV picks another file, such as .env.azure, for one terminal session.
load_dotenv(BASE_DIR / os.getenv("READING_ENV", ".env"))

# Azure sets WEBSITE_HOSTNAME, for example reading-app.azurewebsites.net.
AZURE_HOST = os.getenv("WEBSITE_HOSTNAME", "")

# Off by default on Azure, so a missing setting can never expose debug pages.
DEBUG = os.getenv("DEBUG", "false" if AZURE_HOST else "true").lower() == "true"

SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set SECRET_KEY in .env before turning DEBUG off.")
    SECRET_KEY = "dev-only-key-do-not-use-on-a-real-site"

ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "").split(",") if h.strip()]
if AZURE_HOST:
    ALLOWED_HOSTS.append(AZURE_HOST)
CSRF_TRUSTED_ORIGINS = [f"https://{host}" for host in ALLOWED_HOSTS if "." in host]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "books",
    "diary",
    "library",
    "friends",
    "quizzes",
    "finder",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serves the CSS, JavaScript and pictures in static/ quickly and with caching.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Must come after AuthenticationMiddleware, because it needs request.user.
    "accounts.middleware.ReaderTimeZoneMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "friends.views.waiting_requests",
            ],
        },
    },
]

# --- Database ---------------------------------------------------------------
# "sqlite" is a single file and needs no setup, so the app runs straight away.
# Change DB_ENGINE to "sqlserver" in .env when your SQL Server is ready.
DB_ENGINE = os.getenv("DB_ENGINE", "sqlite").lower()

if DB_ENGINE == "sqlserver":
    DATABASES = {
        "default": {
            "ENGINE": "mssql",
            "NAME": os.getenv("DB_NAME", "ReadingApp"),
            "HOST": os.getenv("DB_HOST", "localhost"),
            # Leave DB_USER empty to log in with your Windows account.
            "USER": os.getenv("DB_USER", ""),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            # Keep each connection open for a while instead of logging in again
            # on every request. Logging in to Azure SQL takes a noticeable moment.
            "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "300")),
            # Before reusing a connection, check it still works (Azure may close it).
            "CONN_HEALTH_CHECKS": True,
            "OPTIONS": {
                # This driver is installed by pip, so there is no ODBC setup.
                "python_driver": "mssql_python",
                # A local SQL Server uses a self-signed certificate, so we trust
                # it. Azure has a real certificate, so there we check it.
                "extra_params": (
                    "TrustServerCertificate=yes"
                    if os.getenv("DB_TRUST_SERVER_CERTIFICATE", "true").lower() == "true"
                    else "Encrypt=yes;TrustServerCertificate=no"
                ),
                # A free Azure database sleeps when unused and takes up to a
                # minute to wake up. Keep trying for that long.
                "connection_timeout": 30,
                "connection_retries": 6,
                "connection_retry_backoff_time": 10,
            },
        }
    }
elif DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    raise ImproperlyConfigured("DB_ENGINE must be 'sqlite' or 'sqlserver'.")

# --- Accounts ---------------------------------------------------------------
# Our own user model. Django makes this very hard to change later, so it is
# set up from the start even though it is small today.
AUTH_USER_MODEL = "accounts.User"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "my_shelves"
LOGOUT_REDIRECT_URL = "home"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Language, time, files --------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Bucharest")

# The book finder (finder/agent.py) uses Google's Gemini API. It's off unless
# the key is set. Keep the key in .env / Azure App settings, never in Git.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
FINDER_MODEL = os.getenv("FINDER_MODEL", "gemini-3.8-flash")
FINDER_PER_USER_PER_DAY = int(os.getenv("FINDER_PER_USER_PER_DAY", "10"))
FINDER_PER_DAY = int(os.getenv("FINDER_PER_DAY", "200"))  # for the whole site
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# collectstatic copies everything here for the live site.
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # On the live site, file names get a fingerprint (style.3f2a1b.css), so
    # browsers can keep them for a long time and still see every change.
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# Downloaded book covers are kept here. Safe to delete: they download again.
# On Azure this is /home/media, the folder that survives restarts.
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", BASE_DIR / "media"))

# --- Live site security ------------------------------------------------------
if not DEBUG:
    # Azure handles HTTPS and tells Django about it with this header.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True  # log-in cookies only travel over HTTPS
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # browsers stick to HTTPS for 30 days
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "true").lower() == "true"
    # Azure checks the app with plain HTTP from inside, so don't redirect that.
    SECURE_REDIRECT_EXEMPT = [r"^robots933456\.txt$"]

# Errors go to the console, which is Azure's "Log stream".
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

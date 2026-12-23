#!/bin/bash
# Azure runs this every time the app starts. Its Startup Command is:
#     bash startup.sh
set -e

# The database code needs this small library. Azure's Python image usually has
# it; if not, install it.
if ! ldconfig -p | grep -q "libodbc.so.2"; then
    echo "Installing unixodbc..."
    apt-get update -qq && apt-get install -y -qq unixodbc
fi

# Collecting and compressing the static files takes a while on the small Free
# plan, and the app restarts often there (it sleeps when nobody uses it). So
# only do it when the files in static/ changed since the last time.
STATIC_HASH=$(find static -type f -exec md5sum {} + | sort | md5sum | cut -d' ' -f1)
if [ -f staticfiles/staticfiles.json ] && [ "$(cat staticfiles/.source-hash 2>/dev/null)" = "$STATIC_HASH" ]; then
    echo "Static files unchanged, skipping collectstatic."
else
    python manage.py collectstatic --noinput
    echo "$STATIC_HASH" > staticfiles/.source-hash
fi
python manage.py migrate --noinput

# gunicorn is the web server that runs Django on the live site.
# Threads let a worker serve other pages while one request waits on the
# network, for example a cover downloading from Open Library.
exec gunicorn config.wsgi --bind=0.0.0.0:"${PORT:-8000}" --workers=2 --threads=4 \
    --worker-class=gthread --timeout=120 --access-logfile=-

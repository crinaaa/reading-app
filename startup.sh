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

python manage.py collectstatic --noinput
python manage.py migrate --noinput

# gunicorn is the web server that runs Django on the live site.
# Threads let a worker serve other pages while one request waits on the
# network, for example a cover downloading from Open Library.
exec gunicorn config.wsgi --bind=0.0.0.0:"${PORT:-8000}" --workers=2 --threads=4 \
    --worker-class=gthread --timeout=120 --access-logfile=-

#!/bin/sh
set -e
# Faqat veb-konteyner migratsiya qiladi (RUN_MIGRATIONS=1)
if [ "${RUN_MIGRATIONS:-0}" = "1" ]; then
  python manage.py migrate --noinput
fi
exec "$@"

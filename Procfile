web: pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput && python manage.py ingest_knowledge && daphne -b 0.0.0.0 -p $PORT ms_companion.asgi:application




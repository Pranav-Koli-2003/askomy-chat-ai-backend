FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN GOOGLE_API_KEY_Project=build-dummy python manage.py collectstatic --noinput \
 && useradd --create-home appuser \
 && mkdir /data && chown appuser /data

USER appuser
ENV SQLITE_PATH=/data/db.sqlite3
EXPOSE 8000
# One worker because SQLite allows a single writer; threads handle concurrent requests
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn askomy_chat_ai.wsgi:application --bind 0.0.0.0:8000 --workers 1 --threads 8 --timeout 120"]

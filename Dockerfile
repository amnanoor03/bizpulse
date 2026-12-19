FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app

# Install the packages first, so Docker can reuse this step when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app

# Run as a normal user, not as root; the storage folders are where uploads and reports go
RUN useradd --create-home appuser \
    && mkdir -p storage/uploads storage/reports storage/models \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# Create or update the database tables, then start the app on the port the host gives us
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
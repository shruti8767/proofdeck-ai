FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 proofdeck
COPY backend/__init__.py /app/backend/__init__.py
COPY backend/app /app/backend/app
COPY backend/migrations /app/backend/migrations
COPY sample_data /app/sample_data
COPY alembic.ini /app/
RUN chown -R proofdeck:proofdeck /app
USER proofdeck
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

FROM runtime AS tests
USER root
COPY backend/requirements-dev.txt ./requirements-dev.txt
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY backend/tests /app/backend/tests
USER proofdeck
CMD ["python", "-m", "pytest", "backend/tests", "-q"]

FROM runtime AS production

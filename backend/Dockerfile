FROM python:3.12-slim-trixie AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir --upgrade pip==26.3 && python -m pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 proofdeck
COPY backend/__init__.py /app/backend/__init__.py
COPY backend/app /app/backend/app
COPY backend/migrations /app/backend/migrations
COPY sample_data /app/sample_data
COPY alembic.ini /app/
USER proofdeck
EXPOSE 8000
CMD ["sh", "-c", ": \"${DATABASE_URL:?Set DATABASE_URL for persistent storage}\" && python -m alembic upgrade head && exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

FROM runtime AS tests
ENV PYTEST_ADDOPTS="-o cache_dir=/tmp/proofdeck-pytest-cache"
USER root
COPY backend/requirements-dev.txt ./requirements-dev.txt
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY backend/tests /app/backend/tests
USER proofdeck
CMD ["python", "-m", "pytest", "backend/tests", "-q"]

FROM runtime AS production
USER root
# The running API only needs the installed application dependencies.
RUN python -m pip uninstall --yes pip && python -c "import ensurepip, pathlib, shutil; shutil.rmtree(pathlib.Path(ensurepip.__file__).parent)"
USER proofdeck

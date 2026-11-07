# Backend: FastAPI (uv workspace, needs repo root for libs/db + uv.lock).
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir uv
WORKDIR /app

# Workspace metadata first (cache-friendly), then the rest of the repo.
COPY pyproject.toml uv.lock ./
COPY libs ./libs
COPY apps/backend ./apps/backend
RUN uv sync --frozen --package english-learning-api --no-dev

ENV PYTHONPATH=/app/apps/backend/src
EXPOSE 8000
# Settings come from env (see deploy/.env.example). Never bake secrets here.
CMD ["uv", "run", "--no-dev", "--package", "english-learning-api", \
     "python", "-m", "uvicorn", "english_learning_api.api.main:app", \
     "--host", "0.0.0.0", "--port", "8000"]

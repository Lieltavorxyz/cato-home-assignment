# Stages: lint -> formatting check, test -> unit tests, runtime -> final image.
FROM python:3.14-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
# Use the image's Python; never download another one.
ENV UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

FROM base AS dev
RUN uv sync --frozen
COPY . .

FROM dev AS lint
RUN uv run --frozen ruff format --check . && uv run --frozen ruff check .

FROM dev AS test
RUN uv run --frozen pytest

FROM python:3.14-slim AS runtime
WORKDIR /app
COPY --from=base /app/.venv .venv
COPY app app
COPY config.yaml .
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER 1000
EXPOSE 8081
CMD ["python", "-m", "app.main"]

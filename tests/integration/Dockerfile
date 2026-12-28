FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never
WORKDIR /tests
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY . .
RUN uv run --frozen ruff format --check . && uv run --frozen ruff check .
CMD ["uv", "run", "--frozen", "pytest", "-v", "-p", "no:cacheprovider"]

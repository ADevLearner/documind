FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY prompts ./prompts
RUN uv sync --frozen --no-dev

CMD ["uv", "run", "uvicorn", "documind.main:app", "--host", "0.0.0.0", "--port", "8080"]

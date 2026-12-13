FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY src ./src
COPY prompts ./prompts
CMD ["uv", "run", "uvicorn", "documind.main:app", "--host", "0.0.0.0", "--port", "8080"]

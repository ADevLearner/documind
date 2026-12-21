# DocuMind

A FastAPI, PostgreSQL (`pgvector`), and Retrieval-Augmented Generation (RAG) assistant that answers questions with source citations over your documents, supporting multi-provider LLM routing (`cloudflare`, `anthropic`, `openai`) and local evaluation/simulation utilities.

## Prerequisites

- Python 3.12+ and `uv`
- PostgreSQL 16 with `pgvector` (locally or via Docker Compose)
- API credentials configured in `.env`

## Environment Variables

Copy the example file and fill in your values before starting the application:

```bash
cp .env.example .env
```

### Key Variables

| Variable | Description |
| --- | --- |
| `API_KEY` | Shared secret sent via the `x-api-key` header for protected endpoints. |
| `DATABASE_URL` | PostgreSQL connection string (for example, `postgresql://postgres:dev@localhost:5432/postgres`). |
| `LLM_PROVIDER` | Active LLM provider: `cloudflare` (default), `anthropic`, or `openai`. |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_AI_MODEL`, `CF_EMBED_MODEL` | Cloudflare Workers AI and embedding model settings. |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | Anthropic (Claude) settings. |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | OpenAI settings. |

Keep `.env` out of Git (ignored via `.gitignore`).

## Local Development (uv)

Install dependencies and run tests:

```bash
uv sync
uv run pytest -q
```

Start the FastAPI server:

```bash
uv run uvicorn documind.main:app --env-file .env --reload
```

Interactive OpenAPI docs: <http://127.0.0.1:8000/docs>

## Docker Compose

Build and start the `pgvector` database service and `documind` application container:

```bash
docker compose up --build
```

Verify the health and query endpoints (replace `gizli` with the `API_KEY` value in your `.env`):

```bash
curl -s http://127.0.0.1:8000/health

curl -s -X POST http://127.0.0.1:8000/ask \
  -H "x-api-key: gizli" \
  -H "content-type: application/json" \
  -d '{"question": "What is the invoice payment term?"}'
```

## Clean-Machine Verification

Clone into a fresh folder and verify that setup works using only these steps (fill in `.env` after copying it):

```bash
cd /tmp && git clone <YOUR_REPO_URL> test-clone && cd test-clone
cp .env.example .env
uv sync
uv run pytest -q
docker compose up --build
```

## Project Layout

| Path | Contents |
| --- | --- |
| `src/documind/` | FastAPI app (`main.py`), RAG pipeline (`rag.py`), multi-provider LLM router (`llm_router.py`), local rule scorer (`eval_local.py`), A/B helpers (`ab.py`), and scale simulator (`scale_sim.py`). |
| `scripts/gpu_prep/` | Training data preparation, SFT/DPO templates, GPU cost helper, and dataset validators (`validate_datasets.py`). |
| `docs/` | Architecture and design notes (including `stage6-architecture-design.md`). |
| `prompts/` | Prompt templates (`answer.md`, `judge.md`). |
| `sample-docs/` | Sample documents and seeding scripts. |
| `tests/` | Automated unit and API tests. |
| `Dockerfile`, `docker-compose.yml`, `.dockerignore` | Container build and orchestration files. |

### Local Setup Notes
- Local `docker compose` maps the API container to `http://127.0.0.1:8080` (`8000` is used when running `uvicorn` directly locally).
- Run local tests with `uv run pytest -q` (or `PYTHONPATH=src:. uv run pytest -q`).

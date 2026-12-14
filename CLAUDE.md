# DocuMind Project Rules

## Running and Tests
- API server: `API_KEY=gizli uv run uvicorn documind.main:app --env-file .env --reload`
- Tests: `uv run pytest`
- Seed sample data: `uv run python seed.py` (make sure IDs stay within the 1–5 range)

## Notes and Guardrails
- Do not make real external API calls in tests; use mocks/monkeypatch.
- Do not commit `.env` or `.venv/` files to the repository.
- Develop new changes on a separate local branch and test them before merging, rather than accumulating changes directly on `main` (or `master`).

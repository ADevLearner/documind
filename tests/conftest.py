import os
import pytest

os.environ.setdefault("API_KEY", "gizli")
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:dev@localhost:5432/postgres")
os.environ.setdefault("CLOUDFLARE_ACCOUNT_ID", "test-account-id")
os.environ.setdefault("CLOUDFLARE_API_TOKEN", "test-api-token")
os.environ.setdefault("DOCUMIND_SKIP_DB_CONNECT", "1")


@pytest.fixture(autouse=True)
def _mock_rag_externals(monkeypatch: pytest.MonkeyPatch) -> None:
    try:
        from documind import rag
    except Exception:
        return

    if hasattr(rag, "embed_query"):
        monkeypatch.setattr(rag, "embed_query", lambda _q: [0.0] * 768)
    if hasattr(rag, "rerank"):
        monkeypatch.setattr(rag, "rerank", lambda _q, cands, k=5: list(cands)[:k])
    if hasattr(rag, "hybrid_search"):
        monkeypatch.setattr(rag, "hybrid_search", lambda _q, k=20: [])
    if hasattr(rag, "generate"):
        def _fake_generate(
            _q: str,
            _chunks: object,
            session_id: str | None = None,
        ) -> rag.Answer:
            return rag.Answer(
                answer="Ofis her gün 08:30'da açılır, 18:30'da kapanır. [1:1]",
                sources=[1],
            )

        monkeypatch.setattr(rag, "generate", _fake_generate)

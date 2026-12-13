import sqlite3
from documind.ab import append_review_case, variant
from documind.jobs import run_job_queue


def _make_mem_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, text TEXT, summary TEXT)")
    conn.execute(
        "CREATE TABLE jobs (doc_id INTEGER PRIMARY KEY, status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0, error TEXT)"
    )
    conn.executemany(
        "INSERT INTO documents (id, text) VALUES (?, ?)",
        [(1, "İzin politikası metni."), (2, "Fatura kuralları metni.")],
    )
    conn.executemany("INSERT INTO jobs (doc_id) VALUES (?)", [(1,), (2,)])
    conn.commit()
    return conn


def test_job_queue_resumes_and_marks_failed():
    conn = _make_mem_db()
    calls = {"doc2": 0}

    def fake_summarize(doc_id: int) -> str:
        if doc_id == 1:
            return "Kısa izin özeti."
        calls["doc2"] += 1
        raise RuntimeError("Geçici model hatası")

    stats = run_job_queue(conn, fake_summarize, max_attempts=2, placeholder="?")
    assert stats == {"done": 1, "failed": 1}
    assert calls["doc2"] == 2

    status_map = dict(conn.execute("SELECT doc_id, status FROM jobs").fetchall())
    assert status_map == {1: "done", 2: "failed"}


def test_variant_is_deterministic_and_review_appends(tmp_path):
    v1 = variant("user-123")
    v2 = variant("user-123")
    assert v1 == v2
    assert v1 in {"new", "old"}

    out_file = tmp_path / "reviewed.jsonl"
    saved = append_review_case(out_file, "Soru?", "Cevap", 1, "arama")
    assert saved["error_tag"] == "arama"
    assert out_file.read_text(encoding="utf-8").strip().endswith('"error_tag": "arama"}')

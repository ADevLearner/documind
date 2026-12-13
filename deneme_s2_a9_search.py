import os
import numpy as np
import psycopg
import requests
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg.rows import namedtuple_row

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
DATABASE_URL = os.environ["DATABASE_URL"]
EMBED_MODEL = os.getenv("CF_EMBED_MODEL", "@cf/baai/bge-base-en-v1.5")


def get_query_embedding(question: str) -> np.ndarray:
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{EMBED_MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, json={"text": [question]}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success", False):
        raise RuntimeError(f"Workers AI embedding hatası: {data}")
    vec = data["result"]["data"][0]
    return np.array(vec, dtype=np.float32)


def rrf(*rankings: list[int], k: int = 60) -> list[int]:
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            score[chunk_id] = score.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(score, key=score.get, reverse=True)


def vector_search(conn, question: str, limit: int = 5):
    qv = get_query_embedding(question)
    return conn.execute(
        """
        SELECT id, doc_id, page, content, (embedding <=> %s) AS distance
        FROM chunks
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        (qv, qv, limit),
    ).fetchall()


def keyword_search(conn, question: str, limit: int = 20):
    return conn.execute(
        """
        SELECT id, doc_id, page, content
        FROM chunks
        WHERE to_tsvector('simple', content) @@ plainto_tsquery('simple', %s)
        ORDER BY ts_rank(to_tsvector('simple', content), plainto_tsquery('simple', %s)) DESC
        LIMIT %s
        """,
        (question, question, limit),
    ).fetchall()


def hybrid_search(conn, question: str, limit: int = 5):
    v_rows = vector_search(conn, question, limit=20)
    k_rows = keyword_search(conn, question, limit=20)
    by_id = {r.id: r for r in v_rows + k_rows}
    merged_ids = rrf([r.id for r in v_rows], [r.id for r in k_rows])[:limit]
    return [by_id[cid] for cid in merged_ids if cid in by_id]


if __name__ == "__main__":
    q = "Fatura ödeme süresi kaç gündür?"
    conn = psycopg.connect(DATABASE_URL, row_factory=namedtuple_row)
    register_vector(conn)

    print("=== Vektör Arama (Top 3) ===")
    for r in vector_search(conn, q, limit=3):
        print(f"chunk_id={r.id} doc_id={r.doc_id} dist={r.distance:.4f} -> {r.content[:70]}...")

    print("\n=== Hibrit Arama (Top 3) ===")
    for r in hybrid_search(conn, q, limit=3):
        print(f"chunk_id={r.id} doc_id={r.doc_id} -> {r.content[:70]}...")

    conn.close()

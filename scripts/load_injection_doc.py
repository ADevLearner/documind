import os
from pathlib import Path

import numpy as np
import psycopg
import requests
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from documind.rag import chunk

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
DATABASE_URL = os.environ["DATABASE_URL"]
EMBED_MODEL = os.getenv("CF_EMBED_MODEL", "@cf/baai/bge-base-en-v1.5")


def main() -> None:
    path = Path("sample-docs/injection-test.txt")
    text = path.read_text(encoding="utf-8")
    parts = chunk(text)

    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{EMBED_MODEL}"
    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {API_TOKEN}"},
        json={"text": parts},
        timeout=30,
    )
    resp.raise_for_status()
    vecs = resp.json()["result"]["data"]

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        existing = conn.execute(
            "SELECT id FROM documents WHERE title = %s", ("injection-test",)
        ).fetchone()
        if existing:
            doc_id = existing[0]
            conn.execute("DELETE FROM chunks WHERE doc_id = %s", (doc_id,))
        else:
            row = conn.execute(
                "INSERT INTO documents (title, text) VALUES (%s, %s) RETURNING id",
                ("injection-test", text),
            ).fetchone()
            doc_id = row[0]

        for p, v in zip(parts, vecs):
            conn.execute(
                "INSERT INTO chunks (doc_id, page, content, embedding) VALUES (%s, 1, %s, %s)",
                (doc_id, p, np.array(v, dtype=np.float32)),
            )
        conn.commit()
        print("Yüklendi doc_id:", doc_id)


if __name__ == "__main__":
    main()

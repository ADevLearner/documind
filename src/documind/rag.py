from typing import Any, Callable, cast
import json
import os
import re
from pathlib import Path

import numpy as np
import psycopg
import requests
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg.rows import namedtuple_row
from pydantic import BaseModel

load_dotenv()

ACCOUNT_ID = (
    os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    or os.environ.get("CF_ACCOUNT_ID", "").strip()
)
API_TOKEN = (
    os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    or os.environ.get("CF_API_TOKEN", "").strip()
    or os.environ.get("CLOUDFLARE_API_KEY", "").strip()
)
if not ACCOUNT_ID or not API_TOKEN:
    raise RuntimeError(
        "Cloudflare Workers AI için CLOUDFLARE_ACCOUNT_ID ve CLOUDFLARE_API_TOKEN gerekli."
    )
DATABASE_URL = os.environ["DATABASE_URL"]

CHAT_MODEL = (
    os.environ.get("CLOUDFLARE_AI_MODEL", "").strip()
    or os.environ.get("CF_AI_MODEL", "").strip()
    or os.environ.get("CF_MODEL", "").strip()
    or "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
)
EMBED_MODEL = (
    os.environ.get("CLOUDFLARE_EMBED_MODEL", "").strip()
    or os.environ.get("CF_EMBED_MODEL", "").strip()
    or "@cf/baai/bge-base-en-v1.5"
)

SYSTEM = "Yalnızca verilen belgelere dayanarak cevap ver. Bulamazsan 'Belgelerde yok' de."
TEMPLATE = Path("prompts/answer.md").read_text(encoding="utf-8")

ANSWER_JSON_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "answer_response",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "answer": {"type": "string"},
                "sources": {
                    "type": "array",
                    "items": {"type": "integer"},
                },
            },
            "required": ["answer", "sources"],
            "additionalProperties": False,
        },
    },
}

conn = psycopg.connect(DATABASE_URL, row_factory=namedtuple_row)
register_vector(conn)


class Answer(BaseModel):
    answer: str
    sources: list[int]


def chunk(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i : i + size]) for i in range(0, len(words), step)]


def rrf(*rankings: list[int], k: int = 60) -> list[int]:
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking):
            score[item] = score.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(score, key=lambda item: score[item], reverse=True)


def embed_query(q: str) -> np.ndarray:
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{EMBED_MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, json={"text": [q]}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success", False):
        raise RuntimeError(f"Workers AI embedding hatası: {data}")
    return np.array(data["result"]["data"][0], dtype=np.float32)


def vector_search(q: str, k: int = 20):
    qv = embed_query(q)
    return conn.execute(
        """
        SELECT id, doc_id, page, content
        FROM chunks
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        (qv, k),
    ).fetchall()


def keyword_search(q: str, k: int = 20):
    return conn.execute(
        """
        SELECT id, doc_id, page, content
        FROM chunks
        WHERE to_tsvector('simple', content) @@ plainto_tsquery('simple', %s)
        ORDER BY ts_rank(to_tsvector('simple', content), plainto_tsquery('simple', %s)) DESC
        LIMIT %s
        """,
        (q, q, k),
    ).fetchall()


def hybrid_search(q: str, k: int = 20):
    v, w = vector_search(q, k), keyword_search(q, k)
    by_id = {r.id: r for r in v + w}
    return [by_id[i] for i in rrf([r.id for r in v], [r.id for r in w])[:k]]


def rerank(q: str, cands, k: int = 5):
    return list(cands)[:k]


def parse_answer_json(raw: str) -> dict:
    cleaned = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
    candidate = fenced.group(1).strip() if fenced else cleaned

    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = candidate[start : end + 1]

    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        sanitized = candidate.replace("\r\n", "\\n").replace("\n", "\\n")
        try:
            return json.loads(sanitized)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON ayrıştırılamadı ({exc}). Ham metin:\n{raw}") from exc


def validate_citations(answer_text: str, top_chunks) -> None:
    valid = {f"{c.doc_id}:{c.page}" for c in top_chunks}
    cited = set(re.findall(r"\[(\d+:\d+)\]", answer_text))
    assert cited <= valid, f"Geçersiz veya uydurma kaynak etiketi bulundu: {cited - valid}"


def history(session_id: str, n: int = 10) -> list[dict]:
    rows = conn.execute(
        """
        SELECT role, content
        FROM messages
        WHERE session_id = %s
        ORDER BY id DESC
        LIMIT %s
        """,
        (session_id, n),
    ).fetchall()
    return [{"role": cast(Any, r).role, "content": cast(Any, r).content} for r in reversed(rows)]


def save_turn(session_id: str, question: str, answer: str) -> None:
    with conn.transaction():
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (%s, 'user', %s)",
            (session_id, question),
        )
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (%s, 'assistant', %s)",
            (session_id, answer),
        )


def _call_chat_model(
    prompt: str,
    use_schema: bool = True,
    session_id: str | None = None,
) -> dict | str:
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{CHAT_MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }

    past = history(session_id) if session_id else []
    messages = [
        {"role": "system", "content": SYSTEM},
        *past,
        {"role": "user", "content": prompt},
    ]

    payload: dict = {
        "messages": messages,
        "max_tokens": 500,
        "temperature": 0.1,
    }
    if use_schema:
        payload["response_format"] = ANSWER_JSON_SCHEMA

    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success", False):
        raise RuntimeError(f"Workers AI model hatası: {data}")
    return data.get("result", {}).get("response", "")


def generate(
    question: str,
    top_chunks,
    session_id: str | None = None,
) -> Answer:
    context = "\n".join(f"[{c.doc_id}:{c.page}] {c.content}" for c in top_chunks)
    prompt = TEMPLATE.replace("{context}", context).replace("{question}", question)

    raw_out = _call_chat_model(prompt, use_schema=True, session_id=session_id)
    if isinstance(raw_out, dict):
        parsed = raw_out
    else:
        try:
            parsed = parse_answer_json(str(raw_out))
        except ValueError:
            retry_out = _call_chat_model(prompt, use_schema=False, session_id=session_id)
            parsed = (
                retry_out
                if isinstance(retry_out, dict)
                else parse_answer_json(str(retry_out))
            )

    result = Answer.model_validate(parsed)
    validate_citations(result.answer, top_chunks)

    answer_clean = result.answer.strip().lower()
    cited_docs = sorted(
        {int(tag.split(":")[0]) for tag in re.findall(r"\[(\d+:\d+)\]", result.answer)}
    )
    if answer_clean.startswith("belgelerde yok"):
        result = Answer(answer="Belgelerde yok", sources=[])
    elif cited_docs:
        valid_doc_ids = {c.doc_id for c in top_chunks}
        merged_sources = [d for d in cited_docs if d in valid_doc_ids]
        if merged_sources:
            result = Answer(answer=result.answer, sources=merged_sources)

    if session_id:
        save_turn(session_id, question, result.answer)

    return result


def ask(question: str, session_id: str | None = None) -> Answer:
    top5 = rerank(question, hybrid_search(question), k=5)
    return generate(question, top5, session_id=session_id)


def get_document(doc_id: int):
    return conn.execute("SELECT id, title, text FROM documents WHERE id = %s", (doc_id,)).fetchone()


TOOLS: dict[str, Callable[..., Any]] = {
    "get_document": lambda id: get_document(id).text,
    "search_documents": lambda query: [c.content for c in hybrid_search(query)[:5]],
}
ALLOWED: dict[str, set[str]] = {
    "viewer": {"search_documents", "get_document"},
    "admin": {"search_documents", "get_document", "delete_document"},
}


def call_tool(role: str, name: str, args: dict):
    allowed = ALLOWED.get(role, set())
    if name not in allowed:
        raise PermissionError(f"{role} rolü '{name}' aracını kullanamaz")
    if name not in TOOLS:
        raise KeyError(f"Tanımsız araç: {name}")
    return TOOLS[name](**cast(dict[str, Any], args))

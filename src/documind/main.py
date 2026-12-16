from typing import Any, cast
from datetime import datetime
import json
import logging
import os
import sys
import time
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field
import psycopg
from psycopg.rows import namedtuple_row
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from documind.rag import Answer, ask

logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(message)s")
log = logging.getLogger("documind")

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="DocuMind API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, cast(Any, _rate_limit_exceeded_handler))


@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    latency_s = round(time.perf_counter() - t0, 3)
    log.info(
        json.dumps(
            {
                "event": "http_request",
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "latency_s": latency_s,
            }
        )
    )
    return response


def check_key(key: str) -> None:
    expected = os.environ.get("API_KEY")
    if not expected or key != expected:
        raise HTTPException(status_code=401, detail="Geçersiz anahtar")


class DocumentIn(BaseModel):
    title: str = Field(min_length=1)
    text: str


class Document(DocumentIn):
    id: int
    created_at: datetime


class AskIn(BaseModel):
    question: str
    session_id: str | None = None


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.post("/documents", status_code=201, response_model=Document)
def create_document(doc: DocumentIn, x_api_key: str = Header()) -> Document:
    check_key(x_api_key)
    db_url = os.environ["DATABASE_URL"]
    with psycopg.connect(db_url, row_factory=namedtuple_row) as conn:
        row = conn.execute(
            """
            INSERT INTO documents (title, text)
            VALUES (%s, %s)
            RETURNING id, title, text, created_at
            """,
            (doc.title, doc.text),
        ).fetchone()
        conn.commit()
    if row is None:

        raise RuntimeError("Kayıt oluşturulduktan sonra satır dönmedi")

    doc_row = cast(Any, row)

    return Document(

        id=doc_row.id,

        title=doc_row.title,

        text=doc_row.text,

        created_at=doc_row.created_at,

    )


@app.get("/documents", response_model=list[Document])
def list_documents(x_api_key: str = Header()) -> list[Document]:
    check_key(x_api_key)
    db_url = os.environ["DATABASE_URL"]
    with psycopg.connect(db_url, row_factory=namedtuple_row) as conn:
        rows = conn.execute(
            """
            SELECT id, title, text, created_at
            FROM documents
            ORDER BY id ASC
            """
        ).fetchall()
    return [
        Document(

            id=cast(Any, r).id,

            title=cast(Any, r).title,

            text=cast(Any, r).text,

            created_at=cast(Any, r).created_at,

        )

        for r in rows
    ]


@app.post("/ask", response_model=Answer)
@limiter.limit("20/minute")
def ask_endpoint(request: Request, body: AskIn, x_api_key: str = Header()) -> Answer:
    check_key(x_api_key)
    return ask(body.question, session_id=body.session_id)

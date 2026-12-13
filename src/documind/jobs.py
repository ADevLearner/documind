from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Any, Callable, Iterator

MAX_ATTEMPTS = 3


@contextmanager
def _isolated_tx(conn: Any) -> Iterator[None]:
    """Hem psycopg hem sqlite3 bağlantıları için izole işlem bloğu sağlar."""
    if hasattr(conn, "transaction"):
        with conn.transaction():
            yield
        return

    if isinstance(conn, sqlite3.Connection):
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        return

    try:
        yield
        if hasattr(conn, "commit"):
            conn.commit()
    except Exception:
        if hasattr(conn, "rollback"):
            conn.rollback()
        raise


def run_job_queue(
    conn: Any,
    summarize_fn: Callable[[int], str],
    max_attempts: int = MAX_ATTEMPTS,
    placeholder: str = "%s",
) -> dict[str, int]:
    """Bekleyen işleri işler; hata alan işi ayrı işlem bloğunda yönetir ve max_attempts sonunda 'failed' yapar."""
    done_count = 0
    failed_count = 0
    is_sqlite = isinstance(conn, sqlite3.Connection) or placeholder == "?"

    while True:
        with _isolated_tx(conn):
            if is_sqlite:
                row = conn.execute(
                    f"""
                    SELECT doc_id, attempts FROM jobs
                    WHERE status = 'pending' AND attempts < {placeholder}
                    ORDER BY doc_id
                    LIMIT 1
                    """,
                    (max_attempts,),
                ).fetchone()
                if row:
                    doc_id, prev_attempts = int(row[0]), int(row[1])
                    attempts = prev_attempts + 1
                    conn.execute(
                        f"UPDATE jobs SET status = 'running', attempts = {placeholder} WHERE doc_id = {placeholder}",
                        (attempts, doc_id),
                    )
                else:
                    doc_id = None
                    attempts = 0
            else:
                row = conn.execute(
                    f"""
                    UPDATE jobs
                    SET status = 'running', attempts = attempts + 1
                    WHERE doc_id = (
                        SELECT doc_id FROM jobs
                        WHERE status = 'pending' AND attempts < {placeholder}
                        LIMIT 1 FOR UPDATE SKIP LOCKED
                    )
                    RETURNING doc_id, attempts
                    """,
                    (max_attempts,),
                ).fetchone()
                if row:
                    doc_id, attempts = int(row[0]), int(row[1])
                else:
                    doc_id = None
                    attempts = 0

        if doc_id is None:
            break

        try:
            with _isolated_tx(conn):
                summary = summarize_fn(doc_id)
                conn.execute(
                    f"UPDATE documents SET summary = {placeholder} WHERE id = {placeholder}",
                    (summary, doc_id),
                )
                conn.execute(
                    f"UPDATE jobs SET status = 'done', error = NULL WHERE doc_id = {placeholder}",
                    (doc_id,),
                )
            done_count += 1
        except Exception as exc:
            next_status = "failed" if attempts >= max_attempts else "pending"
            with _isolated_tx(conn):
                conn.execute(
                    f"UPDATE jobs SET status = {placeholder}, error = {placeholder} WHERE doc_id = {placeholder}",
                    (next_status, str(exc), doc_id),
                )
            if next_status == "failed":
                failed_count += 1

    return {"done": done_count, "failed": failed_count}

from __future__ import annotations

import json
from typing import Any, Callable

from pydantic import BaseModel


class Handoff(BaseModel):
    next_agent: str  # "researcher" | "writer" | "checker" | "done" | "needs_human"
    notes: str
    draft: str = ""


def _format_notes(hits: list[Any]) -> str:
    lines: list[str] = []
    for h in hits:
        if isinstance(h, dict):
            doc_id = h.get("doc_id", "?")
            page = h.get("page", "?")
            content = h.get("content") or h.get("text") or ""
        else:
            doc_id = getattr(h, "doc_id", "?")
            page = getattr(h, "page", "?")
            content = getattr(h, "content", "") or getattr(h, "text", "")
        lines.append(f"[{doc_id}:{page}] {content}".strip())
    return "\n".join(lines)


def _parse_checker_response(raw: str) -> tuple[bool, list[str]]:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    try:
        data = json.loads(text)
        ok = bool(data.get("ok", False))
        problems = [str(p) for p in data.get("problems", [])]
        return ok, problems
    except Exception:
        lower = text.lower()
        ok = '"ok": true' in lower or '"ok":true' in lower
        return ok, [] if ok else [text or "Denetim başarısız"]


def research_pipeline(
    question: str,
    search_fn: Callable[[str], list[Any]],
    llm_fn: Callable[[str, str], str],
    max_attempts: int = 3,
) -> dict[str, Any]:
    """Araştırmacı -> Yazar -> Denetçi hattını en fazla 3 yazma/denetleme turu (range(9)) ile yürütür."""
    state = Handoff(next_agent="researcher", notes="")
    handoffs = 0
    feedback = ""
    attempts = 0

    for _ in range(9):  # en fazla 3 tur (araştır -> yaz -> denetle)
        if state.next_agent == "researcher":
            hits = search_fn(question)
            notes = _format_notes(hits)
            handoffs += 1
            state = Handoff(next_agent="writer", notes=notes)

        elif state.next_agent == "writer":
            attempts += 1
            writer_sys = "Yalnızca notlara dayanarak kısa, doğru yanıt yaz ve kaynak etiketlerini [doc_id:page] biçiminde ekle."
            writer_user = f"Soru: {question}\n\nNotlar:\n{state.notes}"
            if feedback:
                writer_user += f"\n\nÖnceki denetim notu (düzelt): {feedback}"
            draft = llm_fn(writer_sys, writer_user)
            handoffs += 1
            state = Handoff(next_agent="checker", notes=state.notes, draft=draft)

        elif state.next_agent == "checker":
            checker_sys = 'Taslağı notlara göre doğrula ve yalnızca JSON döndür: {"ok": true|false, "problems": [...]}.'
            checker_user = f"Soru: {question}\n\nNotlar:\n{state.notes}\n\nTaslak:\n{state.draft}"
            verdict_raw = llm_fn(checker_sys, checker_user)
            ok, problems = _parse_checker_response(verdict_raw)
            if ok:
                return {"status": "ok", "answer": state.draft, "handoffs": handoffs}
            if attempts >= max_attempts:
                return {"status": "needs_human", "answer": state.draft, "handoffs": handoffs}
            handoffs += 1
            feedback = "; ".join(problems) if problems else "Kaynak veya doğruluk hatası"
            state = Handoff(next_agent="writer", notes=state.notes, draft=state.draft)

    return {"status": "needs_human", "answer": state.draft, "handoffs": handoffs}

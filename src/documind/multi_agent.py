from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RetrievedChunk:
    doc_id: int
    page: int
    content: str


@dataclass(frozen=True)
class MultiAgentResult:
    answer: str
    sources: list[int]
    verified: bool
    trace: list[str]


def retriever_agent(
    question: str,
    search_fn: Callable[[str], list[RetrievedChunk]],
) -> list[RetrievedChunk]:
    """Araştırmacı agent: soruyla ilgili belge parçalarını getirir."""
    cleaned = question.strip()
    if not cleaned:
        return []
    return search_fn(cleaned)


def synthesizer_agent(
    question: str,
    chunks: list[RetrievedChunk],
    generate_fn: Callable[[str, str], tuple[str, list[int]]],
) -> tuple[str, list[int]]:
    """Yanıtlayıcı agent: getirilen parçalara dayalı taslak cevap ve kaynak üretir."""
    if not chunks:
        return "Belgelerde yok", []
    context = "\n".join(f"[{c.doc_id}:{c.page}] {c.content}" for c in chunks)
    return generate_fn(question, context)


def verifier_agent(
    answer: str,
    sources: list[int],
    chunks: list[RetrievedChunk],
) -> tuple[str, list[int], bool]:
    """Denetçi agent: kaynak tutarlılığını ve çıktı güvenliğini doğrular."""
    allowed_ids = {c.doc_id for c in chunks}
    lowered = answer.lower()

    if "http://" in lowered or "https://" in lowered:
        return "Belgelerde yok", [], False

    if not sources:
        if "belgelerde yok" in lowered:
            return "Belgelerde yok", [], True
        return "Belgelerde yok", [], False

    if not set(sources).issubset(allowed_ids):
        return "Belgelerde yok", [], False

    unique_sources = sorted(set(sources))
    return answer.strip(), unique_sources, True


def run_multi_agent(
    question: str,
    search_fn: Callable[[str], list[RetrievedChunk]],
    generate_fn: Callable[[str, str], tuple[str, list[int]]],
) -> MultiAgentResult:
    """Araştırmacı -> Yanıtlayıcı -> Denetçi çoklu agent akışını çalıştırır."""
    trace: list[str] = []

    chunks = retriever_agent(question, search_fn)
    trace.append(f"retriever:{len(chunks)}")

    draft_answer, draft_sources = synthesizer_agent(question, chunks, generate_fn)
    trace.append(f"synthesizer:{len(draft_sources)}")

    final_answer, final_sources, verified = verifier_agent(
        draft_answer, draft_sources, chunks
    )
    trace.append(f"verifier:{'ok' if verified else 'blocked'}")

    return MultiAgentResult(
        answer=final_answer,
        sources=final_sources,
        verified=verified,
        trace=trace,
    )

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScaleEstimate:
    documents: int
    estimated_chunks: int
    raw_vector_gib: float
    recommended_workers: int
    estimated_monthly_query_cost_usd: float


def estimate_1m_scale(
    documents: int = 1_000_000,
    chunks_per_doc: int = 5,
    embedding_dim: int = 1024,
    daily_queries: int = 10_000,
    cost_per_1k_queries_usd: float = 0.50,
) -> ScaleEstimate:
    """1 milyon belge ve günlük sorgu hacmi için kaba kapasite/maliyet tahmini üretir."""
    if documents <= 0:
        raise ValueError("documents pozitif bir tam sayı olmalıdır.")
    if chunks_per_doc <= 0:
        raise ValueError("chunks_per_doc pozitif bir tam sayı olmalıdır.")
    if embedding_dim <= 0:
        raise ValueError("embedding_dim pozitif bir tam sayı olmalıdır.")
    if daily_queries < 0:
        raise ValueError("daily_queries negatif olamaz.")

    total_chunks = documents * chunks_per_doc
    # Her float32 değer 4 bayt; 1 GiB = 1024^3 bayt
    raw_bytes = total_chunks * embedding_dim * 4
    raw_vector_gib = round(raw_bytes / (1024**3), 2)

    # Her 250.000 belge için en az 2 işçi olacak şekilde alt/üst sınırla ölçekle
    workers = max(2, min(32, (documents // 250_000) * 2))

    monthly_queries = daily_queries * 30
    monthly_cost = round((monthly_queries / 1000.0) * cost_per_1k_queries_usd, 2)

    return ScaleEstimate(
        documents=documents,
        estimated_chunks=total_chunks,
        raw_vector_gib=raw_vector_gib,
        recommended_workers=workers,
        estimated_monthly_query_cost_usd=monthly_cost,
    )

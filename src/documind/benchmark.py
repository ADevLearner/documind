from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any, Callable

from documind.eval_local import score_case


@dataclass(frozen=True)
class ModelCandidate:
    name: str
    input_price_per_1m: float
    output_price_per_1m: float
    runner: Callable[[str], tuple[dict[str, Any], int, int]]


@dataclass(frozen=True)
class BenchmarkSummary:
    model: str
    total_cases: int
    accuracy: float
    source_accuracy: float
    avg_latency_ms: float
    cost_per_1k_usd: float


def estimate_call_cost_usd(
    input_tokens: int,
    output_tokens: int,
    input_price_per_1m: float,
    output_price_per_1m: float,
) -> float:
    """Tek çağrı için token bazlı USD maliyetini hesaplar."""
    in_cost = (max(0, input_tokens) / 1_000_000) * input_price_per_1m
    out_cost = (max(0, output_tokens) / 1_000_000) * output_price_per_1m
    return in_cost + out_cost


def benchmark_models(
    cases: list[dict[str, Any]],
    candidates: list[ModelCandidate],
) -> list[BenchmarkSummary]:
    """Aday modelleri aynı test seti üzerinde hız, maliyet ve doğrulukla kıyaslar."""
    if not cases:
        raise ValueError("Karşılaştırma için en az bir test sorusu gerekli.")

    summaries: list[BenchmarkSummary] = []
    for candidate in candidates:
        correct_count = 0
        source_ok_count = 0
        latencies_ms: list[float] = []
        costs_usd: list[float] = []

        for case in cases:
            t0 = time.perf_counter()
            raw_result, in_tok, out_tok = candidate.runner(str(case["question"]))
            elapsed_ms = (time.perf_counter() - t0) * 1000.0

            scores = score_case(case, raw_result)
            if scores["valid_json"] and scores["contains_expected"] and scores["has_source"]:
                correct_count += 1
            if scores["has_source"]:
                source_ok_count += 1

            latencies_ms.append(elapsed_ms)
            costs_usd.append(
                estimate_call_cost_usd(
                    in_tok,
                    out_tok,
                    candidate.input_price_per_1m,
                    candidate.output_price_per_1m,
                )
            )

        n = len(cases)
        summaries.append(
            BenchmarkSummary(
                model=candidate.name,
                total_cases=n,
                accuracy=round(correct_count / n, 4),
                source_accuracy=round(source_ok_count / n, 4),
                avg_latency_ms=round(sum(latencies_ms) / n, 2),
                cost_per_1k_usd=round((sum(costs_usd) / n) * 1000.0, 4),
            )
        )

    return summaries


def render_markdown_report(summaries: list[BenchmarkSummary]) -> str:
    """Karşılaştırma özetlerini Markdown tablosu olarak biçimlendirir."""
    lines = [
        "| Model | Doğruluk | Kaynak Doğru | Ort. Süre (ms) | 1.000 Soru Maliyeti ($) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for s in summaries:
        lines.append(
            f"| {s.model} | %{s.accuracy * 100:.1f} | %{s.source_accuracy * 100:.1f} "
            f"| {s.avg_latency_ms:.2f} | ${s.cost_per_1k_usd:.4f} |"
        )
    return "\n".join(lines)

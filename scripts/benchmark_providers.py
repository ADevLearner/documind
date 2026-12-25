from __future__ import annotations

import argparse
import json
import os
import statistics
import time
from pathlib import Path
from typing import Any

from documind.llm_router import ask_llm

DEFAULT_QUESTIONS = Path("evals/questions.jsonl")
DEFAULT_PROVIDERS = ("cloudflare", "anthropic", "openai")


def has_credentials(provider: str) -> bool:
    if provider == "cloudflare":
        acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID") or os.environ.get("CF_ACCOUNT_ID")
        tok = os.environ.get("CLOUDFLARE_API_TOKEN") or os.environ.get("CF_API_TOKEN")
        return bool(acct and tok)
    if provider == "anthropic":
        return bool(os.environ.get("ANTHROPIC_API_KEY"))
    if provider == "openai":
        return bool(os.environ.get("OPENAI_API_KEY"))
    return False


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((p / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def bench_provider(provider: str, questions: list[str]) -> dict[str, Any]:
    if not has_credentials(provider):
        return {"provider": provider, "status": "skipped_missing_env", "samples": 0}

    latencies: list[float] = []
    errors = 0
    for q in questions:
        t0 = time.perf_counter()
        try:
            ask_llm(q, provider=provider)
            latencies.append(time.perf_counter() - t0)
        except Exception:
            errors += 1

    return {
        "provider": provider,
        "status": "ok" if latencies else "error",
        "samples": len(latencies),
        "errors": errors,
        "p50_s": round(statistics.median(latencies), 3) if latencies else None,
        "p95_s": round(percentile(latencies, 95), 3) if latencies else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 5 provider latency benchmark")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true", help="Only check credential status")
    args = parser.parse_args()

    lines = args.questions.read_text(encoding="utf-8").splitlines()
    qs = [json.loads(line)["question"] for line in lines if line.strip()][: args.limit]

    results = []
    for provider in DEFAULT_PROVIDERS:
        if args.dry_run:
            status = "ready" if has_credentials(provider) else "skipped_missing_env"
            results.append({"provider": provider, "status": status, "samples": 0})
        else:
            results.append(bench_provider(provider, qs))

    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

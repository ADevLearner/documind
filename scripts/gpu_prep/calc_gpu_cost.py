def cost_for_1000_answers(
    avg_tokens_per_answer: float,
    tokens_per_sec: float,
    gpu_hourly_usd: float,
    utilization: float = 1.0,
) -> float:
    total_tokens = 1000 * avg_tokens_per_answer
    compute_hours = (total_tokens / tokens_per_sec) / 3600.0
    effective_hours = compute_hours / max(utilization, 1e-6)
    return round(effective_hours * gpu_hourly_usd, 4)


if __name__ == "__main__":
    print("Örnek (250 token/cevap, 80 tok/sn, $1.20/saat, %100 kullanım):",
          cost_for_1000_answers(250, 80, 1.20, 1.0), "USD")

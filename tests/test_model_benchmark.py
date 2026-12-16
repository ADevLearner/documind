import pytest

from documind.benchmark import (
    ModelCandidate,
    benchmark_models,
    estimate_call_cost_usd,
    render_markdown_report,
)


def test_estimate_call_cost_usd():
    cost = estimate_call_cost_usd(
        input_tokens=1_000,
        output_tokens=200,
        input_price_per_1m=0.50,
        output_price_per_1m=1.50,
    )
    assert cost == pytest.approx(0.0008)


def test_benchmark_models_and_markdown_report():
    cases = [
        {"question": "Ödeme süresi kaç gün?", "expected": "30 gün", "source_doc": 2},
        {"question": "Kuruluş yılı nedir?", "expected": "Belgelerde yok", "source_doc": None},
    ]

    fast_model = ModelCandidate(
        name="llama-3.3-70b-fast",
        input_price_per_1m=0.20,
        output_price_per_1m=0.40,
        runner=lambda q: (
            ({"answer": "30 gün içinde ödenir.", "sources": [2]}, 400, 30)
            if "Ödeme" in q
            else ({"answer": "Yanlış tahmin", "sources": [1]}, 400, 20)
        ),
    )

    accurate_model = ModelCandidate(
        name="claude-sonnet-4-5",
        input_price_per_1m=3.00,
        output_price_per_1m=15.00,
        runner=lambda q: (
            ({"answer": "Fatura süresi 30 gündür.", "sources": [2]}, 450, 35)
            if "Ödeme" in q
            else ({"answer": "Belgelerde yok", "sources": []}, 450, 15)
        ),
    )

    results = benchmark_models(cases, [fast_model, accurate_model])
    assert len(results) == 2
    assert results[0].accuracy == 0.5
    assert results[1].accuracy == 1.0
    assert results[1].cost_per_1k_usd > results[0].cost_per_1k_usd

    report = render_markdown_report(results)
    assert "| llama-3.3-70b-fast | %50.0 |" in report
    assert "| claude-sonnet-4-5 | %100.0 |" in report


def test_benchmark_rejects_empty_cases():
    candidate = ModelCandidate("m", 0.1, 0.2, lambda q: ({"answer": "", "sources": []}, 1, 1))
    with pytest.raises(ValueError):
        benchmark_models([], [candidate])

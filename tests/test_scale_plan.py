import pytest

from documind.scale_plan import estimate_1m_scale


def test_estimate_default_1m_documents():
    est = estimate_1m_scale()
    assert est.documents == 1_000_000
    assert est.estimated_chunks == 5_000_000
    assert est.raw_vector_gib > 18.0
    assert est.recommended_workers == 8
    assert est.estimated_monthly_query_cost_usd == pytest.approx(150.0)


def test_estimate_invalid_inputs():
    with pytest.raises(ValueError):
        estimate_1m_scale(documents=0)
    with pytest.raises(ValueError):
        estimate_1m_scale(daily_queries=-1)

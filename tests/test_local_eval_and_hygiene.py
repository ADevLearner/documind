import json
from pathlib import Path
from documind.eval_local import score_case, summarize_error_tags


def test_rule_based_scoring_and_error_tags():
    case_doc = {"question": "Fatura süresi?", "expected": "30 gün", "source_doc": 2}
    good_res = {"answer": "Ödeme süresi 30 gündür [2:1].", "sources": [2]}
    scored = score_case(case_doc, good_res)
    assert scored == {"valid_json": True, "has_source": True, "contains_expected": True}

    case_missing = {"question": "Kuruluş yılı?", "expected": "Belgelerde yok", "source_doc": None}
    bad_missing_res = {"answer": "Belgelerde yok", "sources": [1]}
    assert score_case(case_missing, bad_missing_res)["has_source"] is False

    reviewed = [
        {"error_tag": "arama"},
        {"error_tag": "arama"},
        {"error_tag": "istem"},
        {"error_tag": "veri"},
    ]
    summary = summarize_error_tags(reviewed)
    assert summary["arama"] == 2
    assert summary["istem"] == 1
    assert summary["model"] == 0
    assert summary["veri"] == 1


def test_dockerignore_excludes_sensitive_and_local_paths():
    root = Path(__file__).resolve().parents[1]
    dockerignore_path = root / ".dockerignore"
    assert dockerignore_path.exists(), ".dockerignore dosyası bulunamadı"

    lines = {
        line.strip()
        for line in dockerignore_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    for required in (".env", ".git", ".venv"):
        assert required in lines, f"{required} .dockerignore içinde olmalı"


def test_score_case_invalid_or_mismatched_results():
    assert score_case({"expected": "30 gün", "source_doc": 2}, None) == {
        "valid_json": False,
        "has_source": False,
        "contains_expected": False,
    }
    assert score_case({"expected": "30 gün", "source_doc": 2}, {"answer": "Farklı", "sources": [2]})[
        "contains_expected"
    ] is False
    assert score_case({"expected": "30 gün", "source_doc": 2}, {"answer": "30 gün", "sources": [True]})[
        "valid_json"
    ] is False


def test_summarize_error_tags_unknown_raises_value_error():
    import pytest

    with pytest.raises(ValueError):
        summarize_error_tags([{"error_tag": "bilinmeyen"}])


def test_container_hardening_and_healthcheck_hygiene():
    root = Path(__file__).resolve().parents[1]
    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:" in dockerfile
    assert "USER appuser" in dockerfile
    assert "uvicorn" in dockerfile

    compose = (root / "docker-compose.yml").read_text(encoding="utf-8")
    assert "pg_isready" in compose
    assert "service_healthy" in compose

    env_example = (root / ".env.example").read_text(encoding="utf-8")
    assert "API_KEY=" in env_example
    assert "DATABASE_URL=" in env_example

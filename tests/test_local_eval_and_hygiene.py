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

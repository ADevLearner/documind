from collections import Counter
from typing import Any

VALID_ERROR_TAGS = ("arama", "istem", "model", "veri")


def score_case(case: dict[str, Any], result: dict[str, Any] | None) -> dict[str, bool]:
    """Kural tabanlı puanlama: valid_json, has_source ve contains_expected."""
    if not isinstance(result, dict):
        return {
            "valid_json": False,
            "has_source": False,
            "contains_expected": False,
        }

    answer = str(result.get("answer", ""))
    sources = result.get("sources")
    valid_sources = isinstance(sources, list) and all(
        not isinstance(s, bool) and isinstance(s, int) for s in sources
    )

    expected_doc = case.get("source_doc")
    if expected_doc is None:
        has_source = valid_sources and len(sources) == 0
    else:
        has_source = valid_sources and expected_doc in sources

    expected_text = str(case.get("expected", "")).lower()
    contains_expected = bool(expected_text) and expected_text in answer.lower()

    return {
        "valid_json": isinstance(answer, str) and valid_sources,
        "has_source": has_source,
        "contains_expected": contains_expected,
    }


def summarize_error_tags(items: list[dict[str, Any]]) -> dict[str, int]:
    """Hatalı/düşük puanlı kayıtları arama, istem, model ve veri etiketlerine göre sayar."""
    counts = Counter({tag: 0 for tag in VALID_ERROR_TAGS})
    for item in items:
        tag = item.get("error_tag")
        if tag is None:
            continue
        if tag not in counts:
            raise ValueError(f"Bilinmeyen error_tag: {tag!r}")
        counts[tag] += 1
    return dict(counts)

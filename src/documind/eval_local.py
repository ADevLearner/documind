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
    raw_sources = result.get("sources")
    sources: list[int] | None = None
    if isinstance(raw_sources, list) and all(
        not isinstance(s, bool) and isinstance(s, int) for s in raw_sources
    ):
        sources = raw_sources

    valid_sources = sources is not None
    expected_doc = case.get("source_doc")

    if sources is None:
        has_source = False
    elif expected_doc is None:
        has_source = len(sources) == 0
    else:
        has_source = expected_doc in sources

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

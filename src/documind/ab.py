import hashlib
import json
from pathlib import Path
from scipy.stats import chi2_contingency

def variant(user_id: str) -> str:
    digest = int(hashlib.sha256(user_id.encode("utf-8")).hexdigest(), 16)
    return "new" if digest % 2 == 0 else "old"


def append_review_case(
    jsonl_path: str | Path,
    question: str,
    expected: str,
    source_doc: int | None,
    error_tag: str,
) -> dict:
    row = {
        "question": question,
        "expected": expected,
        "source_doc": source_doc,
        "error_tag": error_tag,
    }
    with open(jsonl_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def significance_test(
    like_new: int,
    dislike_new: int,
    like_old: int,
    dislike_old: int,
    min_per_group: int = 100,
    alpha: float = 0.05,
) -> dict:
    total_new = like_new + dislike_new
    total_old = like_old + dislike_old
    enough_data = total_new >= min_per_group and total_old >= min_per_group

    table = [[like_new, dislike_new], [like_old, dislike_old]]
    chi2, p_value, dof, _ = chi2_contingency(table)

    return {
        "chi2": round(float(chi2), 4),
        "p_value": round(float(p_value), 6),
        "dof": int(dof),
        "enough_data": enough_data,
        "significant": bool(enough_data and p_value < alpha),
    }

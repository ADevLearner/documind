import json
import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parents[1])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from documind.ab import significance_test
from scripts.gpu_prep.validate_datasets import validate_dpo_rows, validate_sft_rows


def test_significance_test_respects_sample_size_and_p_value():
    small_sample = significance_test(10, 2, 3, 9, min_per_group=100)
    assert small_sample["enough_data"] is False
    assert small_sample["significant"] is False

    strong_diff = significance_test(180, 20, 110, 90, min_per_group=100)
    assert strong_diff["enough_data"] is True
    assert strong_diff["p_value"] < 0.05
    assert strong_diff["significant"] is True


def test_sft_and_dpo_validators():
    valid_sft = [
        {
            "messages": [
                {"role": "user", "content": "İzin kaç gün?"},
                {"role": "assistant", "content": json.dumps({"answer": "14 iş günü", "sources": [1]})},
            ]
        }
    ]
    assert validate_sft_rows(valid_sft) == []

    bad_dpo = [{"prompt": "Soru", "chosen": "Aynı cevap", "rejected": "Aynı cevap"}]
    assert len(validate_dpo_rows(bad_dpo)) == 1

import json
import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parents[1])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from scripts.gpu_prep.calc_gpu_cost import cost_for_1000_answers
from scripts.gpu_prep.make_train import build_training_rows


def test_build_training_rows_and_cost():
    cases = [
        {"question": "İzin kaç gün?", "expected": "14 iş günü", "source_doc": 1},
        {"question": "Kuruluş yılı?", "expected": "Belgelerde yok", "source_doc": None},
    ]
    rows = build_training_rows(cases)
    assert len(rows) == 2
    parsed_assistant = json.loads(rows[0]["messages"][1]["content"])
    assert parsed_assistant["sources"] == [1]

    cost = cost_for_1000_answers(avg_tokens_per_answer=200, tokens_per_sec=100, gpu_hourly_usd=1.80)
    assert cost > 0

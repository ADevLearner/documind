import json
import pytest

from documind.finetune_data import (
    build_chat_example,
    split_and_write_jsonl,
    validate_chat_example,
)


def test_build_and_validate_chat_example():
    ex = build_chat_example(
        question="Fatura ödeme süresi kaç gün?",
        context="[2:1] Fatura ödeme süresi 30 gündür.",
        answer="30 gün",
        sources=[2],
    )
    validate_chat_example(ex)
    assistant_json = json.loads(ex["messages"][2]["content"])
    assert assistant_json == {"answer": "30 gün", "sources": [2]}


def test_validate_rejects_bad_assistant_schema():
    bad = {
        "messages": [
            {"role": "system", "content": "Kural"},
            {"role": "user", "content": "Soru"},
            {"role": "assistant", "content": '{"answer": "Evet", "sources": ["yanlis"]}'},
        ]
    }
    with pytest.raises(ValueError):
        validate_chat_example(bad)


def test_split_and_write_jsonl(tmp_path):
    examples = [
        build_chat_example(f"Soru {i}", f"[{i}:1] Bilgi {i}", f"Cevap {i}", [i])
        for i in range(1, 6)
    ]
    train_p, valid_p, n_train, n_valid = split_and_write_jsonl(
        examples, tmp_path, train_ratio=0.8
    )
    assert n_train == 4
    assert n_valid == 1
    assert len(train_p.read_text(encoding="utf-8").splitlines()) == 4
    assert len(valid_p.read_text(encoding="utf-8").splitlines()) == 1

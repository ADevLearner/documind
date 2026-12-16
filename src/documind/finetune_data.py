from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_SYSTEM_PROMPT = (
    "Yalnızca verilen belgelere dayanarak cevap ver. "
    "Belgede bilgi yoksa 'Belgelerde yok' de ve kaynak listesini boş bırak."
)


def build_chat_example(
    question: str,
    context: str,
    answer: str,
    sources: list[int],
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
) -> dict[str, Any]:
    """Tek bir soru-bağlam-cevap örneğini fine-tuning chat formatına çevirir."""
    clean_q = question.strip()
    clean_a = answer.strip()
    if not clean_q:
        raise ValueError("Soru metni boş olamaz.")
    if not clean_a:
        raise ValueError("Cevap metni boş olamaz.")

    assistant_payload = json.dumps(
        {"answer": clean_a, "sources": list(sources)},
        ensure_ascii=False,
    )
    user_content = f"Belgeler:\n{context.strip()}\n\nSoru: {clean_q}"
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": assistant_payload},
        ]
    }


def validate_chat_example(record: dict[str, Any]) -> None:
    """Bir fine-tuning kaydının mesaj rollerini ve asistan JSON şemasını doğrular."""
    messages = record.get("messages")
    if not isinstance(messages, list) or len(messages) != 3:
        raise ValueError("Her kayıt tam olarak 3 mesaj (system, user, assistant) içermelidir.")

    expected_roles = ["system", "user", "assistant"]
    for msg, expected_role in zip(messages, expected_roles):
        if not isinstance(msg, dict):
            raise ValueError("Mesaj öğesi sözlük olmalıdır.")
        if msg.get("role") != expected_role:
            raise ValueError(f"Beklenen rol '{expected_role}', gelen: {msg.get('role')!r}")
        content = msg.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"'{expected_role}' içeriği boş olamaz.")

    assistant_raw = messages[2]["content"]
    parsed = json.loads(assistant_raw)
    if not isinstance(parsed, dict):
        raise ValueError("Asistan çıktısı JSON nesnesi olmalıdır.")
    if not isinstance(parsed.get("answer"), str) or not parsed["answer"].strip():
        raise ValueError("Asistan JSON çıktısında geçerli 'answer' alanı eksik.")
    sources = parsed.get("sources")
    if not isinstance(sources, list) or not all(
        not isinstance(s, bool) and isinstance(s, int) for s in sources
    ):
        raise ValueError("Asistan JSON çıktısında 'sources' tam sayı listesi olmalıdır.")


def split_and_write_jsonl(
    examples: list[dict[str, Any]],
    out_dir: str | Path,
    train_ratio: float = 0.8,
) -> tuple[Path, Path, int, int]:
    """Doğrulanmış örnekleri train.jsonl ve valid.jsonl dosyalarına ayırıp yazar."""
    if not examples:
        raise ValueError("Yazılacak en az bir örnek gerekli.")
    if not (0.0 < train_ratio < 1.0):
        raise ValueError("train_ratio 0 ile 1 arasında olmalıdır.")

    for ex in examples:
        validate_chat_example(ex)

    split_idx = max(1, min(len(examples) - 1, int(len(examples) * train_ratio)))
    train_items = examples[:split_idx]
    valid_items = examples[split_idx:]

    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    train_path = target / "train.jsonl"
    valid_path = target / "valid.jsonl"

    train_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in train_items) + "\n",
        encoding="utf-8",
    )
    valid_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in valid_items) + "\n",
        encoding="utf-8",
    )
    return train_path, valid_path, len(train_items), len(valid_items)

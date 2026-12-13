import json
from pathlib import Path


def validate_sft_rows(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    for idx, row in enumerate(rows, start=1):
        msgs = row.get("messages")
        if not isinstance(msgs, list) or len(msgs) < 2:
            errors.append(f"Satır {idx}: 'messages' en az 2 mesaj içermeli.")
            continue
        roles = [m.get("role") for m in msgs]
        contents = [str(m.get("content", "")).strip() for m in msgs]
        if "user" not in roles or "assistant" not in roles or any(not c for c in contents):
            errors.append(f"Satır {idx}: eksik rol veya boş içerik var.")
    return errors


def validate_dpo_rows(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    for idx, row in enumerate(rows, start=1):
        prompt = str(row.get("prompt", "")).strip()
        chosen = str(row.get("chosen", "")).strip()
        rejected = str(row.get("rejected", "")).strip()
        if not prompt or not chosen or not rejected:
            errors.append(f"Satır {idx}: prompt, chosen ve rejected zorunludur.")
        elif chosen == rejected:
            errors.append(f"Satır {idx}: chosen ve rejected aynı olamaz.")
    return errors


def validate_jsonl_file(path: str | Path, mode: str) -> list[str]:
    p = Path(path)
    if not p.exists():
        return [f"Dosya bulunamadı: {path}"]
    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    if mode == "sft":
        return validate_sft_rows(rows)
    if mode == "dpo":
        return validate_dpo_rows(rows)
    return [f"Bilinmeyen mod: {mode}"]

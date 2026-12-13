import json
from pathlib import Path


DEFAULT_TEMPLATE = (
    "Belgeler:\n{context}\n\nSoru: {question}\n"
    'Yalnızca belgelere dayanarak {"answer": "...", "sources": [...]} JSON döndür.'
)


def build_training_rows(cases: list[dict], template: str = DEFAULT_TEMPLATE) -> list[dict]:
    rows: list[dict] = []
    for c in cases:
        source_doc = c.get("source_doc")
        context = f"[{source_doc}:1] Örnek bağlam metni" if source_doc else "[genel:1] İlgili bağlam yok"
        prompt = template.replace("{context}", context).replace("{question}", c["question"])
        target = {
            "answer": c["expected"],
            "sources": [source_doc] if source_doc is not None else [],
        }
        rows.append(
            {
                "messages": [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": json.dumps(target, ensure_ascii=False)},
                ]
            }
        )
    return rows


def main(input_path: str = "evals/questions.jsonl", output_path: str = "train.jsonl") -> None:
    src = Path(input_path)
    if not src.exists():
        print(f"Uyarı: {input_path} bulunamadı; boş çıktı hazırlanmadı.")
        return
    cases = [json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = build_training_rows(cases)
    with open(output_path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} satır yazıldı -> {output_path}")


if __name__ == "__main__":
    main()

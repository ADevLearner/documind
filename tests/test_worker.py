from pathlib import Path
from documind import worker


def test_process_document_pipeline(monkeypatch, tmp_path):
    monkeypatch.setattr(worker, "extract_pdf_text", lambda path: "Örnek PDF metni")

    recorded: dict[str, object] = {}

    def fake_download(key: str, target: Path) -> Path:
        target.write_bytes(b"%PDF-1.4 fake")
        return target

    def fake_insert(title: str, text: str) -> int:
        recorded["inserted"] = (title, text)
        return 42

    def fake_index(doc_id: int, text: str) -> None:
        recorded["indexed"] = (doc_id, text)

    res = worker.process_document(
        key="tenant-1/fatura.pdf",
        download_fn=fake_download,
        insert_fn=fake_insert,
        index_fn=fake_index,
        tmp_dir=tmp_path,
    )

    assert res == {"ok": True, "doc_id": 42, "key": "tenant-1/fatura.pdf"}
    assert recorded["inserted"] == ("tenant-1/fatura.pdf", "Örnek PDF metni")
    assert recorded["indexed"] == (42, "Örnek PDF metni")

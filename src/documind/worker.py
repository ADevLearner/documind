from pathlib import Path
from typing import Callable
import pypdf


def extract_pdf_text(path: str | Path) -> str:
    reader = pypdf.PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def process_document(
    key: str,
    download_fn: Callable[[str, Path], Path],
    insert_fn: Callable[[str, str], int],
    index_fn: Callable[[int, str], None],
    tmp_dir: str | Path = "/tmp",
) -> dict[str, int | str | bool]:
    local_target = Path(tmp_dir) / Path(key).name
    downloaded_path = download_fn(key, local_target)
    text = extract_pdf_text(downloaded_path)
    doc_id = insert_fn(key, text)
    index_fn(doc_id, text)
    return {"ok": True, "doc_id": doc_id, "key": key}

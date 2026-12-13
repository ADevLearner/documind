import os
import numpy as np
import psycopg
import requests
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg.rows import namedtuple_row

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
DATABASE_URL = os.environ["DATABASE_URL"]
EMBED_MODEL = os.getenv("CF_EMBED_MODEL", "@cf/baai/bge-large-en-v1.5")

SAMPLE_DOCS = [
    (
        "01-izin-politikasi",
        "Nova Yazılım çalışanları kıdemlerine göre yıllık ücretli izin kullanır. "
        "Bir yıldan beş yıla kadar kıdemi olan çalışanlar yılda 14 iş günü, beş yıl ve üzeri kıdemi olanlar yılda 20 iş günü izin hakkına sahiptir. "
        "İzin talepleri en az 5 iş günü önceden yöneticiye iletilir.",
    ),
    (
        "02-fatura-kurallari",
        "Müşterilere kesilen faturalarda ödeme süresi fatura tarihinden itibaren 30 gündür. "
        "Süresi geçen faturalara aylık %2 gecikme faizi uygulanır. "
        "10.000 TL üzerindeki faturalar gönderilmeden önce ikinci onay gerektirir.",
    ),
    (
        "03-uzaktan-calisma",
        "Nova Yazılım çalışanları haftada en fazla 2 gün uzaktan çalışabilir. "
        "Ekip toplantıları salı ve perşembe günleri ofiste yapılır, bu günlerde uzaktan çalışma yapılmaz. "
        "Çekirdek çalışma saatleri 10:00-16:00 arasıdır; aylık 500 TL internet desteği sağlanır.",
    ),
    (
        "04-guvenlik-politikasi",
        "Tüm hesap parolaları en az 12 karakter olmalı ve 90 günde bir değiştirilmelidir. "
        "Kayıp veya çalınan cihaz, fark edildikten sonra en geç 1 saat içinde güvenlik ekibine bildirilir.",
    ),
    (
        "05-masraf-politikasi",
        "İş seyahatlerinde yemek masrafı günlük 400 TL, konaklama masrafı gecelik 3.000 TL ile sınırlıdır. "
        "2.000 TL üzerindeki her harcama için önceden yönetici onayı alınmalıdır. "
        "Masraf formu her ayın 5'ine kadar finans birimine iletilir.",
    ),
]


def chunk(text: str, size: int = 40, overlap: int = 8) -> list[str]:
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i : i + size]) for i in range(0, len(words), step)]


def get_embeddings_cf(texts: list[str]) -> list[list[float]]:
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{EMBED_MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, json={"text": texts}, timeout=30)
    if not resp.ok:
        print("Cloudflare embedding hata yanıtı:", resp.text)
        resp.raise_for_status()

    data = resp.json()
    if not data.get("success", False):
        raise RuntimeError(f"Workers AI embedding hatası: {data}")

    vectors = data.get("result", {}).get("data")
    if not vectors:
        raise RuntimeError(f"Beklenmeyen embedding çıktısı: {data}")
    return vectors


def main() -> None:
    conn = psycopg.connect(DATABASE_URL, row_factory=namedtuple_row)
    register_vector(conn)

    existing_count = conn.execute("SELECT count(*) AS cnt FROM documents").fetchone().cnt
    if existing_count == 0:
        for title, text in SAMPLE_DOCS:
            conn.execute(
                "INSERT INTO documents (title, text) VALUES (%s, %s)",
                (title, text),
            )
        conn.commit()

    docs = conn.execute("SELECT id, text FROM documents ORDER BY id").fetchall()
    for doc in docs:
        parts = chunk(doc.text, size=40, overlap=8)
        vecs = get_embeddings_cf(parts)
        for part, vec in zip(parts, vecs):
            conn.execute(
                "INSERT INTO chunks (doc_id, page, content, embedding) VALUES (%s, 1, %s, %s)",
                (doc.id, part, np.array(vec, dtype=np.float32)),
            )
    conn.commit()

    by_doc = conn.execute(
        "SELECT doc_id, count(*) AS cnt FROM chunks GROUP BY doc_id ORDER BY doc_id"
    ).fetchall()
    total = conn.execute("SELECT count(*) AS total FROM chunks").fetchone()
    print("Belge başına parça:", [(r.doc_id, r.cnt) for r in by_doc])
    print("Toplam parça sayısı:", total.total)
    conn.close()


if __name__ == "__main__":
    main()

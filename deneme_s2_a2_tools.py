import json
import os
import re
import requests
from dotenv import load_dotenv

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
MODEL = os.getenv("CF_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")

FALLBACK_DOCS = {
    1: (
        "01-izin-politikasi: Nova Yazılım çalışanları kıdemlerine göre yıllık ücretli izin kullanır. "
        "1-5 yıl kıdem 14 iş günü, 5 yıl ve üzeri 20 iş günü izin hakkı verir. "
        "İzin talepleri en az 5 iş günü önceden yöneticiye iletilir."
    ),
    2: (
        "02-fatura-kurallari: Müşterilere kesilen faturalarda ödeme süresi fatura tarihinden itibaren 30 gündür. "
        "Süresi geçen faturalara aylık %2 gecikme faizi uygulanır. "
        "10.000 TL üzerindeki faturalar ikinci onay gerektirir."
    ),
    3: (
        "03-uzaktan-calisma: Nova Yazılım çalışanları haftada en fazla 2 gün uzaktan çalışabilir. "
        "Ekip toplantıları salı ve perşembe günleri ofiste yapılır, bu günlerde uzaktan çalışma yapılmaz. "
        "Çekirdek çalışma saatleri 10:00-16:00 arasıdır; aylık 500 TL internet desteği sağlanır."
    ),
    4: (
        "04-guvenlik-politikasi: Parolalar en az 12 karakter olmalı ve 90 günde bir değiştirilmelidir. "
        "Kayıp veya çalınan cihaz en geç 1 saat içinde güvenlik ekibine bildirilir."
    ),
    5: (
        "05-masraf-politikasi: Günlük yemek masrafı 400 TL, gecelik konaklama 3.000 TL ile sınırlıdır. "
        "2.000 TL üzerindeki harcamalar için önceden yönetici onayı gerekir. "
        "Masraf formu her ayın 5'ine kadar finans birimine iletilir."
    ),
}


def get_document(doc_id: int) -> str:
    """Verilen belge numarasına göre tam belge içeriğini döndürür."""
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        try:
            import psycopg

            with psycopg.connect(db_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT title, text FROM documents WHERE id = %s", (doc_id,))
                    row = cur.fetchone()
                    if row:
                        return f"{row[0]}\n{row[1]}"
        except Exception:
            pass

    if doc_id in FALLBACK_DOCS:
        return FALLBACK_DOCS[doc_id]
    return f"Belge bulunamadı (id={doc_id})."


def extract_doc_id(data: dict) -> int | None:
    """Sözlük içinden belge ID değerini güvenli şekilde tamsayı olarak çıkarır."""
    for key in ("doc_id", "id", "document_id", "docId"):
        if key in data and data[key] is not None and str(data[key]).strip() != "":
            try:
                return int(str(data[key]).strip())
            except ValueError:
                return None
    return None


def call_ai(messages: list[dict]) -> str:
    """Cloudflare Workers AI REST uç noktasına istek gönderir ve metin yanıtı döndürür."""
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messages": messages,
        "max_tokens": 500,
        "temperature": 0.1,
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    if not resp.ok:
        print("Cloudflare hata yanıtı:", resp.text)
        resp.raise_for_status()

    data = resp.json()
    if not data.get("success", False):
        raise RuntimeError(f"Workers AI hatası: {data}")

    raw_response = data.get("result", {}).get("response", "")
    if isinstance(raw_response, dict):
        return json.dumps(raw_response, ensure_ascii=False)
    return str(raw_response or "")


def parse_tool_request(text: str) -> int | None:
    """Yanıtta {"tool": "get_document", "doc_id": ...} JSON çağrısı varsa doc_id döndürür."""
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
    candidate = fenced.group(1).strip() if fenced else cleaned

    match = re.search(r"\{.*?\}", candidate, flags=re.DOTALL)
    if not match:
        return None

    try:
        obj = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None

    if isinstance(obj, dict) and obj.get("tool") == "get_document":
        return extract_doc_id(obj)
    return None


def answer_with_tools(question: str) -> str:
    """Belge okumak gerektiğinde get_document aracını çağırıp cevabı döndürür."""
    system_prompt = (
        "Mevcut belgeler (1: İzin Politikası, 2: Fatura Kuralları, 3: Uzaktan Çalışma, "
        "4: Güvenlik Politikası, 5: Masraf Politikası).\n"
        "Bir belgenin içeriğini okumak gerektiğinde BAŞKA HİÇBİR ŞEY YAZMADAN yalnızca şu JSON'u döndür:\n"
        '{"tool": "get_document", "doc_id": <belge_no>}\n'
        "Belge metni sana verildiğinde yalnızca o metne dayanarak kısa ve doğru cevap ver."
    )
    messages: list[dict] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    for _ in range(5):
        reply = call_ai(messages)
        doc_id = parse_tool_request(reply)

        if doc_id is not None:
            print(f"[Araç çağrısı] get_document(doc_id={doc_id})")
            doc_text = get_document(doc_id)
            messages.append({"role": "assistant", "content": reply})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"get_document({doc_id}) sonucu:\n{doc_text}\n\n"
                        "Yalnızca yukarıdaki belge metnine dayanarak soruyu yanıtla."
                    ),
                }
            )
            continue

        return reply

    return "Araç döngüsü sınırına ulaşıldı."


if __name__ == "__main__":
    print(answer_with_tools("2 numaralı belgeye göre fatura ödeme süresi kaç gündür?"))

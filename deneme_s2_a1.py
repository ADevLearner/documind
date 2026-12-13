import json
import os
import re
import requests
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
MODEL = os.getenv("CF_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")


class Answer(BaseModel):
    answer: str
    sources: list[int]


SYSTEM = (
    "Yalnızca verilen belgelere dayanarak cevap ver. Cevabı bulamazsan "
    "'Belgelerde yok' de. Yalnızca şu JSON formatında yanıt ver: "
    '{"answer": str, "sources": [belge id]}'
    "Cevabı tam ve birimiyle (örneğin '30 gün') yaz."
)

context = "[2:1] Müşterilere kesilen faturalarda ödeme süresi fatura tarihinden itibaren 30 gündür."
question = "Fatura ödeme süresi kaç gündür?"


def extract_json_text(raw: str) -> str:
    cleaned = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return cleaned


def ask_workers_ai(system_prompt: str, user_prompt: str) -> str:
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 500,
        "temperature": 0.1,
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    if not data.get("success", False):
        raise RuntimeError(f"Workers AI hatası: {data}")

    result = data.get("result", {})
    if isinstance(result, dict):
        if "response" in result and isinstance(result["response"], str):
            return result["response"]
        # Bazı modeller OpenAI uyumlu choices yapısı döndürebilir
        choices = result.get("choices")
        if choices:
            return choices[0]["message"]["content"]
    raise ValueError(f"Beklenmeyen yanıt yapısı: {result}")


user_msg = f"Belgeler:\n{context}\n\nSoru: {question}"
raw_text = ask_workers_ai(SYSTEM, user_msg)

try:
    parsed = json.loads(extract_json_text(raw_text))
except json.JSONDecodeError:
    # Rehberdeki kural: bozuk JSON gelirse bir kez daha dene
    raw_text = ask_workers_ai(
        SYSTEM + " Geçerli tek bir JSON nesnesi dışında hiçbir metin yazma.",
        user_msg,
    )
    parsed = json.loads(extract_json_text(raw_text))

result = Answer.model_validate(parsed)
print(result)

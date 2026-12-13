import json
import os
import re
from pathlib import Path
import requests
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
MODEL = os.getenv("CF_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")

SYSTEM = "Yalnızca verilen belgelere dayanarak cevap ver. Cevabı bulamazsan 'Belgelerde yok' de."
TEMPLATE = Path("prompts/answer.md").read_text(encoding="utf-8")


class Answer(BaseModel):
    answer: str
    sources: list[int]


def extract_json_text(raw: str) -> str:
    cleaned = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    return match.group(0) if match else cleaned


def ask_with_template(context: str, question: str) -> Answer:
    # Süslü parantezli JSON örnekleri olduğu için format() yerine replace() kullanıyoruz
    prompt = TEMPLATE.replace("{context}", context).replace("{question}", question)

    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 500,
        "temperature": 0.1,
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success", False):
        raise RuntimeError(f"Workers AI hatası: {data}")

    raw_out = data.get("result", {}).get("response", "")
    if isinstance(raw_out, dict):
        parsed = raw_out
    else:
        parsed = json.loads(extract_json_text(str(raw_out)))

    return Answer.model_validate(parsed)


if __name__ == "__main__":
    sample_context = "[2:1] Müşterilere kesilen faturalarda ödeme süresi fatura tarihinden itibaren 30 gündür."
    print(ask_with_template(sample_context, "Fatura ödeme süresi kaç gündür?"))
    print(ask_with_template(sample_context, "Şirketin kuruluş yılı nedir?"))

import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
MODEL = os.getenv("CF_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")


def extract_stream_token(data: dict) -> str:
    if isinstance(data.get("response"), str):
        return data["response"]

    choices = data.get("choices")
    if isinstance(choices, list) and len(choices) > 0:
        first = choices[0]
        if isinstance(first, dict):
            delta = first.get("delta")
            if isinstance(delta, dict) and isinstance(delta.get("content"), str):
                return delta["content"]
            if isinstance(first.get("text"), str):
                return first["text"]

    return ""


def stream_workers_ai(system_prompt: str, user_prompt: str) -> str:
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
        "stream": True,
        "max_tokens": 500,
    }

    full_text: list[str] = []
    with requests.post(url, headers=headers, json=payload, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines(decode_unicode=True):
            if not raw_line:
                continue
            line = raw_line.strip()
            if line.startswith("data: "):
                chunk_str = line[len("data: ") :].strip()
            else:
                chunk_str = line

            if not chunk_str or chunk_str == "[DONE]":
                break

            try:
                data = json.loads(chunk_str)
            except json.JSONDecodeError:
                continue

            if not isinstance(data, dict):
                continue

            token = extract_stream_token(data)
            if token:
                print(token, end="", flush=True)
                full_text.append(token)

    print()
    return "".join(full_text)


if __name__ == "__main__":
    stream_workers_ai(
        "Kısa ve net cevap ver.",
        "Fatura ödeme süresi kaç gündür? Bağlam: [2:1] Müşterilere kesilen faturalarda ödeme süresi 30 gündür.",
    )

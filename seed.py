import pathlib
import requests

URL = "http://127.0.0.1:8000/documents"
HEADERS = {"x-api-key": "gizli"}

for p in sorted(pathlib.Path("sample-docs").glob("0*.txt")):
    r = requests.post(URL, json={"title": p.stem, "text": p.read_text(encoding="utf-8")}, headers=HEADERS)
    #print(p.name, r.status_code, r.json().get("id"))
    print(p.name, r.status_code, r.text)

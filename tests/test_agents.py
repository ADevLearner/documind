from types import SimpleNamespace
from documind.agents import research_pipeline


def _fake_search(_question: str):
    return [SimpleNamespace(doc_id=2, page=1, content="Fatura ödeme süresi 30 gündür.")]


def test_research_pipeline_passes_on_retry():
    calls = {"writer": 0, "checker": 0}

    def fake_llm(system: str, user: str) -> str:
        if "Yalnızca notlara dayanarak" in system:
            calls["writer"] += 1
            return "Fatura ödeme süresi 30 gündür [2:1]."
        calls["checker"] += 1
        if calls["checker"] == 1:
            return '{"ok": false, "problems": ["Kaynak etiketi eksik"]}'
        return '{"ok": true, "problems": []}'

    res = research_pipeline("Ödeme süresi kaç gün?", _fake_search, fake_llm)
    assert res["status"] == "ok"
    assert "[2:1]" in res["answer"]
    assert res["handoffs"] == 4


def test_research_pipeline_escalates_to_human_after_3_failures():
    def fake_llm(system: str, user: str) -> str:
        if "Yalnızca notlara dayanarak" in system:
            return "Uydurma cevap."
        return '{"ok": false, "problems": ["Notlarda desteklenmiyor"]}'

    res = research_pipeline("Kuruluş yılı?", _fake_search, fake_llm)
    assert res["status"] == "needs_human"
    assert res["handoffs"] == 6

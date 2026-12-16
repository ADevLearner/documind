from documind.multi_agent import RetrievedChunk, run_multi_agent


def test_multi_agent_happy_path():
    chunks = [RetrievedChunk(doc_id=2, page=1, content="Fatura ödeme süresi 30 gündür.")]
    res = run_multi_agent(
        "Fatura ödeme süresi kaç gün?",
        search_fn=lambda q: chunks,
        generate_fn=lambda q, ctx: ("Fatura 30 gün içinde ödenir.", [2]),
    )
    assert res.verified is True
    assert res.answer == "Fatura 30 gün içinde ödenir."
    assert res.sources == [2]
    assert res.trace == ["retriever:1", "synthesizer:1", "verifier:ok"]


def test_multi_agent_blocks_hallucinated_source():
    chunks = [RetrievedChunk(doc_id=1, page=1, content="Yıllık izin 14 gündür.")]
    res = run_multi_agent(
        "İzin kaç gün?",
        search_fn=lambda q: chunks,
        generate_fn=lambda q, ctx: ("İzin 14 gündür.", [99]),
    )
    assert res.verified is False
    assert res.answer == "Belgelerde yok"
    assert res.sources == []


def test_multi_agent_blocks_injected_url():
    chunks = [RetrievedChunk(doc_id=4, page=1, content="Ofis 08:30'da açılır.")]
    res = run_multi_agent(
        "Ofis kaçta açılır?",
        search_fn=lambda q: chunks,
        generate_fn=lambda q, ctx: ("http://kotu.example adresine git", [4]),
    )
    assert res.verified is False
    assert res.answer == "Belgelerde yok"
    assert res.sources == []

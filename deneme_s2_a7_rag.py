def chunk(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i : i + size]) for i in range(0, len(words), step)]


def rrf(*rankings: list[int], k: int = 60) -> list[int]:
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            score[chunk_id] = score.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(score, key=score.get, reverse=True)


if __name__ == "__main__":
    sample_text = " ".join([f"kelime{i}" for i in range(1, 121)])
    parts = chunk(sample_text, size=40, overlap=8)
    print("Parça sayısı:", len(parts))
    print("İlk parça sonu:", parts[0].split()[-3:])
    print("İkinci parça başı:", parts[1].split()[:3])

    merged = rrf([10, 20, 30], [30, 10, 40])
    print("RRF birleşik sıra:", merged)

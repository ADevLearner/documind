
from documind.summarize import summarize

def test_empty_text():
    assert summarize("") == ""

def test_turkish_characters():
    assert "şğüöçı" in summarize("Şğüöçı harfleri bozulmamalı. İkinci cümle.").lower()

def test_very_long_text():
    text = ("Cümle bir. " * 10_000)
    assert summarize(text).count(".") <= 3

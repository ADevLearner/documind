
def summarize(text: str, n: int = 3) -> str:
	sentences = text.replace("\n", " ").split(". ")
	return ". ".join(sentences[:n])


from mcp.server.fastmcp import FastMCP
from documind.rag import get_document, hybrid_search

mcp = FastMCP("documind")


@mcp.tool()
def search_documents(query: str) -> list[str]:
    """Belgelerde hibrit arama yapar ve en alakalı 5 parçayı döndürür."""
    return [c.content for c in hybrid_search(query)[:5]]


@mcp.tool()
def read_document(doc_id: int) -> str:
    """Kimliği (id) verilen belgenin başlığını ve tam metnini getirir."""
    doc = get_document(doc_id)
    if doc is None:
        return "Belge bulunamadı."
    return f"{doc.title}\n\n{doc.text}"


if __name__ == "__main__":
    mcp.run()


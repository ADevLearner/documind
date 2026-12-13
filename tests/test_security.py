import pytest
from documind.rag import call_tool


def test_viewer_cannot_delete_document():
    with pytest.raises(PermissionError):
        call_tool("viewer", "delete_document", {"id": 1})


def test_admin_can_call_allowed_search_tool():
    res = call_tool("admin", "search_documents", {"query": "izin"})
    assert isinstance(res, list)

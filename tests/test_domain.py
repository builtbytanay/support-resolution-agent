from backend import domain
from backend.store import connect


def test_retrieval_and_approved_memory(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB", str(tmp_path / "memory.db"))
    result = domain.tool("search_documentation", domain.CONFIG["sample"])
    assert result["sources"][0]["id"] == "DOC-RESET"
    assert domain.tool("classify_ticket", domain.CONFIG["sample"])["category"] == "account"
    with connect() as db:
        assert len(domain.extra(db)["documents"]) == 3

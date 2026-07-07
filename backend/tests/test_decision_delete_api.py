from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import main
from backend.app.db_store import DatabaseDecisionStore
from backend.app.schemas import CreateDecisionRequest


def test_delete_decision_api_removes_decision(tmp_path, monkeypatch):
    test_store = DatabaseDecisionStore(database_url=f"sqlite:///{tmp_path / 'api-delete.db'}", seed_defaults=False)
    monkeypatch.setattr(main, "store", test_store)
    client = TestClient(main.app)
    decision = test_store.create_decision(CreateDecisionRequest(goal="目标：买显示器", mode="report"))

    response = client.delete(f"/api/decisions/{decision.id}")

    assert response.status_code == 200
    assert response.json() == {"status": "deleted"}
    assert test_store.get_decision(decision.id) is None


def test_delete_decision_api_returns_404_for_missing_decision(tmp_path, monkeypatch):
    test_store = DatabaseDecisionStore(database_url=f"sqlite:///{tmp_path / 'api-delete-missing.db'}", seed_defaults=False)
    monkeypatch.setattr(main, "store", test_store)
    client = TestClient(main.app)

    response = client.delete(f"/api/decisions/{uuid4()}")

    assert response.status_code == 404

import pytest
from fastapi.testclient import TestClient

from app import db, main


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    with TestClient(main.app) as test_client:
        yield test_client


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_skills(client):
    response = client.get("/skills")
    assert response.status_code == 200
    assert len(response.json()) == 54


def test_audit_roundtrip(client):
    response = client.post("/audit", json={"description": "You must know Python.", "tags": ["Python"]})
    assert response.status_code == 201
    record = response.json()
    assert record["verdict"]["precision"] == 1.0
    assert record["trace"]
    audit_id = record["id"]
    assert client.get(f"/audits/{audit_id}").json()["id"] == audit_id
    assert client.get("/audits").json()[0]["id"] == audit_id


def test_missing_audit_returns_404(client):
    assert client.get("/audits/9999").status_code == 404

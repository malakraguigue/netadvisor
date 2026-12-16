from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health_base_ok(monkeypatch):
    monkeypatch.setattr(main, "verifier_base", lambda: True)
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"api": "ok", "base": "ok"}


def test_health_base_indisponible(monkeypatch):
    monkeypatch.setattr(main, "verifier_base", lambda: False)
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"api": "ok", "base": "indisponible"}


def test_cors_autorise_le_front():
    reponse = client.options(
        "/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert reponse.headers.get("access-control-allow-origin") == "http://localhost:5173"

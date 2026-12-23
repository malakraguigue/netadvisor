"""Tests API des recommandations sans Oracle."""

from contextlib import contextmanager
from fastapi.testclient import TestClient
import pytest

from app.auth.jetons import creer_jeton
from app.base_de_donnees import get_moteur
from app.core.config import get_settings
from app.main import app
from app.recommandations import depot


class Moteur:

    @contextmanager
    def connect(self):
        yield None

    begin = connect


@pytest.fixture
def client(monkeypatch):

    monkeypatch.setenv(
        "JWT_SECRET",
        "secret-de-test-0123456789abcdef0123456789abcdef"
    )

    get_settings.cache_clear()

    app.dependency_overrides[get_moteur] = Moteur

    yield TestClient(app)

    app.dependency_overrides.clear()
    get_settings.cache_clear()


def headers():
    return {
        "Authorization": (
            f"Bearer {creer_jeton(1, 'test', 'ANALYSTE')}"
        )
    }


def test_consultation(client, monkeypatch):

    monkeypatch.setattr(
        depot,
        "lister",
        lambda c, statut, priorite: []
    )

    response = client.get(
        "/recommandations",
        headers=headers()
    )

    assert response.status_code == 200
    assert response.json() == []


def test_generation(client, monkeypatch):

    monkeypatch.setattr(
        depot,
        "generer",
        lambda c: 2
    )

    response = client.post(
        "/recommandations/generer",
        headers=headers()
    )

    assert response.status_code == 200
    assert response.json() == {"nombre_cree": 2}


def test_statut_invalide(client):

    response = client.patch(
        "/recommandations/1/statut",
        json={"statut": "INVALIDE"},
        headers=headers()
    )

    assert response.status_code == 422


def test_introuvable(client, monkeypatch):

    monkeypatch.setattr(
        depot,
        "modifier",
        lambda *args: None
    )

    response = client.patch(
        "/recommandations/1/statut",
        json={"statut": "TRAITEE"},
        headers=headers()
    )

    assert response.status_code == 404


def test_sans_session(client):

    response = client.get("/recommandations")

    assert response.status_code == 401
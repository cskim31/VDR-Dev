from __future__ import annotations

import secrets

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from services.api.app.modules.identity.bff_service_auth import require_bff_service


def _client() -> TestClient:
    app = FastAPI()

    @app.get("/internal", dependencies=[Depends(require_bff_service)])
    def internal_route() -> dict[str, str]:
        return {"status": "ok"}

    return TestClient(app)


def _write_secret(tmp_path, monkeypatch, value: str) -> None:
    secret_file = tmp_path / "bff-service-token"
    secret_file.write_text(value + "\n", encoding="ascii")
    monkeypatch.setenv("VDR_BFF_SHARED_SECRET_FILE", str(secret_file))


def test_valid_bff_bearer_token_is_accepted(tmp_path, monkeypatch) -> None:
    token = secrets.token_urlsafe(32)
    _write_secret(tmp_path, monkeypatch, token)

    response = _client().get("/internal", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("authorization", [None, "Basic not-a-token", "Bearer invalid", "Bearer "])
def test_missing_or_malformed_bff_auth_is_denied(tmp_path, monkeypatch, authorization) -> None:
    _write_secret(tmp_path, monkeypatch, secrets.token_urlsafe(32))
    headers = {} if authorization is None else {"Authorization": authorization}

    response = _client().get("/internal", headers=headers)

    assert response.status_code == 401
    assert "bff_service_auth_required" == response.json()["detail"]


def test_wrong_bff_bearer_token_is_denied_without_echoing_secret(tmp_path, monkeypatch) -> None:
    expected = secrets.token_urlsafe(32)
    wrong = secrets.token_urlsafe(32)
    _write_secret(tmp_path, monkeypatch, expected)

    response = _client().get("/internal", headers={"Authorization": f"Bearer {wrong}"})

    assert response.status_code == 401
    assert expected not in response.text
    assert wrong not in response.text


def test_missing_secret_file_fails_closed(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VDR_BFF_SHARED_SECRET_FILE", str(tmp_path / "missing"))

    response = _client().get("/internal", headers={"Authorization": f"Bearer {secrets.token_urlsafe(32)}"})

    assert response.status_code == 503
    assert response.json()["detail"] == "bff_service_auth_unavailable"


def test_malformed_secret_file_fails_closed(tmp_path, monkeypatch) -> None:
    secret_file = tmp_path / "bff-service-token"
    secret_file.write_text("not-a-secret\n", encoding="ascii")
    monkeypatch.setenv("VDR_BFF_SHARED_SECRET_FILE", str(secret_file))

    response = _client().get("/internal", headers={"Authorization": f"Bearer {secrets.token_urlsafe(32)}"})

    assert response.status_code == 503
    assert response.json()["detail"] == "bff_service_auth_unavailable"

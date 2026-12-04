"""Service API key: generation and session routes are closed to anonymous callers."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from src.api.auth import require_api_key
from src.core.config import config


class TestServiceApiKey:
    def test_feature_routes_reject_missing_key(self, anonymous_client: TestClient):
        response = anonymous_client.post(
            "/api/v1/quiz/quizzes", json={"topic": "React"}
        )
        assert response.status_code == 401

    def test_feature_routes_reject_wrong_key(self, anonymous_client: TestClient):
        response = anonymous_client.get(
            "/api/v1/quiz/sessions", headers={"x-agents-api-key": "guess"}
        )
        assert response.status_code == 401

    def test_feature_routes_accept_the_key(self, client: TestClient):
        assert client.get("/api/v1/quiz/sessions").status_code != 401

    def test_health_stays_open(self, anonymous_client: TestClient):
        assert anonymous_client.get("/api/v1/health").status_code == 200

    def test_unconfigured_key_fails_closed_outside_local(self, monkeypatch):
        monkeypatch.setattr(config, "agents_api_key", None)
        monkeypatch.setattr(config, "environment", "prod")
        with pytest.raises(HTTPException) as refused:
            require_api_key(x_agents_api_key=None)
        assert refused.value.status_code == 503

    def test_unconfigured_key_is_allowed_for_local_development(self, monkeypatch):
        monkeypatch.setattr(config, "agents_api_key", None)
        monkeypatch.setattr(config, "environment", "local")
        assert require_api_key(x_agents_api_key=None) is None


class TestPushSecret:
    def test_push_refuses_to_run_without_admin_secret(self, monkeypatch):
        monkeypatch.setattr(config, "admin_secret", None)
        with pytest.raises(RuntimeError, match="ADMIN_SECRET"):
            config.require_admin_secret()

# tests/test_health.py
"""Tests for health and readiness endpoints."""

import pytest


def test_healthz_endpoint(client):
    """Test /healthz endpoint returns 200."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"


def test_readyz_endpoint(client):
    """Test /readyz endpoint."""
    response = client.get("/readyz")
    # Should return 200 if ready, 503 if not
    assert response.status_code in [200, 503]
    data = response.get_json()
    assert "status" in data


def test_version_endpoint(client):
    """Test /version endpoint returns version info."""
    response = client.get("/version")
    assert response.status_code == 200
    data = response.get_json()
    assert "version" in data
    assert isinstance(data["version"], str)


def test_welcome_endpoint(client):
    """Test / endpoint returns welcome message."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.get_json()
    assert "message" in data
    assert "version" in data


def test_request_id_header(client):
    """Test that responses include X-Request-ID header."""
    response = client.get("/healthz")
    assert "X-Request-ID" in response.headers
    request_id = response.headers.get("X-Request-ID")
    assert len(request_id) > 0

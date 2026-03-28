# tests/conftest.py
"""Pytest fixtures for SoundProof tests."""

import pytest
import os
from app.main import app as flask_app


@pytest.fixture
def app():
    """Create and configure a test app."""
    flask_app.config["TESTING"] = True
    return flask_app


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """A test runner for the app's CLI."""
    return app.test_cli_runner()

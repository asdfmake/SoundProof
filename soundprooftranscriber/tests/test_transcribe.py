# tests/test_transcribe.py
"""Tests for /transcribe endpoint validation."""

import pytest
from io import BytesIO


def test_transcribe_no_file(client):
    """Test /transcribe with no file returns 400."""
    response = client.post("/transcribe")
    assert response.status_code == 400
    data = response.get_json()
    assert "error" in data


def test_transcribe_invalid_extension(client):
    """Test /transcribe with invalid file extension."""
    data = {
        "file": (BytesIO(b"fake content"), "test.txt")
    }
    response = client.post("/transcribe", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    result = response.get_json()
    assert "error" in result
    assert "not supported" in result["error"]


def test_transcribe_valid_file_structure(client):
    """Test /transcribe file validation for allowed formats."""
    # Test with .wav extension (valid but will fail during model processing)
    data = {
        "file": (BytesIO(b"not real audio"), "test.wav")
    }
    response = client.post("/transcribe", data=data, content_type="multipart/form-data")
    # Should pass file validation but fail on model processing (500)
    assert response.status_code == 500  # Will fail during transcription
    result = response.get_json()
    assert "error" in result
    assert "request_id" in result


def test_transcribe_empty_filename(client):
    """Test /transcribe with empty filename."""
    data = {
        "file": (BytesIO(b"content"), "")
    }
    response = client.post("/transcribe", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    result = response.get_json()
    assert "Empty filename" in result["error"]

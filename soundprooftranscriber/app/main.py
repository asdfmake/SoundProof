# app/main.py

from flask import Flask, request, jsonify, g
from flask_cors import CORS
import tempfile
import os
import uuid
import logging

from app.model import transcribe_audio
from app.intent import summarize_intent
from app.config import get_config
from app.logging_config import setup_logging, get_logger

# Load configuration
config = get_config()

# Setup logging
setup_logging(config.LOG_LEVEL)
logger = get_logger()

# Initialize Flask app
app = Flask(__name__)
CORS(app, origins=config.CORS_ORIGINS.split(","))

# Readiness flag (set to True after initialization complete)
_readiness_state = {"ready": False}


def _evaluate_readiness() -> tuple[bool, str | None]:
    """Evaluate runtime readiness checks for serving requests."""
    if not callable(transcribe_audio):
        return False, "transcription model is not available"
    if not callable(summarize_intent):
        return False, "intent model is not available"
    if not os.path.isdir(config.TEMP_DIR):
        return False, f"temp dir does not exist: {config.TEMP_DIR}"
    if not os.access(config.TEMP_DIR, os.W_OK):
        return False, f"temp dir is not writable: {config.TEMP_DIR}"
    return True, None


@app.before_request
def before_request():
    """Add request ID and logging context before each request."""
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    g.request_id = request_id
    logger.info(
        f"Request started: {request.method} {request.path}",
        extra={"request_id": request_id, "method": request.method, "path": request.path}
    )


@app.after_request
def after_request(response):
    """Log response after each request."""
    logger.info(
        f"Request completed: {request.method} {request.path} {response.status_code}",
        extra={
            "request_id": g.get("request_id", "N/A"),
            "method": request.method,
            "path": request.path,
            "status": response.status_code,
        }
    )
    response.headers["X-Request-ID"] = g.get("request_id", "N/A")
    return response


@app.route("/healthz", methods=["GET"])
def healthz():
    """Health check endpoint (liveness probe)."""
    logger.info("Health check passed")
    return jsonify({"status": "ok"}), 200


@app.route("/readyz", methods=["GET"])
def readyz():
    """Readiness check endpoint."""
    ready, reason = _evaluate_readiness()
    _readiness_state["ready"] = ready

    if ready:
        logger.info("Readiness check passed")
        return jsonify({"status": "ready"}), 200
    else:
        logger.warning(f"Readiness check failed: {reason}")
        return jsonify({"status": "not_ready", "reason": reason}), 503


@app.route("/version", methods=["GET"])
def version():
    """Return version information."""
    return jsonify({"version": config.VERSION}), 200


@app.route("/transcribe", methods=["POST"])
def transcribe_api():
    """Transcribe audio file endpoint."""
    logger.info("Received transcription request")

    if "file" not in request.files:
        logger.error("No file uploaded", extra={"request_id": g.get("request_id")})
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    # Validate filename
    if not file.filename:
        logger.error("Empty filename", extra={"request_id": g.get("request_id")})
        return jsonify({"error": "Empty filename"}), 400

    # Validate file extension
    allowed_extensions = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"}
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in allowed_extensions:
        logger.error(
            f"Invalid file extension: {file_ext}",
            extra={"request_id": g.get("request_id"), "extension": file_ext}
        )
        return jsonify({"error": f"File type not supported. Allowed: {', '.join(allowed_extensions)}"}), 400

    # Check file size
    file.seek(0, os.SEEK_END)
    file_size_mb = file.tell() / (1024 * 1024)
    file.seek(0)
    if file_size_mb > config.UPLOAD_MAX_MB:
        logger.error(
            f"File too large: {file_size_mb:.2f}MB",
            extra={"request_id": g.get("request_id"), "size_mb": file_size_mb, "max_mb": config.UPLOAD_MAX_MB}
        )
        return jsonify({"error": f"File size exceeds limit of {config.UPLOAD_MAX_MB}MB"}), 413

    tmp_path = None

    try:
        # Save file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext, dir=config.TEMP_DIR) as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name

        logger.info(
            "Starting transcription",
            extra={"request_id": g.get("request_id"), "file_size_mb": file_size_mb}
        )
        transcript = transcribe_audio(tmp_path)

        logger.info(
            "Transcription completed, generating intent",
            extra={"request_id": g.get("request_id"), "transcript_length": len(transcript)}
        )
        intent = summarize_intent(transcript)

        logger.info(
            "Transcription and intent extraction successful",
            extra={"request_id": g.get("request_id")}
        )
        return jsonify({
            "transcript": transcript,
            "intent": intent,
            "request_id": g.get("request_id")
        }), 200

    except Exception as e:
        logger.error(
            f"Transcription error: {str(e)}",
            extra={"request_id": g.get("request_id"), "error": str(e)},
            exc_info=True
        )
        return jsonify({"error": str(e), "request_id": g.get("request_id")}), 500

    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.route("/", methods=["GET"])
def welcome():
    """Welcome endpoint."""
    return jsonify({"message": "SoundProof Transcriber API", "version": config.VERSION}), 200


# Evaluate readiness during import/startup so gunicorn workers are marked correctly.
_readiness_state["ready"], _ = _evaluate_readiness()


if __name__ == "__main__":
    # Re-evaluate readiness after startup
    _readiness_state["ready"], readiness_reason = _evaluate_readiness()
    logger.info(f"Starting SoundProof API v{config.VERSION}", extra={"version": config.VERSION})
    if not _readiness_state["ready"]:
        logger.warning(f"Startup readiness warning: {readiness_reason}")
    
    # Use development server only if DEBUG is explicitly enabled
    if config.DEBUG:
        logger.warning("Running in DEBUG mode - not for production!")
        app.run(host=config.HOST, port=config.PORT, debug=True)
    else:
        # Production: use gunicorn via command line (see Dockerfile)
        logger.info(f"Running on {config.HOST}:{config.PORT}")
        app.run(host=config.HOST, port=config.PORT, debug=False)

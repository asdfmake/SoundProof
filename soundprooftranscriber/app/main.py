# app/main.py

from flask import Flask, request, jsonify
from flask_cors import CORS
import librosa
import tempfile
import os

from app.model import transcribe_audio
from app.intent import summarize_intent

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])


@app.route("/transcribe", methods=["POST"])
def transcribe_api():
    print("Received transcription request")

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    tmp_path = None

    try:
        # Save file temporarily (Whisper expects a file path)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name

        transcript = transcribe_audio(tmp_path)

        intent = summarize_intent(transcript)
        return jsonify({
            "transcript": transcript,
            "intent": intent
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

if __name__ == "__main__":
    app.run(debug=True)

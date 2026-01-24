# app/model.py

from faster_whisper import WhisperModel

# Choose model size: tiny, base, small, medium, large-v3
model = WhisperModel(
    "small",
    device="cpu",        # "cuda" if you have GPU
    compute_type="int8"  # int8 = faster on CPU
)

def transcribe_audio(file_path: str) -> str:
    """
    Transcribes an audio file and returns full transcript as text
    """

    segments, info = model.transcribe(
        file_path,
        beam_size=5,
        language="sr"   # set None for auto-detect
    )

    transcript = ""
    for segment in segments:
        transcript += segment.text

    return transcript.strip()

# app/intent.py
from sentence_transformers import SentenceTransformer
import numpy as np

# Multilingual embedding model (runs locally on CPU)
_model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", device="cpu")

# Your intent catalog (keep labels stable)
INTENTS = [
    {
        "label": "USER_ASKING_CREDIT",
        "examples": [
            "how much credit do I have left",
            "what is my credit",
            "koliko kredita imam",
            "koliko mi je ostalo kredita",
            "stanje kredita"
        ],
    },
    {
        "label": "USER_ASKING_DATA_BALANCE",
        "examples": [
            "how much data do I have left",
            "internet balance",
            "koliko interneta imam",
            "koliko mi je ostalo gigabajta"
        ],
    },
    # add more intents...
]

def _normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())

# Precompute example embeddings once
_EX_TEXTS = []
_EX_LABELS = []
for it in INTENTS:
    for ex in it["examples"]:
        _EX_TEXTS.append(_normalize(ex))
        _EX_LABELS.append(it["label"])

_EX_EMB = _model.encode(_EX_TEXTS, normalize_embeddings=True)

def summarize_intent(transcript: str, threshold: float = 0.55) -> dict:
    """
    Returns: {label, confidence, matched_example}
    If confidence < threshold -> label = "UNKNOWN"
    """
    t = _normalize(transcript)
    emb = _model.encode([t], normalize_embeddings=True)[0]

    sims = np.dot(_EX_EMB, emb)  # cosine similarity because normalized
    best_idx = int(np.argmax(sims))
    best_sim = float(sims[best_idx])
    best_label = _EX_LABELS[best_idx]
    best_example = _EX_TEXTS[best_idx]

    if best_sim < threshold:
        return {"label": "UNKNOWN", "confidence": best_sim, "matched_example": best_example}

    return {"label": best_label, "confidence": best_sim, "matched_example": best_example}

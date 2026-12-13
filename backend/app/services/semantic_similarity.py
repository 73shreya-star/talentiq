"""Semantic similarity with Sentence Transformers (all-MiniLM-L6-v2).

This is a separate component. It is NOT part of the Step 4 score, so nothing is counted twice.
It runs locally after a one-time model download and needs no API key or paid service.

If the library or model isn't available, the result says so with the reason. It never guesses.
"""
import logging
import math
import threading

logger = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
METHOD = "Sentence Transformers all-MiniLM-L6-v2 embeddings compared by cosine similarity"
# The model reads about 256 tokens at a time. Chunks of about 180 words stay safely under that.
CHUNK_WORDS = 180

_lock = threading.Lock()
_model = None
_load_error: str | None = None


def _load_model():
    """Load the model once per process. Returns None and records the reason if it can't be loaded."""
    global _model, _load_error
    with _lock:
        if _model is not None or _load_error is not None:
            return _model
        try:
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer(MODEL_NAME)
        except ImportError:
            _load_error = "The sentence-transformers library isn't installed on this computer."
        except Exception as exc:  # e.g. no internet for the first download
            _load_error = (
                "The model couldn't be loaded. The first run needs internet access to download it "
                f"({type(exc).__name__})."
            )
            logger.warning("Semantic model unavailable: %s", type(exc).__name__)
        return _model


def chunk_text(text: str, max_words: int = CHUNK_WORDS) -> list[str]:
    words = text.split()
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]


def resume_text(parsed: dict) -> str:
    """The content compared with the job: experience, projects, education and skills."""
    parts: list[str] = []
    experience = parsed.get("experience_structured", {}).get("entries")
    if experience:
        parts += [entry["source_line"] + " " + " ".join(entry["details"]) for entry in experience]
    else:
        parts += parsed.get("experience", [])
    parts += [project["source_line"] for project in parsed.get("projects_structured", [])] or parsed.get("projects", [])
    parts += [entry["source_line"] for entry in parsed.get("education_structured", [])] or parsed.get("education", [])
    parts += parsed.get("skills", {}).get("technical", []) + parsed.get("skills", {}).get("soft", [])
    return "\n".join(parts)


def _unit(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector] if norm else vector


def _mean_unit(vectors: list[list[float]]) -> list[float]:
    dim = len(vectors[0])
    mean = [sum(v[i] for v in vectors) / len(vectors) for i in range(dim)]
    return _unit(mean)


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def score_from_cosine(value: float) -> float:
    """Map cosine similarity to 0-100. Negative similarity counts as 0."""
    return round(max(0.0, min(1.0, value)) * 100, 1)


def _unavailable(reason: str) -> dict:
    return {"available": False, "score": None, "cosine": None, "model": MODEL_NAME,
            "method": METHOD, "reason": reason}


def disabled() -> dict:
    return _unavailable("Semantic similarity is turned off in this configuration.")


def compare(parsed: dict, job_text: str, encode=None) -> dict:
    """Compare the resume with the job description. `encode` can be supplied for testing."""
    resume_chunks = chunk_text(resume_text(parsed))
    job_chunks = chunk_text(job_text)
    if not resume_chunks or not job_chunks:
        return _unavailable("There isn't enough text in the resume or job description to compare.")

    if encode is None:
        model = _load_model()
        if model is None:
            return _unavailable(_load_error or "The model is unavailable.")

        def encode(texts):
            return model.encode(texts, normalize_embeddings=True).tolist()

    resume_vector = _mean_unit([_unit(v) for v in encode(resume_chunks)])
    job_vector = _mean_unit([_unit(v) for v in encode(job_chunks)])
    value = cosine(resume_vector, job_vector)
    return {
        "available": True,
        "score": score_from_cosine(value),
        "cosine": round(value, 4),
        "model": MODEL_NAME,
        "method": METHOD,
        "chunks": {"resume": len(resume_chunks), "job": len(job_chunks)},
        "note": "Scored on meaning-based similarity. Shown separately from the skill-based score, and not added to it.",
    }

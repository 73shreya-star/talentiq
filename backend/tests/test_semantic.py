import importlib.util

import pytest

from app.services import job_analysis, resume_parser, screening_engine, semantic_similarity as sem
from tests.conftest import auth_header, register

JOB = """Backend Engineer
Requirements:
- Build customer-facing backend APIs in Python
- Work with databases and cloud services
"""

BACKEND_RESUME = [
    "Priya Sharma", "priya@example.com", "Experience",
    "Software Engineer, Acme Ltd, 2020-2024",
    "Built customer-facing backend APIs and database services on cloud platforms",
    "Skills", "Python, Flask, PostgreSQL",
]
CHEF_RESUME = [
    "Ravi Kumar", "ravi@example.com", "Experience",
    "Head Chef, Harbour Restaurant, 2018-2024",
    "Planned seasonal menus and led the kitchen team serving guests every evening",
    "Skills", "Cooking, Menu planning",
]

VOCAB = ["backend", "api", "python", "customer", "database", "cloud", "cooking", "menu", "kitchen", "guest"]


def fake_encode(texts):
    """Deterministic stand-in for the real model: counts known words, so tests need no download."""
    vectors = []
    for text in texts:
        words = text.lower().split()
        vectors.append([float(sum(word.startswith(term) for word in words)) for term in VOCAB])
    return vectors


# ---------- the similarity maths ----------

def test_identical_vectors_give_cosine_one_and_score_100():
    assert sem.cosine([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert sem.score_from_cosine(1.0) == 100.0


def test_unrelated_vectors_give_cosine_zero():
    assert sem.score_from_cosine(sem.cosine([1.0, 0.0], [0.0, 1.0])) == 0.0


def test_negative_similarity_counts_as_zero_not_negative():
    assert sem.score_from_cosine(-0.4) == 0.0


def test_long_text_is_split_into_chunks_under_the_model_limit():
    chunks = sem.chunk_text(" ".join(["word"] * 500))
    assert len(chunks) == 3
    assert all(len(chunk.split()) <= sem.CHUNK_WORDS for chunk in chunks)


# ---------- comparison with a stand-in embedder ----------

def test_relevant_resume_scores_higher_than_unrelated_resume():
    backend = resume_parser.parse_resume("\n".join(BACKEND_RESUME))
    chef = resume_parser.parse_resume("\n".join(CHEF_RESUME))

    relevant = sem.compare(backend, JOB, encode=fake_encode)
    unrelated = sem.compare(chef, JOB, encode=fake_encode)

    assert relevant["available"] and unrelated["available"]
    assert relevant["score"] > unrelated["score"]
    assert unrelated["score"] == 0.0


def test_result_names_the_model_and_method_and_is_repeatable():
    parsed = resume_parser.parse_resume("\n".join(BACKEND_RESUME))
    first = sem.compare(parsed, JOB, encode=fake_encode)
    second = sem.compare(parsed, JOB, encode=fake_encode)

    assert first == second
    assert first["model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert "cosine similarity" in first["method"]


def test_missing_text_is_reported_not_scored():
    empty = resume_parser.parse_resume("\n".join(["Priya Sharma", "priya@example.com", "Skills", "Python"]))
    result = sem.compare(empty, "", encode=fake_encode)
    assert result["available"] is False
    assert result["score"] is None


def test_missing_library_is_reported_with_a_reason(monkeypatch):
    monkeypatch.setattr(sem, "_load_model", lambda: None)
    monkeypatch.setattr(sem, "_load_error", "The sentence-transformers library isn't installed on this computer.")
    parsed = resume_parser.parse_resume("\n".join(BACKEND_RESUME))

    result = sem.compare(parsed, JOB)
    assert result["available"] is False
    assert result["score"] is None
    assert "isn't installed" in result["reason"]


# ---------- integration: separate, never added to the score ----------

def test_semantic_result_is_not_added_to_the_overall_score():
    parsed = resume_parser.parse_resume("\n".join(BACKEND_RESUME))
    requirements = job_analysis.analyze_job(JOB)
    engine = screening_engine.match_resume(parsed, requirements, JOB)

    assert "semantic" not in " ".join(c["key"] for c in engine["components"])
    assert abs(sum(c["weight_percent"] for c in engine["components"]) - 100.0) < 0.2


def test_screening_reports_semantic_separately_and_leaves_the_score_unchanged(client, storage_dir_fixture):
    hr = register(client, email="sem@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(hr)).get_json()["job"]["id"]
    import io
    from tests.test_resumes import make_pdf
    resume_id = client.post("/api/resumes", data={"files": (io.BytesIO(make_pdf(BACKEND_RESUME)), "b.pdf")},
                            headers=auth_header(hr), content_type="multipart/form-data"
                            ).get_json()["results"][0]["resume"]["id"]

    body = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": [resume_id]},
                       headers=auth_header(hr)).get_json()
    result = body["results"][0]

    # Testing config turns the real model off, so the report says so instead of inventing a number.
    assert result["semantic_similarity"]["available"] is False
    assert "turned off" in result["semantic_similarity"]["reason"]
    assert result["overall_score"] == round(sum(c["contribution"] for c in result["components"]), 1)


# ---------- the real model (runs only where the library and model are installed) ----------

def _real_model_ready():
    if importlib.util.find_spec("sentence_transformers") is None:
        return False
    return sem._load_model() is not None


real_model = pytest.mark.skipif(not _real_model_ready(), reason="sentence-transformers or the model isn't available")


@real_model
def test_real_model_ranks_the_relevant_resume_higher():
    backend = resume_parser.parse_resume("\n".join(BACKEND_RESUME))
    chef = resume_parser.parse_resume("\n".join(CHEF_RESUME))
    relevant = sem.compare(backend, JOB)
    unrelated = sem.compare(chef, JOB)

    assert relevant["available"] and unrelated["available"]
    assert relevant["score"] > unrelated["score"]
    assert relevant["cosine"] > unrelated["cosine"]


@real_model
def test_real_model_recognises_different_wording_for_the_same_idea():
    job = "Looking for someone who can design and ship customer-facing web services."
    resume = resume_parser.parse_resume("\n".join([
        "Asha Menon", "asha@example.com", "Experience",
        "Developer, Beta Corp, 2019-2024",
        "Created and released public-facing websites and APIs used by many clients",
    ]))
    unrelated = resume_parser.parse_resume("\n".join([
        "Ravi Kumar", "ravi@example.com", "Experience",
        "Head Chef, Harbour Restaurant, 2018-2024",
        "Planned seasonal menus and led the kitchen team",
    ]))
    assert sem.compare(resume, job)["score"] > sem.compare(unrelated, job)["score"]

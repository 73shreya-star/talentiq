from app.services import resume_parser, screening_engine
from tests.test_resumes import SAMPLE_LINES, make_pdf
from tests.conftest import auth_header, register
import io

JOB_TEXT = (
    "We need a backend engineer with strong Python and Flask experience. "
    "Build REST API services using PostgreSQL and Docker. Kubernetes knowledge is a plus."
)


def parsed_sample():
    return resume_parser.parse_resume("\n".join(SAMPLE_LINES))


def test_required_skills_come_from_job_text_plus_extras():
    skills = screening_engine.required_skills_from(JOB_TEXT, ["Kubernetes", "Kafka"])
    assert "Python" in skills and "Flask" in skills and "PostgreSQL" in skills and "Docker" in skills
    assert skills.count("Kubernetes") == 1
    assert "Kafka" in skills


def test_match_reports_matched_and_missing_skills():
    required = screening_engine.required_skills_from(JOB_TEXT, ["Kubernetes"])
    result = screening_engine.match_resume(parsed_sample(), {"required_skills": required, "preferred_skills": []}, JOB_TEXT)

    assert "Python" in result["matched_skills"]
    assert "Flask" in result["matched_skills"]
    assert "Kubernetes" in result["missing_skills"]
    assert "Kubernetes" not in result["matched_skills"]


def test_overall_score_is_the_sum_of_the_shown_contributions():
    required = screening_engine.required_skills_from(JOB_TEXT, ["Kubernetes"])
    result = screening_engine.match_resume(parsed_sample(), {"required_skills": required, "preferred_skills": []}, JOB_TEXT)
    expected = round(sum(c["contribution"] for c in result["components"]), 1)
    assert result["overall_score"] == expected


def test_no_job_skills_means_skill_score_is_not_invented():
    result = screening_engine.match_resume(parsed_sample(), {"required_skills": [], "preferred_skills": []},
                                           "Plain job text about general office duties and admin.")
    assert result["skill_score"] is None
    assert "required" not in result["how_scored"]["weights"]


def test_ats_flags_missing_sections():
    parsed = resume_parser.parse_resume("Priya Sharma\npriya@example.com\n" + "Some text about my work and goals. " * 5)
    ats = screening_engine.ats_check(parsed)
    failed = [c["label"] for c in ats["checks"] if not c["passed"]]

    assert "Experience section present" in failed
    assert "Skills section present" in failed
    assert ats["score"] < 100


def auth(client, email, role):
    extra = {"company_name": "Acme Ltd"} if role == "hr" else {}
    return register(client, email=email, role=role, **extra).get_json()["access_token"]


def upload(client, token, name, content):
    return client.post(
        "/api/resumes",
        data={"files": (io.BytesIO(content), name)},
        headers=auth_header(token),
        content_type="multipart/form-data",
    ).get_json()["results"][0]["resume"]["id"]


def test_hr_screens_many_resumes_and_gets_ranked(client, storage_dir_fixture):
    hr = auth(client, "hr@example.com", "hr")
    strong = upload(client, hr, "strong.pdf", make_pdf(SAMPLE_LINES))
    weak_lines = ["Alex Doe", "alex@example.com", "Experience", "Sales assistant, Shop Ltd, 2019-2021",
                  "Skills", "Excel, Communication", "Education", "Bachelor of Arts, City College, 2018"]
    weak = upload(client, hr, "weak.pdf", make_pdf(weak_lines))

    job = client.post("/api/jobs", json={"title": "Backend Engineer", "text": JOB_TEXT,
                                         "extra_skills": ["Kubernetes"]}, headers=auth_header(hr))
    assert job.status_code == 201
    job_id = job.get_json()["job"]["id"]

    run = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": [weak, strong]}, headers=auth_header(hr))
    body = run.get_json()

    assert run.status_code == 200
    assert [r["rank"] for r in body["results"]] == [1, 2]
    assert body["results"][0]["resume_id"] == strong
    assert body["results"][0]["overall_score"] > body["results"][1]["overall_score"]
    assert "Kubernetes" in body["results"][0]["missing_skills"]
    assert body["results"][0]["decision_note"].startswith("This score supports review")


def test_unreadable_and_foreign_resumes_are_reported_not_scored(client, storage_dir_fixture):
    hr = auth(client, "hr2@example.com", "hr")
    blank = upload(client, hr, "blank.pdf", make_pdf([]))
    job_id = client.post("/api/jobs", json={"title": "Engineer", "text": JOB_TEXT}, headers=auth_header(hr)).get_json()["job"]["id"]

    body = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": [blank, 999]}, headers=auth_header(hr)).get_json()

    assert body["results"] == []
    messages = {p["resume_id"]: p["message"] for p in body["not_screened"]}
    assert "could not be read" in messages[blank]
    assert messages[999] == "Resume not found."


def test_candidate_cannot_see_or_screen_another_users_job_or_resume(client, storage_dir_fixture):
    hr = auth(client, "hr3@example.com", "hr")
    cand = auth(client, "cand3@example.com", "candidate")
    resume_id = upload(client, hr, "hrs.pdf", make_pdf(SAMPLE_LINES))
    job_id = client.post("/api/jobs", json={"title": "Engineer", "text": JOB_TEXT}, headers=auth_header(hr)).get_json()["job"]["id"]

    assert client.get(f"/api/jobs/{job_id}", headers=auth_header(cand)).status_code == 404
    assert client.get(f"/api/jobs/{job_id}/results", headers=auth_header(cand)).status_code == 404

    # The job belongs to HR, so the candidate's attempt to screen it is refused as not found.
    response = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": [resume_id]}, headers=auth_header(cand))
    assert response.status_code == 404

    # Their own job, but someone else's resume: reported as not found, nothing scored.
    own_job = client.post("/api/jobs", json={"title": "Mine", "text": JOB_TEXT}, headers=auth_header(cand)).get_json()["job"]["id"]
    body = client.post(f"/api/jobs/{own_job}/screen", json={"resume_ids": [resume_id]}, headers=auth_header(cand)).get_json()
    assert body["results"] == []
    assert body["not_screened"][0]["message"] == "Resume not found."


def test_job_text_must_be_substantial(client, storage_dir_fixture):
    hr = auth(client, "hr4@example.com", "hr")
    response = client.post("/api/jobs", json={"title": "Engineer", "text": "Too short"}, headers=auth_header(hr))
    assert response.status_code == 422

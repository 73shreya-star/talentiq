import pytest

from app.extensions import db
from app.models import JobRequirement
from app.services import job_analysis
from tests.conftest import auth_header, register

SECTIONED = """Senior Backend Engineer
Requirements:
- Strong Python and Flask experience
- 5+ years of experience building APIs
- PostgreSQL and Docker
Nice to have:
- Kubernetes
"""


def test_sections_split_required_and_preferred():
    result = job_analysis.analyze_job(SECTIONED)
    assert {"Python", "Flask", "PostgreSQL", "Docker"} <= set(result["required_skills"])
    assert result["preferred_skills"] == ["Kubernetes"]
    assert "Kubernetes" not in result["required_skills"]
    assert result["sections_found"] == ["preferred", "required"]


def test_inline_wording_marks_a_skill_preferred():
    result = job_analysis.analyze_job("We build payment APIs. Experience with Docker is a plus.")
    assert result["preferred_skills"] == ["Docker"]
    assert "Docker" not in result["required_skills"]


def test_unlabelled_skill_is_required_by_default_and_the_rule_says_so():
    result = job_analysis.analyze_job("You will use Docker every day to ship services to customers.")
    assert "Docker" in result["required_skills"]
    assert any("Docker" in rule and "treated as required" in rule for rule in result["rules_applied"])


def test_years_are_read_from_experience_lines_only():
    assert job_analysis.analyze_job(SECTIONED)["min_years_experience"] == 5
    assert job_analysis.analyze_job("Our company has served customers for 10 years in Chennai.")["min_years_experience"] is None


def test_highest_stated_years_wins_and_missing_years_are_not_guessed():
    result = job_analysis.analyze_job("3+ years of experience with Python. 6 years of experience overall in software.")
    assert result["min_years_experience"] == 6


def test_required_wins_when_a_skill_is_both_required_and_preferred():
    text = "Requirements:\nPython\nNice to have:\nPython and Go"
    result = job_analysis.analyze_job(text)
    assert "Python" in result["required_skills"]
    assert "Python" not in result["preferred_skills"]
    assert "Go" in result["preferred_skills"]


def test_extra_skills_are_required_and_not_duplicated():
    result = job_analysis.analyze_job("Requirements:\nPython and Flask", ["kubernetes", "python"])
    assert result["required_skills"].count("Python") == 1
    assert "kubernetes" in result["required_skills"]


def test_job_creation_stores_analysis_and_api_returns_it(client, storage_dir_fixture):
    hr = register(client, email="analysis@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    created = client.post("/api/jobs", json={"title": "Backend", "text": SECTIONED, "extra_skills": ["Redis"]},
                          headers=auth_header(hr))
    assert created.status_code == 201
    body = created.get_json()
    assert body["requirements"]["min_years_experience"] == 5
    assert "Kubernetes" in body["requirements"]["preferred_skills"]
    assert "Redis" in body["requirements"]["required_skills"]

    job_id = body["job"]["id"]
    fetched = client.get(f"/api/jobs/{job_id}", headers=auth_header(hr)).get_json()
    assert fetched["requirements"] == body["requirements"]


def test_jobs_created_before_this_step_get_analysis_on_demand(client, app, storage_dir_fixture):
    hr = register(client, email="legacy@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": SECTIONED},
                         headers=auth_header(hr)).get_json()["job"]["id"]

    with app.app_context():
        db.session.execute(db.delete(JobRequirement).where(JobRequirement.job_description_id == job_id))
        db.session.commit()

    fetched = client.get(f"/api/jobs/{job_id}", headers=auth_header(hr)).get_json()
    assert fetched["requirements"]["min_years_experience"] == 5
    assert "Python" in fetched["requirements"]["required_skills"]


def test_a_later_section_does_not_inherit_the_preferred_label():
    text = "Requirements:\n- Python\nNice to have:\n- Kubernetes\nResponsibilities:\n- You will deploy services with Docker"
    result = job_analysis.analyze_job(text)
    assert result["preferred_skills"] == ["Kubernetes"]
    assert "Docker" in result["required_skills"]

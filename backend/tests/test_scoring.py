from datetime import date

from app.services import job_analysis, resume_parser, screening_engine

TODAY = date(2026, 12, 12)

JOB = """Senior Backend Engineer
Requirements:
- Strong Python and Flask experience
- 5+ years of experience building APIs
- PostgreSQL and Docker
Nice to have:
- Kubernetes
"""

STRONG = [
    "Priya Sharma",
    "priya@example.com",
    "Education",
    "B.Tech in Computer Science, Anna University, 2019",
    "Experience",
    "Software Engineer, Acme Ltd, 2020-2024",
    "Built REST APIs with Flask and PostgreSQL",
    "Projects",
    "Resume screening tool using Python and Docker",
    "Skills",
    "Python, Flask, PostgreSQL, Docker, Kubernetes, Git, Communication, Teamwork",
]

WEAK = ["Alex Doe", "alex@example.com", "Skills", "Excel, Communication"]


def score(lines, job=JOB, extra_skills=None):
    parsed = resume_parser.parse_resume("\n".join(lines), today=TODAY)
    requirements = job_analysis.analyze_job(job, extra_skills)
    return screening_engine.match_resume(parsed, requirements, job)


def component(result, key):
    return next(c for c in result["components"] if c["key"] == key)


def test_overall_score_equals_the_sum_of_shown_contributions():
    result = score(STRONG)
    assert result["overall_score"] == round(sum(c["contribution"] for c in result["components"]), 1)


def test_applied_weights_add_up_to_one_hundred_percent():
    result = score(STRONG)
    total = sum(c["weight_percent"] for c in result["components"])
    assert abs(total - 100.0) < 0.2


def test_required_skill_score_is_matched_over_required():
    result = score(STRONG)
    required = component(result, "required")
    assert required["score"] == 100.0  # Python, Flask, PostgreSQL, Docker all present


def test_preferred_skill_score_uses_preferred_list_only():
    result = score(STRONG)
    preferred = component(result, "preferred")
    assert preferred["score"] == 100.0  # Kubernetes listed in the skills section
    assert preferred["details"]["missing"] == []


def test_experience_is_matched_against_the_required_years():
    result = score(STRONG)
    experience = component(result, "experience")
    # 2020-2024 is counted as 4 years against 5 required: 80%
    assert experience["score"] == 80.0
    assert experience["details"]["counted_years"] == 4.0
    assert experience["details"]["required_years"] == 5


def test_experience_is_not_scored_when_the_job_states_no_years():
    job = "Requirements:\n- Python and Flask experience"
    result = score(STRONG, job=job)
    experience = component(result, "experience")
    assert experience["score"] is None
    assert "Experience" in result["how_scored"]["not_applicable"]
    # The shares of the weights still add up to 100 across the parts that apply.
    assert abs(sum(c["weight_percent"] for c in result["components"]) - 100.0) < 0.2


def test_unclear_dates_do_not_count_as_experience():
    lines = [
        "Alex Doe", "alex@example.com", "Experience",
        "Intern, Gamma Inc, Summer 2021 - Winter 2022",
        "Skills", "Python",
    ]
    result = score(lines)
    experience = component(result, "experience")
    assert experience["score"] == 0.0
    assert experience["details"]["counted_years"] == 0.0
    assert "clear dates" in experience["reason"]


def test_projects_are_checked_only_for_technical_skills():
    result = score(STRONG, job="Requirements:\n- Python and Docker\n- Communication\n- Teamwork")
    projects = component(result, "projects")
    assert projects["details"]["checked"] == ["Python", "Docker"]  # soft skills aren't expected in projects
    assert projects["score"] == 100.0


def test_a_resume_meeting_the_job_scores_higher_than_one_that_does_not():
    strong = score(STRONG)["overall_score"]
    weak = score(WEAK)["overall_score"]
    assert strong > weak
    assert score(WEAK)["components"][0]["score"] == 0.0


def test_the_same_inputs_always_give_the_same_score():
    assert score(STRONG) == score(STRONG)


def test_older_stored_resumes_are_not_penalised_and_say_to_upload_again():
    parsed = resume_parser.parse_resume("\n".join(STRONG), today=TODAY)
    for key in ("experience_structured", "projects_structured", "education_structured"):
        parsed.pop(key)
    requirements = job_analysis.analyze_job(JOB)
    result = screening_engine.match_resume(parsed, requirements, JOB)

    assert component(result, "experience")["score"] is None
    assert component(result, "projects")["score"] is None
    assert "upload it again" in component(result, "experience")["reason"].lower()


def test_the_result_explains_how_the_score_was_made():
    result = score(STRONG)
    assert result["how_scored"]["rule"].startswith("Each part is scored 0 to 100")
    assert "Required skills" in result["how_scored"]["formula"]
    assert result["decision_note"].startswith("This score supports review")

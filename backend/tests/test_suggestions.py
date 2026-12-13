from datetime import date

from app.services import job_analysis, resume_parser, screening_engine, suggestions

TODAY = date(2026, 12, 12)
JOB = """Senior Backend Engineer
Requirements:
- Strong Python and Flask experience
- 5+ years of experience building APIs
- PostgreSQL and Docker
Nice to have:
- Kubernetes
"""


def run(lines, job=JOB):
    parsed = resume_parser.parse_resume("\n".join(lines), today=TODAY)
    requirements = job_analysis.analyze_job(job)
    details = screening_engine.match_resume(parsed, requirements, job)
    return suggestions.build_suggestions(parsed, requirements, details), details


STRONG = [
    "Priya Sharma", "priya@example.com", "Experience",
    "Software Engineer, Acme Ltd, 2020-2024",
    "Built REST APIs with Flask and PostgreSQL",
    "Projects", "Resume screening tool using Python and Docker",
    "Skills", "Python, Flask, PostgreSQL, Docker, Git",
]


def test_missing_preferred_skill_is_suggested_at_medium_priority():
    result, _ = run(STRONG)
    item = next(i for i in result["suggestions"] if i["skill"] == "Kubernetes")
    assert item["priority"] == "medium"
    assert item["job_requirement"] == "preferred"


def test_missing_detail_lists_gaps_and_leaves_the_existing_name_list_alone():
    result, details = run(STRONG)
    assert {"skill": "Kubernetes", "job_requirement": "preferred"} in result["missing_detail"]
    assert details["missing_skills"] == []  # the plain list from the scoring engine is unchanged


def test_a_skill_the_resume_lists_is_never_suggested():
    result, _ = run(STRONG)
    suggested = {item["skill"] for item in result["suggestions"]}
    assert "Python" not in suggested and "Flask" not in suggested and "Docker" not in suggested


def test_missing_required_skill_gets_high_priority_and_names_the_requirement():
    lines = ["Priya Sharma", "priya@example.com", "Experience", "Software Engineer, Acme Ltd, 2020-2024",
             "Built services for the team", "Skills", "Python, Flask"]
    result, _ = run(lines)
    item = next(i for i in result["suggestions"] if i["skill"] == "PostgreSQL")
    assert item["priority"] == "high"
    assert item["job_requirement"] == "required"
    assert "lists it as required" in item["text"]


def test_experience_gap_names_the_years_and_mentions_unclear_dates():
    lines = ["Priya Sharma", "priya@example.com", "Experience",
             "Software Engineer, Acme Ltd, 2020-2024",
             "Intern, Gamma Inc, Summer 2021 - Winter 2022",
             "Skills", "Python, Flask, PostgreSQL, Docker"]
    result, _ = run(lines)
    item = next(i for i in result["suggestions"] if i["job_requirement"] == "experience")
    assert "5 years" in item["text"]
    assert "unclear dates" in item["text"]


def test_no_job_related_suggestion_when_every_requirement_is_met():
    job = "Requirements:\n- Python and Flask"
    result, _ = run(STRONG, job=job)
    job_related = [i for i in result["suggestions"] if i["job_requirement"] != "ats"]
    assert job_related == []
    assert all(i["priority"] == "low" for i in result["suggestions"])  # only formatting advice remains


def test_suggestions_are_ordered_by_priority():
    lines = ["Priya Sharma", "priya@example.com", "Experience", "Software Engineer, Acme Ltd, 2020-2024",
             "Built services", "Skills", "Excel"]
    result, _ = run(lines)
    order = {"high": 0, "medium": 1, "low": 2}
    priorities = [order[item["priority"]] for item in result["suggestions"]]
    assert priorities == sorted(priorities)


def test_suggestions_are_repeatable():
    assert run(STRONG)[0] == run(STRONG)[0]

import io
from datetime import date

from app.services import ranking
from tests.conftest import auth_header, register
from tests.test_resumes import make_pdf

JOB = """Backend Engineer
Requirements:
- Python and Flask experience
- PostgreSQL and Docker
Nice to have:
- Kubernetes
"""

STRONG = ["Priya Sharma", "priya@example.com", "Experience", "Engineer, Acme Ltd, 2020-2024",
          "Built REST APIs with Flask", "Projects", "Service using Python and Docker",
          "Skills", "Python, Flask, PostgreSQL, Docker, Kubernetes"]
MEDIUM = ["Anil Mehta", "anil@example.com", "Experience", "Engineer, Beta Ltd, 2021-2023",
          "Maintained services", "Skills", "Python, Flask, Docker"]
WEAK = ["Zara Khan", "zara@example.com", "Skills", "Excel, Communication"]


REAL_LABELS = {"required": "Required skills", "preferred": "Preferred skills", "experience": "Experience",
               "projects": "Project relevance", "ats": "ATS readiness"}


def _result(name, overall, contributions):
    components = [{"key": k, "label": REAL_LABELS[k], "score": v, "weight_percent": 20.0,
                   "contribution": v} for k, v in contributions.items()]
    return {"candidate_name": name, "overall_score": overall, "components": components}


def test_ranking_orders_by_overall_score():
    ordered = ranking.rank_results([
        _result("Weak", 40.0, {"required": 40.0}),
        _result("Strong", 90.0, {"required": 90.0}),
    ])
    assert [r["candidate_name"] for r in ordered] == ["Strong", "Weak"]
    assert [r["rank"] for r in ordered] == [1, 2]


def test_equal_scores_are_ordered_by_name_every_time():
    first = ranking.rank_results([_result("Beta", 70.0, {"required": 70.0}), _result("Alpha", 70.0, {"required": 70.0})])
    second = ranking.rank_results([_result("Alpha", 70.0, {"required": 70.0}), _result("Beta", 70.0, {"required": 70.0})])
    assert [r["candidate_name"] for r in first] == [r["candidate_name"] for r in second] == ["Alpha", "Beta"]


def test_reason_names_the_component_that_separates_neighbours():
    ordered = ranking.rank_results([
        _result("Top", 80.0, {"required": 40.0, "projects": 40.0}),
        _result("Next", 60.0, {"required": 20.0, "projects": 40.0}),
    ])
    reason = ordered[0]["ranking_reason"]
    assert "Required skills" in reason
    assert "20.0 points ahead" in reason


def test_tied_neighbours_say_so_rather_than_inventing_a_reason():
    ordered = ranking.rank_results([_result("A", 60.0, {"required": 60.0}), _result("B", 60.0, {"required": 60.0})])
    assert "Same overall score" in ordered[0]["ranking_reason"]


def test_comparison_table_has_one_row_per_part_and_one_cell_per_candidate():
    ordered = ranking.rank_results([_result("A", 60.0, {"required": 60.0, "ats": 50.0}),
                                    _result("B", 50.0, {"required": 50.0, "ats": 50.0})])
    table = ranking.comparison_table(ordered)
    assert table["candidates"] == ["A", "B"]
    assert [row["key"] for row in table["rows"]] == ["required", "ats"]
    assert all(len(row["cells"]) == 2 for row in table["rows"])


def _upload(client, token, name, lines):
    return client.post("/api/resumes", data={"files": (io.BytesIO(make_pdf(lines)), name)},
                       headers=auth_header(token), content_type="multipart/form-data"
                       ).get_json()["results"][0]["resume"]["id"]


def test_hr_gets_a_ranked_list_with_reasons_and_a_comparison(client, storage_dir_fixture):
    hr = register(client, email="rank@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB}, headers=auth_header(hr)).get_json()["job"]["id"]
    ids = [_upload(client, hr, "a.pdf", STRONG), _upload(client, hr, "b.pdf", MEDIUM), _upload(client, hr, "c.pdf", WEAK)]

    body = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": ids}, headers=auth_header(hr)).get_json()
    ranked = body["results"]
    assert [r["rank"] for r in ranked] == [1, 2, 3]
    assert ranked[0]["overall_score"] >= ranked[1]["overall_score"] >= ranked[2]["overall_score"]
    assert ranked[0]["ranking_reason"] != ""

    listing = client.get(f"/api/jobs/{job_id}/results", headers=auth_header(hr)).get_json()
    assert listing["comparison"]["candidates"] == [r["candidate_name"] for r in ranked]


def test_candidate_gets_analysis_without_rank_reason_or_comparison(client, storage_dir_fixture):
    cand = register(client, email="cand-rank@example.com", role="candidate").get_json()["access_token"]
    # A candidate screens against their own job description, not one created by HR.
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB}, headers=auth_header(cand)).get_json()["job"]["id"]
    own = _upload(client, cand, "mine.pdf", STRONG)

    body = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": [own]}, headers=auth_header(cand)).get_json()
    result = body["results"][0]
    assert "rank" not in result
    assert "ranking_reason" not in result
    assert "overall_score" in result and "components" in result

    listing = client.get(f"/api/jobs/{job_id}/results", headers=auth_header(cand)).get_json()
    assert "comparison" not in listing

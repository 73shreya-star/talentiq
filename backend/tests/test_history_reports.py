import io

import fitz

from tests.conftest import auth_header, register
from tests.test_ranking import JOB, STRONG
from tests.test_resumes import make_pdf


def _candidate_with_analysis(client, email):
    cand = register(client, email=email, role="candidate").get_json()["access_token"]
    client.post("/api/resumes", data={"files": (io.BytesIO(make_pdf(STRONG)), "cv.pdf")},
                headers=auth_header(cand), content_type="multipart/form-data")
    job_id = client.post("/api/jobs", json={"title": "Backend Engineer", "text": JOB},
                         headers=auth_header(cand)).get_json()["job"]["id"]
    result = client.post(f"/api/jobs/{job_id}/screen", json={}, headers=auth_header(cand)).get_json()["results"][0]
    return cand, result


def _pdf_text(data: bytes) -> str:
    document = fitz.open(stream=data, filetype="pdf")
    text = "\n".join(page.get_text() for page in document)
    document.close()
    return text


def test_screening_result_carries_a_run_id(client, storage_dir_fixture):
    _, result = _candidate_with_analysis(client, "runid@example.com")
    assert isinstance(result["run_id"], int)


def test_pdf_report_contains_the_real_score_and_key_sections(client, storage_dir_fixture):
    cand, result = _candidate_with_analysis(client, "pdf@example.com")
    response = client.get(f"/api/history/{result['run_id']}/report.pdf", headers=auth_header(cand))

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF")
    text = _pdf_text(response.data)
    assert f"{result['overall_score']} / 100" in text
    assert "Priya Sharma" in text
    assert "Score breakdown" in text
    assert "Text similarity (separate from the score)" in text
    assert "not an automatic hiring decision" in text


def test_history_lists_only_the_owners_runs(client, storage_dir_fixture):
    cand, result = _candidate_with_analysis(client, "owner-hist@example.com")
    other = register(client, email="other-hist@example.com", role="candidate").get_json()["access_token"]

    mine = client.get("/api/history", headers=auth_header(cand)).get_json()["runs"]
    theirs = client.get("/api/history", headers=auth_header(other)).get_json()["runs"]

    assert [run["id"] for run in mine] == [result["run_id"]]
    assert mine[0]["job_title"] == "Backend Engineer"
    assert theirs == []


def test_another_user_cannot_open_or_download_a_record(client, storage_dir_fixture):
    _, result = _candidate_with_analysis(client, "private-run@example.com")
    other = register(client, email="snoop@example.com", role="candidate").get_json()["access_token"]

    assert client.get(f"/api/history/{result['run_id']}", headers=auth_header(other)).status_code == 404
    assert client.get(f"/api/history/{result['run_id']}/report.pdf", headers=auth_header(other)).status_code == 404


def test_run_detail_matches_the_screening_result(client, storage_dir_fixture):
    cand, result = _candidate_with_analysis(client, "detail@example.com")
    run = client.get(f"/api/history/{result['run_id']}", headers=auth_header(cand)).get_json()["run"]

    assert run["overall_score"] == result["overall_score"]
    assert run["candidate_name"] == "Priya Sharma"


def test_screening_again_keeps_the_earlier_record(client, storage_dir_fixture):
    cand, first = _candidate_with_analysis(client, "again@example.com")
    job_id = client.get("/api/jobs", headers=auth_header(cand)).get_json()["jobs"][0]["id"]
    second = client.post(f"/api/jobs/{job_id}/screen", json={}, headers=auth_header(cand)).get_json()["results"][0]

    runs = client.get("/api/history", headers=auth_header(cand)).get_json()["runs"]
    assert len(runs) == 2
    assert second["run_id"] != first["run_id"]


def test_saved_analysis_contains_everything_the_view_page_displays(client, storage_dir_fixture):
    cand, result = _candidate_with_analysis(client, "viewpage@example.com")
    run = client.get(f"/api/history/{result['run_id']}", headers=auth_header(cand)).get_json()["run"]

    assert run["candidate_name"] == "Priya Sharma"
    assert run["resume_id"] == result["resume_id"]
    assert run["overall_score"] == result["overall_score"]
    assert run["components"] and "contribution" in run["components"][0]
    assert "checks" in run["ats"]
    assert "semantic_similarity" in run
    assert "suggestions" in run
    assert run["job_title"] == "Backend Engineer"
    assert "rank" not in run  # saved analyses for candidates are never ranked

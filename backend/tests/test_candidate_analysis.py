import io

from tests.conftest import auth_header, register
from tests.test_ranking import JOB, STRONG
from tests.test_resumes import make_pdf


def test_candidate_gets_analysis_of_their_latest_resume_without_choosing_it(client, storage_dir_fixture):
    cand = register(client, email="auto@example.com", role="candidate").get_json()["access_token"]
    client.post("/api/resumes", data={"files": (io.BytesIO(make_pdf(STRONG)), "cv.pdf")},
                headers=auth_header(cand), content_type="multipart/form-data")
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(cand)).get_json()["job"]["id"]

    body = client.post(f"/api/jobs/{job_id}/screen", json={}, headers=auth_header(cand)).get_json()

    assert len(body["results"]) == 1
    result = body["results"][0]
    assert result["candidate_name"] == "Priya Sharma"
    assert "overall_score" in result and "components" in result and "suggestions" in result
    assert "rank" not in result and "ranking_reason" not in result


def test_candidate_without_a_resume_is_told_to_upload_one(client, storage_dir_fixture):
    cand = register(client, email="noresume@example.com", role="candidate").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(cand)).get_json()["job"]["id"]

    response = client.post(f"/api/jobs/{job_id}/screen", json={}, headers=auth_header(cand))
    assert response.status_code == 422
    assert response.get_json()["code"] == "no_resume"


def test_hr_still_must_choose_resumes(client, storage_dir_fixture):
    hr = register(client, email="hrchoose@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(hr)).get_json()["job"]["id"]
    response = client.post(f"/api/jobs/{job_id}/screen", json={}, headers=auth_header(hr))
    assert response.status_code == 422
    assert response.get_json()["code"] == "no_resumes"

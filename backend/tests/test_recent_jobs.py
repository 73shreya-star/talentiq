import io

from tests.conftest import auth_header, register
from tests.test_ranking import JOB, MEDIUM, STRONG
from tests.test_resumes import make_pdf


def _upload(client, token, name, lines):
    return client.post("/api/resumes", data={"files": (io.BytesIO(make_pdf(lines)), name)},
                       headers=auth_header(token), content_type="multipart/form-data"
                       ).get_json()["results"][0]["resume"]["id"]


def test_hr_sees_only_their_own_jobs_newest_first(client, storage_dir_fixture):
    hr = register(client, email="jobs-own@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    other = register(client, email="jobs-other@example.com", role="hr", company_name="Beta Ltd").get_json()["access_token"]
    client.post("/api/jobs", json={"title": "First role", "text": JOB}, headers=auth_header(hr))
    client.post("/api/jobs", json={"title": "Second role", "text": JOB}, headers=auth_header(hr))
    client.post("/api/jobs", json={"title": "Not mine", "text": JOB}, headers=auth_header(other))

    jobs = client.get("/api/jobs", headers=auth_header(hr)).get_json()["jobs"]

    assert [job["title"] for job in jobs] == ["Second role", "First role"]


def test_reopening_a_job_returns_its_ranked_results_for_hr(client, storage_dir_fixture):
    hr = register(client, email="reopen@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(hr)).get_json()["job"]["id"]
    ids = [_upload(client, hr, "a.pdf", STRONG), _upload(client, hr, "b.pdf", MEDIUM)]
    client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": ids}, headers=auth_header(hr))

    body = client.get(f"/api/jobs/{job_id}/results", headers=auth_header(hr)).get_json()

    assert [r["rank"] for r in body["results"]] == [1, 2]
    assert body["comparison"]["candidates"] == [r["candidate_name"] for r in body["results"]]


def test_a_job_with_no_screenings_returns_no_results(client, storage_dir_fixture):
    hr = register(client, email="empty-job@example.com", role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(hr)).get_json()["job"]["id"]

    body = client.get(f"/api/jobs/{job_id}/results", headers=auth_header(hr)).get_json()
    assert body["results"] == []
    assert body["comparison"] is None

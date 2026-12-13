import io

from tests.conftest import auth_header, register
from tests.test_ranking import JOB, MEDIUM, STRONG
from tests.test_resumes import make_pdf


def _upload(client, token, name, lines):
    return client.post("/api/resumes", data={"files": (io.BytesIO(make_pdf(lines)), name)},
                       headers=auth_header(token), content_type="multipart/form-data"
                       ).get_json()["results"][0]["resume"]["id"]


def _screened_job(client, email):
    hr = register(client, email=email, role="hr", company_name="Acme Ltd").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(hr)).get_json()["job"]["id"]
    ids = [_upload(client, hr, "a.pdf", STRONG), _upload(client, hr, "b.pdf", MEDIUM)]
    results = client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": ids},
                          headers=auth_header(hr)).get_json()["results"]
    return hr, job_id, results


def _status(client, token, job_id, resume_id, status):
    return client.put(f"/api/jobs/{job_id}/candidates/{resume_id}/status",
                      json={"status": status}, headers=auth_header(token))


def _listed(client, token, job_id):
    return {r["resume_id"]: r.get("shortlist_status") for r in
            client.get(f"/api/jobs/{job_id}/results", headers=auth_header(token)).get_json()["results"]}


def test_hr_can_shortlist_and_the_status_is_listed(client, storage_dir_fixture):
    hr, job_id, results = _screened_job(client, "sl1@example.com")
    target = results[0]["resume_id"]

    assert _status(client, hr, job_id, target, "shortlisted").status_code == 200
    statuses = _listed(client, hr, job_id)
    assert statuses[target] == "shortlisted"
    assert [v for k, v in statuses.items() if k != target] == [None]


def test_status_survives_running_the_screening_again(client, storage_dir_fixture):
    hr, job_id, results = _screened_job(client, "sl2@example.com")
    target = results[0]["resume_id"]
    _status(client, hr, job_id, target, "in_review")

    ids = [r["resume_id"] for r in results]
    client.post(f"/api/jobs/{job_id}/screen", json={"resume_ids": ids}, headers=auth_header(hr))

    assert _listed(client, hr, job_id)[target] == "in_review"


def test_clearing_the_status_removes_it(client, storage_dir_fixture):
    hr, job_id, results = _screened_job(client, "sl3@example.com")
    target = results[0]["resume_id"]
    _status(client, hr, job_id, target, "not_selected")
    _status(client, hr, job_id, target, None)

    assert _listed(client, hr, job_id)[target] is None


def test_unknown_status_is_rejected(client, storage_dir_fixture):
    hr, job_id, results = _screened_job(client, "sl4@example.com")
    response = _status(client, hr, job_id, results[0]["resume_id"], "hired")
    assert response.status_code == 422


def test_candidates_cannot_set_status_and_do_not_see_it(client, storage_dir_fixture):
    cand = register(client, email="sl-cand@example.com", role="candidate").get_json()["access_token"]
    job_id = client.post("/api/jobs", json={"title": "Backend", "text": JOB},
                         headers=auth_header(cand)).get_json()["job"]["id"]
    own = _upload(client, cand, "mine.pdf", STRONG)
    client.post(f"/api/jobs/{job_id}/screen", json={}, headers=auth_header(cand))

    assert _status(client, cand, job_id, own, "shortlisted").status_code == 403
    listed = client.get(f"/api/jobs/{job_id}/results", headers=auth_header(cand)).get_json()["results"]
    assert all("shortlist_status" not in r for r in listed)


def test_another_recruiter_cannot_set_status_on_someone_elses_job(client, storage_dir_fixture):
    _, job_id, results = _screened_job(client, "sl5@example.com")
    other = register(client, email="sl5-other@example.com", role="hr", company_name="Beta Ltd").get_json()["access_token"]
    assert _status(client, other, job_id, results[0]["resume_id"], "shortlisted").status_code == 404


def test_a_candidate_not_yet_screened_cannot_be_marked(client, storage_dir_fixture):
    hr, job_id, _ = _screened_job(client, "sl6@example.com")
    unscreened = _upload(client, hr, "new.pdf", STRONG[:-1] + ["Extra skill line for a new unique file"])
    assert _status(client, hr, job_id, unscreened, "shortlisted").status_code == 404

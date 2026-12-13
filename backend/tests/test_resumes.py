import io

import fitz
import pytest
from docx import Document

from app.services import resume_parser
from tests.conftest import auth_header, register

SAMPLE_LINES = [
    "Priya Sharma",
    "priya.sharma@example.com | +91 98765 43210",
    "Summary",
    "Backend developer with four years of experience.",
    "Education",
    "B.Tech in Computer Science, Anna University, 2019",
    "Experience",
    "Software Engineer, Acme Ltd, 2020-2024",
    "Built REST APIs with Flask and PostgreSQL",
    "Projects",
    "Resume screening tool using Python and Docker",
    "Skills",
    "Python, Flask, SQL, Docker, Git, Communication, Teamwork",
]


def make_pdf(lines) -> bytes:
    document = fitz.open()
    page = document.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 16
    data = document.tobytes()
    document.close()
    return data


def make_docx(lines) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.fixture
def storage_dir(app, tmp_path):
    app.config["LOCAL_STORAGE_DIR"] = str(tmp_path / "storage")
    return tmp_path / "storage"


def token_for(client, email, role="candidate", **extra):
    body = {"role": role, "email": email}
    if role == "hr":
        extra.setdefault("company_name", "Acme Ltd")
    response = register(client, **body, **extra)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["access_token"]


def upload(client, token, *files):
    data = {"files": [(io.BytesIO(content), name) for name, content in files]}
    return client.post("/api/resumes", data=data, headers=auth_header(token), content_type="multipart/form-data")


# ---------- parser (pure logic) ----------

def test_parser_extracts_contact_skills_and_sections():
    parsed = resume_parser.parse_resume("\n".join(SAMPLE_LINES))

    assert parsed["contact"]["name"] == "Priya Sharma"
    assert parsed["contact"]["email"] == "priya.sharma@example.com"
    assert "98765" in parsed["contact"]["phone"]
    assert "Python" in parsed["skills"]["technical"]
    assert "PostgreSQL" in parsed["skills"]["technical"]
    assert "Teamwork" in parsed["skills"]["soft"]
    assert parsed["education"][0].startswith("B.Tech")
    assert parsed["projects"] == ["Resume screening tool using Python and Docker"]


def test_parser_does_not_invent_missing_fields():
    parsed = resume_parser.parse_resume("Some notes about a person who wrote a long enough line of text here.")

    assert parsed["contact"]["email"] is None
    assert parsed["contact"]["phone"] is None
    assert parsed["experience"] == []
    assert "No email address was found." in parsed["warnings"]


def test_parser_rejects_text_that_is_too_short():
    with pytest.raises(resume_parser.ResumeParseError):
        resume_parser.parse_resume("Hi")


# ---------- upload ----------

def test_candidate_uploads_pdf_and_sees_parsed_details(client, storage_dir):
    token = token_for(client, "cand@example.com")
    response = upload(client, token, ("priya.pdf", make_pdf(SAMPLE_LINES)))
    body = response.get_json()

    assert response.status_code == 201
    assert body["created"] == 1
    resume = body["results"][0]["resume"]
    assert resume["parse_status"] == "ready"
    assert resume["parsed"]["contact"]["email"] == "priya.sharma@example.com"


def test_docx_upload_is_parsed(client, storage_dir):
    token = token_for(client, "docx@example.com")
    response = upload(client, token, ("cv.docx", make_docx(SAMPLE_LINES)))

    assert response.status_code == 201
    assert response.get_json()["results"][0]["resume"]["parsed"]["contact"]["name"] == "Priya Sharma"


def test_file_is_stored_privately_under_random_key(client, storage_dir):
    token = token_for(client, "store@example.com")
    upload(client, token, ("my resume.pdf", make_pdf(SAMPLE_LINES)))

    stored = list(storage_dir.rglob("*.pdf"))
    assert len(stored) == 1
    assert "my resume" not in stored[0].name  # original filename never used on disk


def test_wrong_extension_is_rejected(client, storage_dir):
    token = token_for(client, "ext@example.com")
    response = upload(client, token, ("notes.txt", b"plain text file content here"))

    assert response.status_code == 422
    result = response.get_json()["results"][0]
    assert result["status"] == "error"
    assert "PDF and DOCX" in result["message"]


def test_fake_pdf_is_rejected_by_content_check(client, storage_dir):
    token = token_for(client, "fake@example.com")
    response = upload(client, token, ("fake.pdf", b"this is not really a pdf at all"))

    assert response.get_json()["results"][0]["message"] == "This file is not a valid PDF."


def test_empty_file_is_rejected(client, storage_dir):
    token = token_for(client, "empty@example.com")
    response = upload(client, token, ("empty.pdf", b""))

    assert response.get_json()["results"][0]["message"] == "The file is empty."


def test_image_only_pdf_is_saved_with_failed_status(client, storage_dir):
    token = token_for(client, "scan@example.com")
    blank = make_pdf([])
    response = upload(client, token, ("scan.pdf", blank))
    resume = response.get_json()["results"][0]["resume"]

    assert resume["parse_status"] == "failed"
    assert "No readable text" in resume["parse_error"]


def test_candidate_cannot_upload_second_resume(client, storage_dir):
    token = token_for(client, "limit@example.com")
    upload(client, token, ("one.pdf", make_pdf(SAMPLE_LINES)))
    response = upload(client, token, ("two.pdf", make_pdf(SAMPLE_LINES[:-1] + ["Extra line for a different file"])))

    assert response.status_code == 409
    assert response.get_json()["code"] == "resume_limit"


def test_same_file_twice_is_rejected_as_duplicate(client, storage_dir):
    token = token_for(client, "dup@example.com", role="hr")
    content = make_pdf(SAMPLE_LINES)
    upload(client, token, ("a.pdf", content))
    response = upload(client, token, ("a-copy.pdf", content))

    assert response.get_json()["results"][0]["message"] == "This resume was already uploaded."


def test_hr_bulk_upload_stores_each_file_independently(client, storage_dir):
    token = token_for(client, "hrbulk@example.com", role="hr")
    response = upload(
        client,
        token,
        ("good1.pdf", make_pdf(SAMPLE_LINES)),
        ("bad.txt", b"not allowed here"),
        ("good2.docx", make_docx(SAMPLE_LINES[:-1] + ["Another line to make the file unique"])),
    )
    body = response.get_json()

    assert response.status_code == 201
    assert body["created"] == 2
    assert body["failed"] == 1
    assert len(client.get("/api/resumes", headers=auth_header(token)).get_json()["resumes"]) == 2


def test_upload_requires_login(client, storage_dir):
    response = client.post("/api/resumes", data={"files": (io.BytesIO(b"x"), "a.pdf")}, content_type="multipart/form-data")
    assert response.status_code == 401


# ---------- ownership ----------

def test_user_cannot_see_another_users_resume(client, storage_dir):
    owner_token = token_for(client, "owner@example.com")
    other_token = token_for(client, "other@example.com")
    resume_id = upload(client, owner_token, ("mine.pdf", make_pdf(SAMPLE_LINES))).get_json()["results"][0]["resume"]["id"]

    seen = client.get(f"/api/resumes/{resume_id}", headers=auth_header(other_token))
    assert seen.status_code == 404  # same answer as a resume that doesn't exist

    listing = client.get("/api/resumes", headers=auth_header(other_token)).get_json()["resumes"]
    assert listing == []


def test_user_cannot_delete_another_users_resume(client, storage_dir):
    owner_token = token_for(client, "keeper@example.com")
    other_token = token_for(client, "intruder@example.com")
    resume_id = upload(client, owner_token, ("keep.pdf", make_pdf(SAMPLE_LINES))).get_json()["results"][0]["resume"]["id"]

    response = client.delete(f"/api/resumes/{resume_id}", headers=auth_header(other_token))
    assert response.status_code == 404
    assert client.get(f"/api/resumes/{resume_id}", headers=auth_header(owner_token)).status_code == 200


def test_owner_can_delete_own_resume(client, storage_dir):
    token = token_for(client, "deleter@example.com")
    resume_id = upload(client, token, ("gone.pdf", make_pdf(SAMPLE_LINES))).get_json()["results"][0]["resume"]["id"]

    assert client.delete(f"/api/resumes/{resume_id}", headers=auth_header(token)).status_code == 200
    assert client.get(f"/api/resumes/{resume_id}", headers=auth_header(token)).status_code == 404
    assert list(storage_dir.rglob("*.pdf")) == []  # the stored file is removed too

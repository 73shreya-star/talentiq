import io
import shutil

import fitz
import pytest
import pytesseract
from PIL import Image, ImageDraw, ImageFont

from app.services import resume_parser
from tests.test_resumes import auth_header, storage_dir, token_for  # noqa: F401  (fixtures and helpers)

TESSERACT_INSTALLED = shutil.which("tesseract") is not None or __import__("os").path.exists(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
needs_tesseract = pytest.mark.skipif(not TESSERACT_INSTALLED, reason="Tesseract OCR is not installed")

LINES = ["PRIYA SHARMA", "priya.sharma@example.com", "EXPERIENCE", "Software Engineer at Acme Ltd", "SKILLS", "Python Flask SQL"]


def make_image_pdf(lines) -> bytes:
    """A PDF whose only content is a picture of the text, like a scanned resume."""
    canvas = Image.new("RGB", (1700, 1100), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=44)
    y = 80
    for line in lines:
        draw.text((80, y), line, fill="black", font=font)
        y += 90
    buffer = io.BytesIO()
    canvas.save(buffer, format="PNG")

    document = fitz.open()
    page = document.new_page(width=612, height=396)
    page.insert_image(page.rect, stream=buffer.getvalue())
    data = document.tobytes()
    document.close()
    return data


def test_missing_tesseract_gives_a_clear_message(monkeypatch):
    def not_installed():
        raise RuntimeError("tesseract is not installed")

    monkeypatch.setattr(pytesseract, "get_tesseract_version", not_installed)
    with pytest.raises(resume_parser.ResumeParseError, match="Tesseract OCR program"):
        resume_parser.extract_text(make_image_pdf(LINES), "pdf")


@needs_tesseract
def test_image_only_pdf_is_read_with_ocr(client, storage_dir):
    token = token_for(client, "ocr@example.com")
    response = client.post(
        "/api/resumes",
        data={"files": (io.BytesIO(make_image_pdf(LINES)), "scan.pdf")},
        headers=auth_header(token),
        content_type="multipart/form-data",
    )
    resume = response.get_json()["results"][0]["resume"]

    assert resume["parse_status"] == "ready"
    # OCR accuracy varies between Tesseract builds, so check the parts that matter:
    # the person's name and the domain. Exact letters are not required.
    email = resume["parsed"]["contact"]["email"]
    assert email is not None
    assert "priya" in email.lower()
    assert email.lower().endswith("@example.com")
    assert "Python" in resume["parsed"]["skills"]["technical"]


@needs_tesseract
def test_text_pdfs_still_use_normal_reading(monkeypatch):
    calls = []
    monkeypatch.setattr(resume_parser, "_ocr_document", lambda *a, **k: calls.append(1) or "")
    document = fitz.open()
    page = document.new_page()
    for index, line in enumerate(["Priya Sharma", "priya.sharma@example.com", "Python Flask SQL skills here"]):
        page.insert_text((72, 72 + index * 16), line, fontsize=11)
    data = document.tobytes()
    document.close()

    text = resume_parser.extract_text(data, "pdf")
    assert "priya.sharma@example.com" in text
    assert calls == []  # OCR was not needed

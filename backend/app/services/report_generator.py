"""Step 9: PDF screening report. Built from the saved result, so the PDF always matches the screen."""
import io
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#172554")


def build_report(snapshot: dict, created_at: str) -> bytes:
    styles = getSampleStyleSheet()
    body, small = styles["BodyText"], styles["Italic"]
    heading = styles["Heading3"]
    story = [
        Paragraph("<font color='#172554'><b>TalentIQ screening report</b></font>", styles["Title"]),
        Paragraph(
            f"<b>Job:</b> {escape(snapshot.get('job_title') or 'Untitled')}"
            + (f" · {escape(snapshot['job_company'])}" if snapshot.get("job_company") else ""),
            body,
        ),
        Paragraph(f"<b>Candidate:</b> {escape(snapshot.get('candidate_name') or 'Unnamed')}", body),
        Paragraph(f"<b>Screened:</b> {escape(created_at)}", body),
        Spacer(1, 4 * mm),
        Paragraph(f"<font size='20'><b>Overall score: {snapshot['overall_score']} / 100</b></font>", body),
        Paragraph(f"<b>How it was scored:</b> {escape(snapshot['how_scored']['formula'])}", small),
        Paragraph(escape(snapshot["how_scored"]["rule"]), small),
        Spacer(1, 4 * mm),
    ]

    if snapshot.get("ranking_reason"):
        story += [Paragraph(f"<b>Ranking:</b> {escape(snapshot['ranking_reason'])}", body), Spacer(1, 3 * mm)]

    story.append(Paragraph("Score breakdown", heading))
    rows = [["Part", "Score", "Weight", "Contribution", "Reason"]]
    for c in snapshot["components"]:
        rows.append([
            c["label"],
            "not scored" if c["score"] is None else str(c["score"]),
            f"{c['weight_percent']}%",
            str(c["contribution"]),
            Paragraph(escape(c["reason"]), small),
        ])
    table = Table(rows, colWidths=[38 * mm, 22 * mm, 18 * mm, 26 * mm, 70 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story += [table, Spacer(1, 4 * mm)]

    story.append(Paragraph("Skills", heading))
    story.append(Paragraph(f"<b>Matching:</b> {escape(', '.join(snapshot['matched_skills']) or 'none')}", body))
    story.append(Paragraph(f"<b>Missing required:</b> {escape(', '.join(snapshot['missing_skills']) or 'none')}", body))
    story.append(Paragraph(
        f"<b>Missing preferred:</b> {escape(', '.join(snapshot.get('missing_preferred', [])) or 'none')}", body))
    story.append(Spacer(1, 3 * mm))

    ats = snapshot["ats"]
    story.append(Paragraph(f"ATS readiness: {ats['score']}", heading))
    for check in ats["checks"]:
        mark = "passed" if check["passed"] else "to fix"
        story.append(Paragraph(f"{escape(check['label'])}: {mark}"
                               + ("" if check["passed"] else f" — {escape(check['advice'])}"), body))
    story.append(Spacer(1, 3 * mm))

    semantic = snapshot.get("semantic_similarity", {})
    story.append(Paragraph("Text similarity (separate from the score)", heading))
    if semantic.get("available"):
        story.append(Paragraph(
            f"{semantic['score']} using {escape(semantic['model'])}. Not included in the overall score.", body))
    else:
        story.append(Paragraph(escape(semantic.get("reason", "Not run.")), body))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("Suggestions", heading))
    suggestions = snapshot.get("suggestions", [])
    if suggestions:
        for item in suggestions:
            story.append(Paragraph(f"[{escape(item['priority'])}] {escape(item['text'])}", body))
    else:
        story.append(Paragraph(escape(snapshot.get("suggestions_message") or "No gaps were found."), body))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Not yet included: " + escape("; ".join(snapshot.get("not_run", []))), small))
    story.append(Paragraph(escape(snapshot.get("decision_note", "")), small))

    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                                 topMargin=18 * mm, bottomMargin=18 * mm, title="TalentIQ screening report")
    document.build(story)
    return buffer.getvalue()

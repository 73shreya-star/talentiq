from datetime import date

from app.services import resume_parser, structured_parser

TODAY = date(2026, 12, 12)


def test_education_line_gives_degree_field_institution_and_year():
    entry = structured_parser.parse_education(["B.Tech in Computer Science, Anna University, 2019"])[0]
    assert entry["degree"] == "B.Tech"
    assert entry["field"] == "Computer Science"
    assert entry["institution"] == "Anna University"
    assert entry["year"] == 2019


def test_bachelor_of_arts_is_read_with_its_field():
    entry = structured_parser.parse_education(["Bachelor of Arts, City College, 2018"])[0]
    assert entry["degree"] == "Bachelor"
    assert entry["field"] == "Arts"
    assert entry["institution"] == "City College"
    assert entry["year"] == 2018


def test_missing_education_details_stay_empty_not_guessed():
    entry = structured_parser.parse_education(["Diploma in Electronics"])[0]
    assert entry["degree"] == "Diploma"
    assert entry["field"] == "Electronics"
    assert entry["institution"] is None
    assert entry["year"] is None


def test_year_range_gives_approximate_duration_and_keeps_details():
    result = structured_parser.parse_experience(
        ["Software Engineer, Acme Ltd, 2020-2024", "Built REST APIs with Flask"], TODAY
    )
    entry = result["entries"][0]
    assert entry["title"] == "Software Engineer"
    assert entry["employer"] == "Acme Ltd"
    assert entry["duration_years"] == 4.0
    assert entry["approximate"] is True
    assert entry["details"] == ["Built REST APIs with Flask"]


def test_month_range_to_present_is_exact_and_marked_current():
    result = structured_parser.parse_experience(["Backend Developer at Beta Corp (Jan 2020 – Present)"], TODAY)
    entry = result["entries"][0]
    assert entry["title"] == "Backend Developer"
    assert entry["employer"] == "Beta Corp"
    assert entry["is_current"] is True
    assert entry["approximate"] is False
    assert entry["duration_years"] == 6.9  # Jan 2020 to Dec 2026, 83 months


def test_unclear_dates_are_not_turned_into_a_number_or_counted():
    result = structured_parser.parse_experience(["Intern, Gamma Inc, Summer 2021 - Winter 2022"], TODAY)
    entry = result["entries"][0]
    assert entry["dates_clear"] is False
    assert entry["duration_years"] is None
    assert result["summary"]["entries_counted"] == 0
    assert result["summary"]["entries_with_unclear_dates"] == 1


def test_total_experience_sums_only_entries_with_known_duration():
    result = structured_parser.parse_experience(
        [
            "Software Engineer, Acme Ltd, 2020-2024",
            "Backend Developer at Beta Corp (Jan 2020 – Present)",
            "Intern, Gamma Inc, Summer 2021 - Winter 2022",
        ],
        TODAY,
    )
    assert result["summary"]["entries_counted"] == 2
    assert result["summary"]["total_years"] == 10.9
    assert result["summary"]["approximate"] is True


def test_project_name_and_technologies_come_from_the_text():
    project = structured_parser.parse_projects(["Resume screening tool using Python and Docker"])[0]
    assert project["name"] == "Resume screening tool"
    assert project["technologies"] == ["Python", "Docker"]


def test_full_resume_includes_structured_sections_and_keeps_old_fields_as_text():
    lines = [
        "Priya Sharma",
        "priya@example.com",
        "Education",
        "B.Tech in Computer Science, Anna University, 2019",
        "Experience",
        "Software Engineer, Acme Ltd, 2020-2024",
        "Built REST APIs with Flask and PostgreSQL",
        "Projects",
        "Resume screening tool using Python and Docker",
    ]
    parsed = resume_parser.parse_resume("\n".join(lines), today=TODAY)

    assert parsed["education_structured"][0]["institution"] == "Anna University"
    assert parsed["experience_structured"]["summary"]["entries_counted"] == 1
    assert parsed["projects_structured"][0]["technologies"] == ["Python", "Docker"]
    # The original fields stay as plain text, so the current results page keeps working.
    assert isinstance(parsed["education"][0], str)
    assert isinstance(parsed["experience"][0], str)

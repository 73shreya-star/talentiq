from app.services import job_analysis, resume_parser, skill_catalog


def names(text):
    return {skill.name for skill in skill_catalog.match_skills(text)}


def test_synonyms_map_to_the_canonical_skill():
    found = names("Built services on k8s with postgres and golang")
    assert {"Kubernetes", "PostgreSQL", "Go"} <= found


def test_phrase_synonyms_match():
    assert {"Node.js", "Power BI", "CI/CD", "REST API"} <= names(
        "Used Node js, PowerBI dashboards, CI-CD pipelines and RESTful services"
    )


def test_go_inside_an_ordinary_sentence_is_not_the_language():
    assert "Go" not in names("We go to market quickly with the team")
    assert "Go" not in names("Go to market with our sales team")


def test_go_in_a_skills_list_is_the_language():
    assert "Go" in names("Python, Go, Docker")
    assert "Go" in names("Python and Go")


def test_short_skills_do_not_match_inside_other_words():
    found = names("An excellent digital marketing team with dynamic goals")
    assert not {"Excel", "Git", "Java"} & found


def test_java_does_not_match_inside_javascript():
    found = names("JavaScript developer")
    assert "JavaScript" in found
    assert "Java" not in found


def test_sql_does_not_match_inside_mysql_or_postgresql():
    assert names("MySQL and PostgreSQL databases") >= {"MySQL", "PostgreSQL"}
    assert "SQL" not in names("MySQL and PostgreSQL databases")


def test_soft_skills_are_marked_soft():
    details = resume_parser.extract_skill_details("Strong team player and good communication skills", [])
    assert "Teamwork" in details["soft"]
    assert "Communication" in details["soft"]
    assert details["technical"] == []


def test_skills_are_grouped_by_category():
    details = resume_parser.extract_skill_details("Python services on Docker", [])
    assert "Python" in details["by_category"]["Programming languages"]
    assert "Docker" in details["by_category"]["Cloud and DevOps"]


def test_unlisted_skills_are_kept_and_labelled_not_dropped():
    lines = [
        "Priya Sharma",
        "priya@example.com",
        "Skills",
        "Python, Quantum Gizmo, Docker",
        "Experience",
        "Engineer at Acme building services for customers today",
    ]
    parsed = resume_parser.parse_resume("\n".join(lines))

    assert "Python" in parsed["skills"]["technical"]
    assert "Docker" in parsed["skills"]["technical"]
    assert "Quantum Gizmo" in parsed["skills"]["unrecognised"]
    assert "Python" not in parsed["skills"]["unrecognised"]


def test_known_skills_are_not_listed_as_unrecognised():
    assert resume_parser.extract_skill_details("", ["Python, Docker"])["unrecognised"] == []


def test_job_analysis_uses_the_same_synonyms():
    result = job_analysis.analyze_job("Requirements:\n- Experience with k8s and postgres")
    assert {"Kubernetes", "PostgreSQL"} <= set(result["required_skills"])

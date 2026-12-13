"""Skill catalogue with synonyms and categories (Step 2).

A skill is matched only as a whole word or phrase, so "Java" doesn't match inside "JavaScript",
"SQL" doesn't match inside "MySQL", and "Go" only matches the language when written as Go or Golang.
Each match records its category, so skills can be grouped in the results.
"""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    kind: str  # "technical" or "soft"
    patterns: tuple


# "Go" is also an everyday verb, so the bare word counts only when it's capitalised and isn't
# followed by a common English word (e.g. "Go to market" is not the language, "Python and Go" is).
GO_LANGUAGE = re.compile(
    r"(?<![A-Za-z0-9+#])Go(?![A-Za-z0-9+#])"
    r"(?!\s+(?:to|for|with|on|in|live|ahead|back|forward|through|over|about|from|it|a|an|at|by|as|up|down|out)\b)"
)


def _skill(name, category, kind, terms=None, patterns=None):
    if patterns is None:
        terms = terms or [name]
        patterns = tuple(
            re.compile(r"(?<![A-Za-z0-9+#])" + re.escape(term) + r"(?![A-Za-z0-9+#])", re.IGNORECASE)
            for term in terms
        )
    return Skill(name, category, kind, tuple(patterns))


PROG, FRAME, WEB, DB, CLOUD, DATA, TEST, METHOD = (
    "Programming languages", "Frameworks and libraries", "Web and APIs", "Databases",
    "Cloud and DevOps", "Data and AI", "Testing and design", "Methods and tools",
)

CATALOG = [
    # Programming languages
    _skill("Python", PROG, "technical", ["Python", "python3"]),
    _skill("Java", PROG, "technical"),
    _skill("JavaScript", PROG, "technical", ["JavaScript", "Javascript"]),
    _skill("TypeScript", PROG, "technical"),
    _skill("C++", PROG, "technical", ["C++"]),
    _skill("C#", PROG, "technical", ["C#", "C-sharp"]),
    _skill("Go", PROG, "technical", patterns=[
        re.compile(r"(?<![A-Za-z0-9+#])(?:Golang|Go language|Go programming)(?![A-Za-z0-9+#])", re.IGNORECASE),
        GO_LANGUAGE,
    ]),
    _skill("Ruby", PROG, "technical"),
    _skill("PHP", PROG, "technical"),
    _skill("Kotlin", PROG, "technical"),
    _skill("Swift", PROG, "technical"),
    _skill("Rust", PROG, "technical"),
    _skill("Scala", PROG, "technical"),
    _skill("Dart", PROG, "technical"),
    _skill("MATLAB", PROG, "technical"),

    # Frameworks and libraries
    _skill("Flask", FRAME, "technical"),
    _skill("Django", FRAME, "technical"),
    _skill("FastAPI", FRAME, "technical"),
    _skill("Spring", FRAME, "technical", ["Spring Framework", "Spring"]),
    _skill("Spring Boot", FRAME, "technical"),
    _skill("React", FRAME, "technical", ["React", "ReactJS", "React.js"]),
    _skill("Angular", FRAME, "technical"),
    _skill("Vue.js", FRAME, "technical", ["Vue.js", "VueJS"]),
    _skill("Node.js", FRAME, "technical", ["Node.js", "NodeJS", "Node js"]),
    _skill("Express.js", FRAME, "technical", ["Express.js", "ExpressJS"]),
    _skill(".NET", FRAME, "technical", [".NET", "ASP.NET"]),
    _skill("Ruby on Rails", FRAME, "technical", ["Ruby on Rails", "Rails"]),
    _skill("Laravel", FRAME, "technical"),
    _skill("Next.js", FRAME, "technical", ["Next.js", "NextJS"]),
    _skill("Hibernate", FRAME, "technical"),
    _skill("Bootstrap", FRAME, "technical"),
    _skill("Tailwind CSS", FRAME, "technical", ["Tailwind CSS", "Tailwind"]),

    # Web and APIs
    _skill("HTML", WEB, "technical", ["HTML", "HTML5"]),
    _skill("CSS", WEB, "technical", ["CSS", "CSS3"]),
    _skill("REST API", WEB, "technical", ["REST API", "REST APIs", "RESTful", "RESTful API", "RESTful APIs"]),
    _skill("GraphQL", WEB, "technical"),
    _skill("Microservices", WEB, "technical", ["Microservices", "Microservice"]),

    # Databases
    _skill("SQL", DB, "technical"),
    _skill("MySQL", DB, "technical"),
    _skill("PostgreSQL", DB, "technical", ["PostgreSQL", "Postgres", "Postgresql"]),
    _skill("MongoDB", DB, "technical", ["MongoDB", "Mongo"]),
    _skill("Redis", DB, "technical"),
    _skill("SQLite", DB, "technical"),
    _skill("Oracle Database", DB, "technical", ["Oracle Database", "Oracle DB", "Oracle"]),
    _skill("Elasticsearch", DB, "technical"),
    _skill("Cassandra", DB, "technical"),
    _skill("DynamoDB", DB, "technical"),
    _skill("Firebase", DB, "technical"),

    # Cloud and DevOps
    _skill("AWS", CLOUD, "technical", ["AWS", "Amazon Web Services"]),
    _skill("Microsoft Azure", CLOUD, "technical", ["Azure", "Microsoft Azure"]),
    _skill("Google Cloud", CLOUD, "technical", ["Google Cloud", "Google Cloud Platform", "GCP"]),
    _skill("Docker", CLOUD, "technical"),
    _skill("Kubernetes", CLOUD, "technical", ["Kubernetes", "k8s", "kube"]),
    _skill("Terraform", CLOUD, "technical"),
    _skill("Ansible", CLOUD, "technical"),
    _skill("Jenkins", CLOUD, "technical"),
    _skill("GitHub Actions", CLOUD, "technical"),
    _skill("CI/CD", CLOUD, "technical", ["CI/CD", "CI-CD", "CICD"]),
    _skill("Linux", CLOUD, "technical"),
    _skill("Git", CLOUD, "technical"),
    _skill("GitHub", CLOUD, "technical"),
    _skill("Nginx", CLOUD, "technical"),
    _skill("Apache Kafka", CLOUD, "technical", ["Apache Kafka", "Kafka"]),
    _skill("RabbitMQ", CLOUD, "technical"),

    # Data and AI
    _skill("Pandas", DATA, "technical"),
    _skill("NumPy", DATA, "technical"),
    _skill("Scikit-learn", DATA, "technical", ["Scikit-learn", "sklearn", "scikit learn"]),
    _skill("TensorFlow", DATA, "technical"),
    _skill("PyTorch", DATA, "technical"),
    _skill("Machine Learning", DATA, "technical"),
    _skill("Deep Learning", DATA, "technical"),
    _skill("NLP", DATA, "technical", ["NLP", "Natural Language Processing"]),
    _skill("Apache Spark", DATA, "technical", ["Apache Spark", "PySpark", "Spark"]),
    _skill("Hadoop", DATA, "technical"),
    _skill("Tableau", DATA, "technical"),
    _skill("Power BI", DATA, "technical", ["Power BI", "PowerBI", "Power-BI"]),
    _skill("Excel", DATA, "technical", ["Excel", "Microsoft Excel"]),
    _skill("Matplotlib", DATA, "technical"),
    _skill("Data Analysis", DATA, "technical", ["Data Analysis", "Data analytics"]),

    # Testing and design
    _skill("Selenium", TEST, "technical"),
    _skill("JUnit", TEST, "technical"),
    _skill("pytest", TEST, "technical"),
    _skill("Figma", TEST, "technical"),
    _skill("Photoshop", TEST, "technical", ["Photoshop", "Adobe Photoshop"]),

    # Methods and tools
    _skill("Agile", METHOD, "technical"),
    _skill("Scrum", METHOD, "technical"),
    _skill("Jira", METHOD, "technical"),
    _skill("Confluence", METHOD, "technical"),

    # Soft skills
    _skill("Communication", "Soft skills", "soft", ["Communication", "Communication skills", "Communicator"]),
    _skill("Teamwork", "Soft skills", "soft", ["Teamwork", "Team player", "Team work"]),
    _skill("Leadership", "Soft skills", "soft", ["Leadership", "Leader"]),
    _skill("Problem solving", "Soft skills", "soft", ["Problem solving", "Problem-solving", "Problem solver"]),
    _skill("Time management", "Soft skills", "soft"),
    _skill("Adaptability", "Soft skills", "soft"),
    _skill("Critical thinking", "Soft skills", "soft"),
    _skill("Project management", "Soft skills", "soft", ["Project management", "Project planning"]),
    _skill("Collaboration", "Soft skills", "soft"),
    _skill("Presentation skills", "Soft skills", "soft", ["Presentation skills"]),
]


def match_skills(text: str) -> list[Skill]:
    """Every catalogue skill mentioned in the text, in catalogue order."""
    return [skill for skill in CATALOG if any(p.search(text) for p in skill.patterns)]

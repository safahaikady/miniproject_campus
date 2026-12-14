
import re
import sqlite3
from pathlib import Path

DB_FILE = (
    Path(__file__).resolve().parents[2].parent
    / "data"
    / "campusvoice.db"
)

STOP_WORDS = {
    "what", "when", "where", "which", "who", "whom",
    "how", "why", "is", "are", "was", "were", "the",
    "a", "an", "in", "at", "of", "to", "for", "on",
    "and", "or", "me", "tell", "about", "please",
    "can", "could", "do", "does", "i", "we", "you",
    "my", "your", "our", "college", "mitra",
    "smvitm", "smvit", "join", "joining", "this",
    "that", "there", "their", "it", "information",
    "give", "show", "explain", "know", "details",
    "available", "provide", "provided"
}

DEPARTMENTS = {
    "cse": ("Computer Science & Engineering",
            ["cse", "computer science", "computer science engineering"]),
    "ece": ("Electronics & Communication Engineering",
            ["ece", "electronics", "electronics and communication"]),
    "aiml": ("Artificial Intelligence and Machine Learning",
             ["aiml", "ai ml", "artificial intelligence and machine learning"]),
    "aids": ("Artificial Intelligence and Data Science",
             ["aids", "ai ds", "artificial intelligence and data science"]),
    "mba": ("Business Administration (MBA)",
            ["mba", "business administration"]),
    "mechanical": ("Mechanical Engineering", ["mechanical", "mech"]),
    "civil": ("Civil Engineering", ["civil engineering"])
}


def connect_db():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    return connection


def load_chunks():
    try:
        with connect_db() as connection:
            rows = connection.execute("""
                SELECT id, topic, section, text, source_url
                FROM college_chunks
            """).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as error:
        print("SQLite search error:", error)
        return []


def get_words(text):
    words = re.findall(r"[a-zA-Z0-9]+", str(text).lower())
    return {
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


def fetch_chunks(topic=None, section=None, text_contains=None):
    try:
        with connect_db() as connection:
            sql = """
                SELECT id, topic, section, text, source_url
                FROM college_chunks
                WHERE 1=1
            """
            params = []

            if topic:
                sql += " AND LOWER(topic) = LOWER(?)"
                params.append(topic)

            if section:
                sql += " AND LOWER(section) = LOWER(?)"
                params.append(section)

            if text_contains:
                sql += " AND LOWER(text) LIKE ?"
                params.append("%" + text_contains.lower() + "%")

            rows = connection.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

    except sqlite3.Error as error:
        print("SQLite retrieval error:", error)
        return []


def find_section(section_name):
    rows = fetch_chunks(section=section_name)
    return rows[0] if rows else None


def clean_answer(text):
    text = str(text or "")
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s*[-*]\s+", "• ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def is_navigation_chunk(chunk):
    text = chunk.get("text", "")
    if not text:
        return True

    cleaned = clean_answer(text)
    words = cleaned.split()
    link_count = len(re.findall(r"\]\(", text))

    return link_count > 20 and len(words) < 100


def make_result(chunk, score=1.0):
    if chunk is None:
        return None

    answer_text = clean_answer(chunk.get("text", ""))

    if len(answer_text) > 1500:
        answer_text = answer_text[:1500].rsplit(" ", 1)[0] + "..."

    return {
        "topic": chunk.get("topic", "College Information"),
        "section": chunk.get("section", ""),
        "text": answer_text,
        "score": round(score, 2)
    }


def make_combined_result(results):
    results = [r for r in results if r]

    if not results:
        return None

    answer_parts = []
    topics = []

    for result in results:
        if result["topic"] not in topics:
            topics.append(result["topic"])

        heading = result["section"] or result["topic"]
        answer_parts.append(heading + ":\n" + result["text"])

    combined_text = "\n\n".join(answer_parts)

    if len(combined_text) > 3000:
        combined_text = combined_text[:3000].rsplit(" ", 1)[0] + "..."

    return {
        "topic": topics[0],
        "section": "Related Information",
        "text": combined_text,
        "score": max(r["score"] for r in results)
    }


def make_admission_overview():
    sections = [
        "Offered Courses",
        "Eligibility Criteria",
        "CET (KEA) Admission",
        "COMED-K Admission",
        "Management Quota"
    ]

    results = []

    for section in sections:
        rows = fetch_chunks(section=section)
        if rows:
            results.append(make_result(rows[0]))

    return make_combined_result(results)


def contains_any(question, phrases):
    return any(phrase in question for phrase in phrases)


def find_department(question):
    q = question.lower()

    for code, (topic, aliases) in DEPARTMENTS.items():
        for alias in aliases:
            if alias in q:
                return code, topic

    return None, None


def search_department(question):
    code, topic = find_department(question)

    if not topic:
        return None

    rows = fetch_chunks(topic=topic)

    if not rows:
        return None

    preferred = [
        row for row in rows
        if row["section"].strip().lower() == "general"
        and "about department" in row["text"].lower()
        and not is_navigation_chunk(row)
    ]

    if preferred:
        return make_result(preferred[0], 1.5)

    useful = [row for row in rows if not is_navigation_chunk(row)]

    return make_result(useful[0], 1.0) if useful else None


def search_principal():
    rows = fetch_chunks(
        topic="Computer Science & Engineering",
        text_contains="Professor and Principal"
    )

    if not rows:
        rows = fetch_chunks(text_contains="Professor and Principal")

    if not rows:
        return None

    row = rows[0]
    name = row["section"].strip()

    return {
        "topic": row["topic"],
        "section": "Principal",
        "text": (
            "Principal of SMVITM: " + name
            + "\nDesignation: Professor and Principal"
        ),
        "score": 1.5
    }


def search_location():
    rows = fetch_chunks(
        topic="About Smvitm",
        section="About SMVITM"
    )

    if rows:
        return make_result(rows[0], 1.5)

    rows = fetch_chunks(
        topic="B.E. Program Admissions",
        section="Contact Us"
    )

    return make_result(rows[0], 1.2) if rows else None


def search_facilities():
    rows = fetch_chunks(topic="Facilities")

    for row in rows:
        original_text = row["text"]

        if (
            "[Infrastructure]" in original_text
            and "[Central Library]" in original_text
        ):
            start = original_text.find("[Infrastructure]")
            facility_text = original_text[start:]

            facilities = re.findall(
                r"\[([^\]]+)\]\([^)]*\)",
                facility_text
            )

            if facilities:
                return {
                    "topic": "Facilities",
                    "section": "Campus Facilities",
                    "text": "The facilities available at SMVITM include: "
                    + ", ".join(facilities),
                    "score": 1.5
                }

    return None
def search_placements():
    sections = [
        "ABOUT CELL",
        "Top Recruiters",
        "Our Training Partners",
        "Our Internship Partners",
        "Placement Records"
    ]

    results = []

    for section in sections:
        rows = fetch_chunks(
            topic="B.E Placement Cell",
            section=section
        )

        for row in rows:
            if not is_navigation_chunk(row):
                results.append(make_result(row, 1.3))
                break

    if results:
        return make_combined_result(results)

    rows = fetch_chunks(topic="Placements")
    useful = [row for row in rows if not is_navigation_chunk(row)]

    return make_result(useful[0], 1.0) if useful else None


def search_courses():
    rows = fetch_chunks(
        topic="B.E. Program Admissions",
        section="Offered Courses"
    )

    if not rows:
        return None

    text = rows[0]["text"]

    text = re.split(
        r"Admission to the First Year",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    return {
        "topic": "B.E. Program Admissions",
        "section": "Offered Courses",
        "text": clean_answer(text),
        "score": 1.5
    }
def search_college_info(question):
    question_lower = re.sub(
        r"\s+", " ", question.lower()
    ).strip()

    if not question_lower:
        return None

    query_words = get_words(question)

    if contains_any(question_lower, [
        "principal", "college head", "head of the college"
    ]):
        return search_principal()

    if contains_any(question_lower, [
        "where is", "location", "located",
        "college address", "college location",
        "address of", "where can i find"
    ]):
        return search_location()

    department_code, department_topic = find_department(question_lower)

    if department_topic and (
        contains_any(question_lower, [
            "department", "branch", "about", "hod",
            "faculty", "course", "tell me", "information",
            "staff", "teacher", "teachers"
        ]) or len(query_words) <= 3
    ):
        return search_department(question_lower)

    if contains_any(question_lower, [
        "facilities", "facility", "infrastructure",
        "campus amenities", "campus facilities"
    ]):
        return search_facilities()

    if contains_any(question_lower, [
        "placement", "placements", "recruiters",
        "companies visiting", "internship partners",
        "placement opportunities", "training partners"
    ]):
        return search_placements()

    if contains_any(question_lower, [
    "courses offered",
    "course are offered",
    "courses are offered",
    "offered courses",
    "which courses",
    "what courses",
    "branches offered",
    "engineering courses",
    "programs offered"
]):
        return search_courses()

    if contains_any(question_lower, [
        "eligibility", "eligible", "qualification",
        "minimum marks", "percentage required"
    ]):
        rows = fetch_chunks(section="Eligibility Criteria")
        return make_result(rows[0]) if rows else None

    if contains_any(question_lower, [
        "kcet", "kea", "cet", "government quota"
    ]):
        rows = fetch_chunks(section="CET (KEA) Admission")
        return make_result(rows[0]) if rows else None

    if contains_any(question_lower, ["comedk", "comed-k"]):
        rows = fetch_chunks(section="COMED-K Admission")
        return make_result(rows[0]) if rows else None

    if contains_any(question_lower, [
        "management quota", "management seat"
    ]):
        rows = fetch_chunks(section="Management Quota")
        return make_result(rows[0]) if rows else None

    if contains_any(question_lower, [
        "lateral entry", "diploma", "second year",
        "2nd year", "dcet"
    ]):
        rows = fetch_chunks(section="Lateral Entry (2nd Year)")
        return make_result(rows[0]) if rows else None

    joining_phrases = [
        "admission procedure", "admission procedures",
        "admission process", "how can i join",
        "how to join", "how do i join",
        "how to get admission", "how can i get admission",
        "how do i get admission", "how to apply",
        "ways to get admission", "admission to engineering",
        "join smvitm", "join the college", "join this college",
        "i want to join", "i wish to join",
        "apply for engineering", "apply to smvitm"
    ]

    if (
        contains_any(question_lower, joining_phrases)
        or (
            any(word in question_lower.split() for word in ["join", "joining"])
            and any(word in question_lower for word in [
                "smvitm", "smvit", "college",
                "engineering", "institute"
            ])
        )
    ):
        return make_admission_overview()

    if not query_words:
        return None

    chunks = load_chunks()

    if not chunks:
        return None

    scored_chunks = []

    for chunk in chunks:
        if is_navigation_chunk(chunk):
            continue

        content_words = get_words(chunk.get("text", ""))
        topic_words = get_words(chunk.get("topic", ""))
        section_words = get_words(chunk.get("section", ""))

        matched_content = query_words.intersection(content_words)
        matched_topic = query_words.intersection(topic_words)
        matched_section = query_words.intersection(section_words)

        if not (
            matched_content or matched_topic or matched_section
        ):
            continue

        score = (
            len(matched_content)
            + len(matched_section) * 1.5
            + len(matched_topic) * 2.0
        )

        score += len(matched_content) / max(len(query_words), 1)

        scored_chunks.append((score, chunk))

    if not scored_chunks:
        return None

    scored_chunks.sort(key=lambda item: item[0], reverse=True)

    best_score = scored_chunks[0][0]

    selected = [
        make_result(chunk, score)
        for score, chunk in scored_chunks
        if score >= max(2.0, best_score * 0.75)
    ][:3]

    return make_combined_result(selected)

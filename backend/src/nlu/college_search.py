"""Retrieval over the college knowledge base (table college_chunks).

Two ways in:
  * by_category()        - the question's topic is already known,
  * search_college_info() - free-text search (BM25 ranking) with strict
                            thresholds, so unrelated text is never returned.
"""
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path

DB_FILE = Path(__file__).resolve().parents[2].parent / "data" / "campusvoice.db"

STOP_WORDS = set("""what when where which who whom how why is are was were the a an in at of to for on and or me
tell about please can could do does i we you my your our college mitra smvitm smvit join joining this that
there their it information give show explain know details available provide provided any have has near campus
institute much many also get want need""".split())

# Used for chunks that have no category yet (for example rows made by an older crawler).
CATEGORY_HINTS = [
    ("language lab", "labs"), ("wi-fi", "wifi"), ("wifi", "wifi"), ("medical", "medical"), ("atm ", "atm"),
    ("stationery", "stationery"), ("address", "address"), ("locate", "address"),
    ("hostel", "hostel"), ("librar", "library"), ("placement", "placements"), ("recruit", "placements"),
    ("scholarship", "scholarship"), ("transport", "transport"), ("cafeteria", "canteen"),
    ("canteen", "canteen"), ("sports", "sports"), ("laborator", "labs"), (" lab", "labs"),
    ("eligib", "eligibility"), ("offered courses", "courses"), ("admission", "admissions"),
    ("contact", "contact"), ("facilit", "facilities"), ("principal", "principal"),
    ("about smvitm", "about"),
]


def guess_category(topic: str, section: str, url: str = "") -> str:
    """Section heading first, then page title, then web address."""
    for value in (section, topic, url.replace("-", " ").replace("/", " ")):
        low = " " + (value or "").lower() + " "
        for needle, category in CATEGORY_HINTS:
            if needle in low:
                return category
    return "general"


def clean_answer(text):
    text = str(text or "")
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s*[-*]\s+", "• ", text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def is_navigation_chunk(chunk):
    text = chunk.get("text") or ""
    links = len(re.findall(r"\]\(", text))
    words = len(clean_answer(text).split())
    return words < 3 or (links > 8 and words < links * 12)


def load_chunks(db_file=None):
    try:
        con = sqlite3.connect(db_file or DB_FILE)
        con.row_factory = sqlite3.Row
        try:
            rows = [dict(r) for r in con.execute("SELECT * FROM college_chunks ORDER BY id")]
        finally:
            con.close()
    except sqlite3.Error as error:
        print("SQLite search error:", error)
        return []
    seen, out = set(), []
    for row in rows:
        key = " ".join(clean_answer(row.get("text")).lower().split())
        if key in seen or is_navigation_chunk(row):
            continue
        seen.add(key)
        row["category"] = row.get("category") or guess_category(
            row.get("topic"), row.get("section"), row.get("source_url") or "")
        out.append(row)
    return out


def by_category(category, db_file=None, limit=4):
    """Chunks of one topic.  Freshly crawled pages replace starter text."""
    rows = [r for r in load_chunks(db_file) if r["category"] == category]
    crawled = [r for r in rows if r.get("origin") != "seed"]
    # ignore a crawl that only found a stray line or two about the topic
    if sum(len(r["text"]) for r in crawled) >= 60:
        rows = crawled
    # payment/bank details are not what people ask about
    rows = [r for r in rows if not re.search(r"\bNEFT\b|account number|IFSC", r["text"], re.I)]
    # passages whose heading names the topic come first
    rows.sort(key=lambda r: guess_category("", r.get("section") or "") != category)
    return rows[:limit]


def _stem(word):
    for end in ("ies", "es", "s", "ing"):
        if word.endswith(end) and len(word) - len(end) >= 3:
            return word[:-len(end)] + ("y" if end == "ies" else "")
    return word


def get_words(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", str(text).lower())
            if w not in STOP_WORDS and len(w) > 1]


def search_college_info(question, db_file=None, limit=2):
    """Best matching passage(s), or None when nothing matches well enough.

    score = share of the question's meaningful words found in the passage.
    Every word must be found for short questions, two thirds for longer ones.
    """
    query = list(dict.fromkeys(get_words(question)))
    chunks = load_chunks(db_file)
    if not query or not chunks:
        return None
    docs = [Counter(get_words(f"{c.get('topic', '')} {c.get('section', '')} {clean_answer(c['text'])}"))
            for c in chunks]
    average = sum(sum(d.values()) for d in docs) / len(docs)
    need = len(query) if len(query) <= 2 else math.ceil(len(query) * 2 / 3)
    scored = []
    for chunk, doc in zip(chunks, docs):
        matched = [w for w in query if w in doc]
        if len(matched) < need:
            continue
        length = sum(doc.values())
        score = 0.0
        for w in matched:
            df = sum(1 for d in docs if w in d)
            idf = math.log(1 + (len(docs) - df + 0.5) / (df + 0.5))
            score += idf * doc[w] * 2.2 / (doc[w] + 1.2 * (0.25 + 0.75 * length / average))
        scored.append((score, len(matched) / len(query), chunk))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    best = scored[0][0]
    chosen = [s for s in scored if s[0] >= best * 0.8][:limit]
    parts = [clean_answer(s[2]["text"]) for s in chosen]
    text = "\n\n".join(parts)
    if len(text) > 900:
        text = text[:900].rsplit(" ", 1)[0] + " ..."
    top = chosen[0][2]
    return {"topic": top.get("topic") or "College Information", "section": top.get("section") or "",
            "text": text, "category": top["category"], "score": round(chosen[0][1], 2)}

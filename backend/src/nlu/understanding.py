"""Turns a visitor's sentence into (intent, department/place, details).

How it works:
  1. clean the text and fix small spelling mistakes against the vocabulary,
  2. find the department or campus place that is mentioned,
  3. find which CONCEPTS (see concepts.py) the words point to,
  4. combine them with a few priority rules,
  5. use the previous answer for follow-up questions ("and its faculty?").
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .concepts import CONCEPTS, FILLER
from .entities import DEPARTMENT_IDS, ENTITIES
from .fuzzy import ratio
from .matcher import normalize, has_kannada

EXTRA_ALIASES = {
    "cse": ["computer science and engineering", "cs department", "cs branch", "comp sci", "ಸಿಎಸ್"],
    "ece": ["electronics and communication engineering", "ec department", "ec branch", "e and c", "ಇಸಿ"],
    "aiml": ["ai and machine learning", "artificial intelligence and ml", "machine learning",
             "ಎಐ ಎಂಎಲ್", "ಎಐಎಂಎಲ್", "ಮೆಷಿನ್ ಲರ್ನಿಂಗ್"],
    "aids": ["aids", "data science", "ai data", "ಎಐ ಡಿಎಸ್", "ಎಐಡಿಎಸ್", "ಡೇಟಾ ಸೈನ್ಸ್"],
    "mech": ["mechanical engineering"],
    "mba": ["business management"],
}
# Phrases that name an OFFICE or GATE; their words must not count as topics.
PLACE_PHRASES = [
    "admission office", "admissions office", "admission counter", "placement cell", "principal office",
    "principal s office", "principals office", "accounts office", "accounts section", "fee counter",
    "main gate", "main entrance", "ಪ್ರವೇಶ ಕಚೇರಿ", "ಪ್ರವೇಶ ದ್ವಾರ", "ಪ್ರಾಂಶುಪಾಲರ ಕಚೇರಿ",
]
MAP_PLACES = {"library", "canteen", "auditorium", "sports", "parking", "entrance", "admin",
              "nursing", "labs", "temple"}

# intent name used for each information concept (old names are kept)
TOPIC_ORDER = ["scholarship", "fees", "address", "contact", "wifi", "medical", "hostel", "placements", "transport", "library", "labs", "canteen",
               "sports", "atm", "stationery", "eligibility", "admissions", "timings",
               "courses", "facilities", "departments", "about"]


def _phrases():
    out = []
    for concept, words in CONCEPTS.items():
        for w in words.split():
            out.append((concept, normalize(w.replace("_", " "))))
    return out


PHRASES = _phrases()
LATIN_VOCAB = {w for _, p in PHRASES for w in p.split() if w.isascii()} | {
    w for w in FILLER if w.isascii()} | {
    w for names in list(ENTITIES.values()) + list(EXTRA_ALIASES.values())
    for n in names if n.isascii() for w in n.split()}
CORRECTABLE = sorted(w for w in LATIN_VOCAB if len(w) >= 4)


def _close(word: str, target: str) -> bool:
    """One typo (two for long words), including swapped letters."""
    if abs(len(word) - len(target)) > 2 or word[0] != target[0]:
        return False
    prev2, prev = None, list(range(len(target) + 1))
    for i, a in enumerate(word, 1):
        cur = [i]
        for j, b in enumerate(target, 1):
            d = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b))
            if prev2 and j > 1 and a == target[j - 2] and word[i - 2] == b:
                d = min(d, prev2[j - 2] + 1)
            cur.append(d)
        prev2, prev = prev, cur
    return prev[-1] <= (2 if len(word) >= 8 else 1)


def correct_spelling(q: str) -> str:
    out = []
    for w in q.split():
        if w.isascii() and w.isalpha() and len(w) >= 4 and w not in LATIN_VOCAB \
                and w.rstrip("s") not in LATIN_VOCAB:
            near = [t for t in CORRECTABLE if _close(w, t) or _close(w.rstrip("s"), t)]
            if near:
                w = max(near, key=lambda t: ratio(w, t))
        out.append(w)
    return " ".join(out)


def _find(phrase: str, q: str):
    """Positions (start, end) where a phrase occurs in the cleaned text."""
    if phrase.isascii():
        pat = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?:s|es)?(?![a-z0-9])"
    elif len(phrase) <= 1:
        pat = r"(?<!\S)" + re.escape(phrase) + r"(?!\S)"
    else:
        pat = r"(?<!\S)" + re.escape(phrase) + r"\S*"
    return [m.span() for m in re.finditer(pat, q)]


def find_entities(q: str):
    """All departments / places mentioned, longest name first, without overlaps."""
    names = []
    for source in (ENTITIES, EXTRA_ALIASES):
        for ent, aliases in source.items():
            names += [(normalize(a), ent) for a in aliases]
    names.sort(key=lambda x: -len(x[0]))
    found, taken = [], []
    for name, ent in names:
        for s, e in _find(name, q):
            if not any(s < te and ts < e for ts, te in taken):
                taken.append((s, e))
                found.append((s, ent, q[s:e]))
    return [(ent, text) for _, ent, text in sorted(found)]


@dataclass
class Question:
    intent: str
    entity: str | None = None
    confidence: float = 0.0
    text: str = ""
    concepts: set = field(default_factory=set)
    unknown: list = field(default_factory=list)   # words the kiosk does not know
    follow_up: bool = False


def analyse(raw: str, matcher=None, context: dict | None = None) -> Question:
    q = correct_spelling(normalize(raw))
    if not q:
        return Question("fallback", text=q)

    masked = q
    for phrase in PLACE_PHRASES:
        masked = masked.replace(normalize(phrase), " ")

    entities = find_entities(q)
    departments = [e for e, _ in entities if e in DEPARTMENT_IDS]
    places = [e for e, _ in entities if e not in DEPARTMENT_IDS]

    concepts, covered = set(), []
    for concept, phrase in PHRASES:
        spans = _find(phrase, masked)
        if spans:
            concepts.add(concept)
            covered += [masked[s:e] for s, e in spans]
    covered_words = {w for c in covered for w in c.split()} | {w for _, t in entities for w in t.split()}
    unknown = [w for w in masked.split()
               if w not in covered_words and w not in FILLER and w.rstrip("s") not in FILLER
               and not w.isdigit() and len(w) > 1 and w.isascii()]

    ctx = context or {}
    ctx_dept = ctx.get("entity") if ctx.get("entity") in DEPARTMENT_IDS else None
    dept = departments[0] if departments else None
    words = set(q.split())
    pronoun = bool(words & {"its", "their", "that", "there", "they", "it", "same"}) or "ಅದರ" in q or "ಅಲ್ಲಿ" in q
    short_follow = len(q.split()) <= 4 and (q.startswith(("and ", "what about", "how about")) or q.startswith("ಮತ್ತೆ"))

    def out(intent, entity=None, conf=90.0, follow=False):
        return Question(intent, entity, conf, q, concepts, unknown, follow)

    topics = [t for t in TOPIC_ORDER if t in concepts]

    # "and the faculty?" / "what about electronics?" after a department answer
    if dept and short_follow and ctx.get("intent") in ("hod", "faculty", "fees", "location") and not (
            concepts - {"about", "who"}):
        return out(ctx["intent"], dept, follow=True)

    # --- greetings and small talk (only when nothing else was asked) ---
    if matcher is not None and not (concepts - {"who", "about", "timings"}) and not entities:
        p = matcher.parse(raw)
        if p.intent in ("greeting", "thanks", "bye", "help", "about_mitra") and len(unknown) <= 1:
            return out(p.intent, conf=p.confidence)

    # --- people ---
    if "principal" in concepts and "where" not in concepts:
        return out("principal")
    if "hod" in concepts or ("head" in words and dept):
        d = dept or ctx_dept
        return out("hod", d, follow=bool(d and not dept))
    if "faculty" in concepts and not ({"placements", "scholarship"} & concepts):
        d = dept or ctx_dept
        return out("faculty", d, follow=bool(d and not dept))

    # --- money ---
    if "scholarship" in concepts:
        return out("scholarship")
    if "fees" in concepts:
        ent = "hostel" if "hostel" in concepts else "bus" if "transport" in concepts else dept
        if ent is None and (pronoun or short_follow or len(q.split()) <= 3):
            ent = ctx.get("entity")
        return out("fees", ent)

    # --- directions inside the campus / to the college ---
    office = next((p for p in PLACE_PHRASES if normalize(p) in q), None)
    if "where" in concepts:
        if places and places[0] in MAP_PLACES:
            return out("location", places[0], 95)
        if dept:
            return out("location", dept, 95)
        if "principal" in concepts:
            return out("location", "admin", 95)
    if office and places:
        return out("location" if "where" in concepts or len(q.split()) <= 4 else "entity_info", places[0])

    # --- information topics ---
    if topics:
        topic = topics[0]
        # "courses in the hostel" never happens; "study room" -> library wins by order above
        if topic in ("courses", "departments"):
            if dept:
                return out("location" if "where" in concepts else "entity_info", dept)
            return out("courses" if "courses" in concepts else "departments")
        if topic == "eligibility":
            return out("eligibility", dept)
        if topic == "admissions":
            return out("admissions", dept)
        if topic == "timings":
            other = places[0] if places else ("library" if "library" in concepts else None)
            return out("timings", other)
        if topic == "about" and dept:
            return out("entity_info", dept)
        if topic == "about" and places:
            return out("entity_info", places[0])
        if topic == "labs" and dept:
            return out("department_labs", dept)
        if topic in ("hostel", "library", "labs", "canteen", "sports"):
            return out("entity_info", topic)
        if topic == "address":
            return out("college_location")
        if topic == "facilities":
            if places:
                return out("entity_info", places[0])
            return out("facilities")
        return out("about_college" if topic == "about" else topic)

    if "where" in concepts and (words & {"college", "smvitm", "smvit", "institute", "you", "campus"}
                                or "ಕಾಲೇಜು" in q or "ಕಾಲೇಜ್" in q):
        return out("college_location")
    if places:
        return out("entity_info", places[0], 85)
    if dept:
        previous = ctx.get("intent")
        if (short_follow or len(q.split()) <= 2) and previous in ("hod", "faculty", "fees", "location"):
            return out(previous, dept, follow=True)
        return out("entity_info", dept, 92)
    if "where" in concepts:
        if ctx_dept and pronoun:
            return out("location", ctx_dept, follow=True)
        if not unknown:
            return out("location")
    if "principal" in concepts:
        return out("principal")
    if re.search(r"\bise\b|information science", q):
        return out("courses")
    return out("search", None, 0.0)

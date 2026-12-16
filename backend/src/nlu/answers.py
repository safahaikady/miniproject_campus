"""Composes the final answer for an understood question.

Facts come only from the database.  When something is not there, Mitra says so.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3

from ..database.migrate import DEPARTMENT_NAMES
from . import college_search as search
from .entities import DEPARTMENT_IDS

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ADMISSION_PHONE = "+91 9611615001"
OFFICE_PHONE = "+91 7483031199"

S = {
    "en": {
        "unknown": "Sorry, I don't have that information. Please ask the college office: {phone}.",
        "no_fees": "I don't have verified fee figures, so I won't guess. Please ask the Admission Office: {phone}.",
        "no_timings": "I don't have verified timings. Please ask the college office: {phone}.",
        "missing": "I don't have information about {what}. Here is what I do have.\n",
        "english_only": "",
        "none_listed": "I don't have that information for {name}. Please ask the college office: {phone}.",
        "faculty": "{name} has {n} faculty members listed.",
        "hod": "The Head of {name} is {hod}.",
        "no_hod": "I don't have the name of the HOD of {name}.",
        "cabin": "The department is in the {where}.",
        "civil": "Civil Engineering is not in the B.E. branches currently listed on the admissions page. Please confirm with the Admission Office: {phone}.",
        "person": "{name} is {designation}, {department}.",
    },
    "kn": {
        "unknown": "ಕ್ಷಮಿಸಿ, ಆ ಮಾಹಿತಿ ನನ್ನ ಬಳಿ ಇಲ್ಲ. ದಯವಿಟ್ಟು ಕಾಲೇಜು ಕಚೇರಿಯನ್ನು ಕೇಳಿ: {phone}.",
        "no_fees": "ದೃಢೀಕರಿಸಿದ ಶುಲ್ಕ ವಿವರ ನನ್ನ ಬಳಿ ಇಲ್ಲ. ದಯವಿಟ್ಟು ಪ್ರವೇಶ ಕಚೇರಿಯನ್ನು ಕೇಳಿ: {phone}.",
        "no_timings": "ದೃಢೀಕರಿಸಿದ ಸಮಯದ ಮಾಹಿತಿ ನನ್ನ ಬಳಿ ಇಲ್ಲ. ದಯವಿಟ್ಟು ಕಾಲೇಜು ಕಚೇರಿಯನ್ನು ಕೇಳಿ: {phone}.",
        "missing": "{what} ಬಗ್ಗೆ ಮಾಹಿತಿ ನನ್ನ ಬಳಿ ಇಲ್ಲ. ಇರುವ ಮಾಹಿತಿ ಇಲ್ಲಿದೆ.\n",
        "english_only": "ಈ ಮಾಹಿತಿ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಮಾತ್ರ ಇದೆ:\n",
        "none_listed": "{name} ಬಗ್ಗೆ ಆ ಮಾಹಿತಿ ನನ್ನ ಬಳಿ ಇಲ್ಲ. ಕಾಲೇಜು ಕಚೇರಿಯನ್ನು ಕೇಳಿ: {phone}.",
        "faculty": "{name} ವಿಭಾಗದಲ್ಲಿ {n} ಅಧ್ಯಾಪಕರಿದ್ದಾರೆ.",
        "hod": "{name} ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು {hod}.",
        "no_hod": "{name} ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರ ಹೆಸರು ನನ್ನ ಬಳಿ ಇಲ್ಲ.",
        "cabin": "ವಿಭಾಗವು {where}ದಲ್ಲಿದೆ.",
        "civil": "ಪ್ರವೇಶ ಪುಟದಲ್ಲಿರುವ ಬಿ.ಇ. ವಿಭಾಗಗಳಲ್ಲಿ ಸಿವಿಲ್ ಎಂಜಿನಿಯರಿಂಗ್ ಇಲ್ಲ. ಪ್ರವೇಶ ಕಚೇರಿಯಲ್ಲಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ: {phone}.",
        "person": "{name}: {designation}, {department}.",
    },
    "tu": {
        "unknown": "ಕ್ಷಮಿಸಿ, ಆ ಮಾಹಿತಿ ಎನ್ನಡ ಇಜ್ಜಿ. ಕಾಲೇಜು ಕಚೇರಿಡ್ ಕೇಣ್ಲೆ: {phone}.",
        "no_fees": "ಖಚಿತವಾಯಿನ ಫೀಸ್ ವಿವರ ಎನ್ನಡ ಇಜ್ಜಿ. ಪ್ರವೇಶ ಕಚೇರಿಡ್ ಕೇಣ್ಲೆ: {phone}.",
        "no_timings": "ಖಚಿತವಾಯಿನ ಸಮಯ ಎನ್ನಡ ಇಜ್ಜಿ. ಕಾಲೇಜು ಕಚೇರಿಡ್ ಕೇಣ್ಲೆ: {phone}.",
        "missing": "{what} ಬಗ್ಗೆ ಮಾಹಿತಿ ಎನ್ನಡ ಇಜ್ಜಿ. ಉಪ್ಪುನ ಮಾಹಿತಿ ಇಂದು.\n",
        "english_only": "ಈ ಮಾಹಿತಿ ಇಂಗ್ಲಿಷ್‌ಡ್ ಮಾತ್ರ ಉಂಡು:\n",
        "none_listed": "{name} ಬಗ್ಗೆ ಆ ಮಾಹಿತಿ ಎನ್ನಡ ಇಜ್ಜಿ. ಕಾಲೇಜು ಕಚೇರಿಡ್ ಕೇಣ್ಲೆ: {phone}.",
        "faculty": "{name} ವಿಭಾಗೊಡು {n} ಅಧ್ಯಾಪಕೆರ್ ಉಲ್ಲೆರ್.",
        "hod": "{name} ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥೆರ್ {hod}.",
        "no_hod": "{name} ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥೆರೆ ಪುದರ್ ಎನ್ನಡ ಇಜ್ಜಿ.",
        "cabin": "ವಿಭಾಗ {where}ಡ್ ಉಂಡು.",
        "civil": "ಪ್ರವೇಶ ಪುಟೊಡು ಇತ್ತೆ ಉಪ್ಪುನ ಬಿ.ಇ. ವಿಭಾಗೊಲೆಡ್ ಸಿವಿಲ್ ಇಜ್ಜಿ. ಪ್ರವೇಶ ಕಚೇರಿಡ್ ಕೇಣ್ಲೆ: {phone}.",
        "person": "{name}: {designation}, {department}.",
    },
}

TITLES = {
    "en": {"courses": "Courses Offered", "eligibility": "Eligibility", "principal": "Principal",
           "college_location": "College Address", "facilities": "Campus Facilities", "faculty": "Faculty Members",
           "wifi": "Wi-Fi", "medical": "Medical Aid", "atm": "ATM", "stationery": "Stationery",
           "hostel": "Hostel", "unknown": "Not available"},
    "kn": {"courses": "ಕೋರ್ಸ್‌ಗಳು", "eligibility": "ಅರ್ಹತೆ", "principal": "ಪ್ರಾಂಶುಪಾಲರು",
           "college_location": "ಕಾಲೇಜು ವಿಳಾಸ", "facilities": "ಸೌಲಭ್ಯಗಳು", "faculty": "ಅಧ್ಯಾಪಕರು",
           "wifi": "ವೈ-ಫೈ", "medical": "ವೈದ್ಯಕೀಯ ನೆರವು", "atm": "ಎಟಿಎಂ", "stationery": "ಸ್ಟೇಷನರಿ",
           "hostel": "ಹಾಸ್ಟೆಲ್", "unknown": "ಮಾಹಿತಿ ಇಲ್ಲ"},
    "tu": {"courses": "ಕೋರ್ಸ್‌ಲು", "eligibility": "ಅರ್ಹತೆ", "principal": "ಪ್ರಾಂಶುಪಾಲೆರ್",
           "college_location": "ಕಾಲೇಜು ವಿಳಾಸ", "facilities": "ಸೌಲಭ್ಯೊಲು", "faculty": "ಅಧ್ಯಾಪಕೆರ್",
           "wifi": "ವೈ-ಫೈ", "medical": "ವೈದ್ಯಕೀಯ ಸಹಾಯ", "atm": "ಎಟಿಎಂ", "stationery": "ಸ್ಟೇಷನರಿ",
           "hostel": "ಹಾಸ್ಟೆಲ್", "unknown": "ಮಾಹಿತಿ ಇಜ್ಜಿ"},
}

# Specific details people ask for.  If the passage we are about to show does not
# contain them, Mitra says that first instead of pretending to answer.
DETAILS = {
    r"\b(package|salary|lpa|ctc)\b": ("package or salary figures", r"\b(lpa|package|salary)\b"),
    r"\bcut ?off\b|\brank\b": ("cut-off ranks", r"cut ?off|rank"),
    r"\bwarden\b": ("the warden", r"warden"),
    r"\bcurfew\b|\bin time\b": ("hostel in-time rules", r"curfew|in time"),
    r"\bintake\b|\bhow many seats\b|\bseats are\b": ("the number of seats", r"intake|\d+ seats"),
}
PLACEHOLDER_RE = re.compile(r"(?<!\d)0 ?(lpa|\+|%)", re.I)


class Answerer:
    def __init__(self, responder, db_path: str):
        self.responder = responder
        self.db_path = db_path

    # ------------------------------------------------------------------ #
    def _verified(self, name: str) -> bool:
        try:
            with open(os.path.join(BACKEND, "verified_data.json"), encoding="utf-8") as f:
                return bool(json.load(f).get(name))
        except (OSError, ValueError):
            return False

    def _rows(self, sql, *args):
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in con.execute(sql, args)]
        except sqlite3.Error as error:
            print("SQLite error:", error)
            return []
        finally:
            con.close()

    def _make(self, intent, entity, lang, title, text, speech=None, blocks=None, map_=None, suggestions=None):
        text = text.strip()
        if speech is None:
            speech = text if len(text) <= 450 else text[:450].rsplit("\n", 1)[0]
        ans = self.responder._mk(intent, entity, lang, title, speech, blocks=blocks, map_=map_,
                                 suggestions=suggestions)
        ans["text"] = text
        return ans

    def unknown(self, lang, intent="fallback"):
        return self._make(intent, None, lang, TITLES[lang]["unknown"],
                          S[lang]["unknown"].format(phone=OFFICE_PHONE))

    def _title(self, key, lang, fallback=""):
        from .responder import T
        return TITLES[lang].get(key) or T[lang]["title"].get(key) or fallback or key.title()

    def from_chunks(self, category, lang, intent=None, entity=None, question="", title_key=None, limit=4):
        """Answer from the knowledge base; None if that topic has no passage."""
        rows = search.by_category(category, self.db_path, limit=limit)
        rows = [r for r in rows if not PLACEHOLDER_RE.search(r["text"] or "")]
        if not rows:
            return None
        if len(rows) > 1 and question:          # most relevant passage first
            wanted = set(search.get_words(question))
            rows.sort(key=lambda r: -len(wanted & set(search.get_words(f"{r.get('section')} {r['text']}"))))
        parts, english = [], False
        for row in rows:
            translated = row.get(f"text_{lang}") if lang != "en" else None
            english = english or (lang != "en" and not translated)
            part = translated or search.clean_answer(row["text"])
            if sum(map(len, parts)) + len(part) > 1400 and parts:
                break
            parts.append(part[:1400])
        text = "\n\n".join(parts)
        speech = None
        if english:
            text = S[lang]["english_only"] + text
            speech = S[lang]["english_only"].strip(" :\n")
        for asked, (what, needed) in DETAILS.items():
            if re.search(asked, question) and not re.search(needed, text, re.I):
                text = S[lang]["missing"].format(what=what) + text
                speech = None
        return self._make(intent or category, entity, lang,
                          self._title(title_key or category, lang, rows[0].get("section") or ""), text, speech)

    def _facility_names(self):
        rows = self._rows("SELECT DISTINCT section FROM college_chunks WHERE origin='crawl' "
                          "AND source_url LIKE '%/facilities/%' ORDER BY id")
        return [r["section"] for r in rows if r["section"] and r["section"].lower() not in ("facilities", "general")]

    # ------------------------------------------------------------------ #
    def faculty_rows(self, code):
        name = DEPARTMENT_NAMES[code]
        rows = self._rows("SELECT name, designation, origin FROM college_faculty WHERE department=? ORDER BY id", name)
        crawled = [r for r in rows if r["origin"] != "seed"]
        return crawled or rows

    def find_person(self, question, lang):
        """'Who is Dr Sadananda?' -> that person's designation."""
        words = set(question.split()) - {"dr", "mr", "ms", "mrs", "prof", "sir", "madam", "bhat", "rao"}
        hits = []
        for r in self._rows("SELECT DISTINCT name, designation, department FROM college_faculty"):
            name_words = {w for w in re.findall(r"[a-z]+", r["name"].lower()) if len(w) >= 4} - {"bhat", "prof"}
            if name_words & words:
                hits.append(r)
        if not hits:
            return None
        text = "\n".join(S[lang]["person"].format(**h) for h in hits[:4])
        return self._make("faculty", None, lang, self._title("faculty", lang), text)

    def _department_chips(self, intent, lang):
        con = self.responder._con()
        try:
            return [{"type": "chips", "items": self.responder._dept_chips(con, lang, intent)}]
        finally:
            con.close()

    def _department(self, code, lang):
        rows = self._rows("SELECT * FROM departments WHERE code=?", code)
        return rows[0] if rows else None

    def faculty(self, code, lang):
        from .responder import T
        if not code:
            ask = {"en": "Which department's faculty would you like to see?",
                   "kn": "ಯಾವ ವಿಭಾಗದ ಅಧ್ಯಾಪಕರ ಬಗ್ಗೆ ತಿಳಿಯಬೇಕು?",
                   "tu": "ಏತ್ ವಿಭಾಗದ ಅಧ್ಯಾಪಕೆರೆ ಬಗ್ಗೆ ತೆರಿಯೊಡು?"}[lang]
            return self._make("faculty", None, lang, T[lang]["title"]["which_dept"], ask,
                              blocks=self._department_chips("faculty", lang))
        dep = self._department(code, lang)
        name = (dep or {}).get(f"name_{lang}") or DEPARTMENT_NAMES[code]
        rows = self.faculty_rows(code)
        if not rows:
            return self._make("faculty", code, lang, self._title("faculty", lang),
                              S[lang]["none_listed"].format(name=name, phone=OFFICE_PHONE))
        items = [f"{r['name']} – {r['designation'] or 'Faculty'}" for r in rows]
        summary = S[lang]["faculty"].format(name=name, n=len(rows))
        return self._make("faculty", code, lang, self._title("faculty", lang), summary,
                          speech=summary, blocks=[{"type": "list", "items": items}])

    def hod(self, code, lang):
        if not code:
            return self.responder.respond("hod", None, lang)
        dep = self._department(code, lang)
        if not dep:
            return self.unknown(lang, "hod")
        name = dep[f"name_{lang}"]
        # A crawled faculty page is newer than the hand-typed departments table.
        crawled = [r for r in self.faculty_rows(code) if r["origin"] != "seed"
                   and re.search(r"\b(head|hod)\b", r["designation"] or "", re.I)]
        hod = crawled[0]["name"] if crawled else dep["hod_name"]
        con = self.responder._con()
        try:
            loc = self.responder._loc(con, dep["location_id"])
            route = self.responder._route(con, dep["location_id"], lang)
        finally:
            con.close()
        where = loc[f"name_{lang}"] if loc else ""
        from .responder import DEPARTMENT_FLOORS, T
        if code in DEPARTMENT_FLOORS:
            where += f", {DEPARTMENT_FLOORS[code]}"
        first = S[lang]["hod"].format(name=name, hod=hod) if hod else S[lang]["no_hod"].format(name=name)
        text = f"{first} {S[lang]['cabin'].format(where=where)}" if where else first
        kv = [{"k": T[lang]["k_hod"], "v": hod or "—"}, {"k": T[lang]["k_location"], "v": where}]
        return self._make("hod", code, lang, self._title("hod", lang), text,
                          blocks=[{"type": "kv", "rows": kv}], map_=route)

    def fees(self, entity, lang):
        if self._verified("fees") and entity != "bus":
            return self.responder.respond("fees", entity, lang)
        return self._make("fees", entity, lang, self._title("fees", lang),
                          S[lang]["no_fees"].format(phone=ADMISSION_PHONE))

    # ------------------------------------------------------------------ #
    def answer(self, intent, entity, lang, question=""):
        r = self.responder
        if intent == "department_labs":
            dep = self._department(entity, lang)
            name = dep[f"name_{lang}"] if dep else DEPARTMENT_NAMES[entity]
            found = search.search_college_info(f"{DEPARTMENT_NAMES[entity]} laboratory", self.db_path)
            if found and found["category"] in ("department", "labs") and "lab" in found["text"].lower() \
                    and DEPARTMENT_NAMES[entity].split()[0].lower() in (found["topic"] + found["text"]).lower():
                text = found["text"] if lang == "en" else S[lang]["english_only"] + found["text"]
            else:
                text = S[lang]["none_listed"].format(name=name, phone=OFFICE_PHONE)
            return self._make("entity_info", entity, lang, name, text)
        if intent == "hod":
            return self.hod(entity, lang)
        if intent == "faculty":
            return (not entity and question and self.find_person(question, lang)) or self.faculty(entity, lang)
        if intent == "fees":
            return self.fees(entity, lang)
        if intent == "timings":
            if self._verified("timings") and not entity:
                return r.respond("timings", None, lang)
            return self._make("timings", entity, lang, self._title("timings", lang),
                              S[lang]["no_timings"].format(phone=OFFICE_PHONE))
        if intent in ("greeting", "thanks", "bye", "help", "about_mitra"):
            return r.respond(intent, None, lang)
        if intent == "courses" or (intent == "departments" and question):
            if intent == "courses":
                if re.search(r"\bcivil\b|ಸಿವಿಲ್", question):
                    return self._make("courses", "civil", lang, self._title("courses", lang),
                                      S[lang]["civil"].format(phone=ADMISSION_PHONE))
                ans = self.from_chunks("courses", lang)
                if ans:
                    return ans
            return r.respond("departments", None, lang)
        if intent == "admissions":
            if re.search(r"document|certificate|ದಾಖಲೆ|marks card", question):
                return r.respond("admissions", None, lang)
            category = "eligibility" if re.search(r"eligib", question) else "admissions"
            return self.from_chunks(category, lang, "admissions", entity, question) \
                or r.respond("admissions", None, lang)
        if intent == "eligibility":
            return self.from_chunks("eligibility", lang, "admissions", entity, question) or self.unknown(lang, "admissions")
        if intent == "principal":
            return self.from_chunks("principal", lang, question=question, limit=1) or self.unknown(lang, "principal")
        if intent == "college_location":
            return self.from_chunks("address", lang, "college_location") \
                or self.from_chunks("about", lang, "college_location") or self.unknown(lang)
        if intent == "location":
            return r.respond("location", entity, lang)
        if intent == "entity_info":
            if entity in DEPARTMENT_IDS:
                if entity == "civil" and question:
                    return self._make("courses", "civil", lang, self._title("courses", lang),
                                      S[lang]["civil"].format(phone=ADMISSION_PHONE))
                return r.respond("entity_info", entity, lang)
            ans = self.from_chunks(entity, lang, "entity_info", entity, question,
                                   title_key="hostel" if entity == "hostel" else None)
            if ans:
                con = r._con()
                try:
                    loc = r._loc(con, entity)
                    if loc:                      # keep the map and route for real places
                        ans["map"] = r._route(con, entity, lang)
                        ans["title"] = loc[f"name_{lang}"]
                finally:
                    con.close()
                return ans
            return r.respond("entity_info", entity, lang)
        if intent == "facilities":
            names = self._facility_names()
            if len(names) >= 5 and lang == "en":       # list built from the crawled page
                return self._make(intent, None, lang, self._title(intent, lang), "Campus facilities:",
                                  speech="Campus facilities include " + ", ".join(names[:8]) + ".",
                                  blocks=[{"type": "list", "items": names}])
        if intent in ("about_college", "scholarship", "placements", "transport", "contact", "facilities",
                      "wifi", "medical", "atm", "stationery"):
            category = "about" if intent == "about_college" else intent
            return self.from_chunks(category, lang, intent, None, question) or (
                r.respond(intent, None, lang) if intent in ("about_college", "scholarship", "placements",
                                                            "transport", "contact") else self.unknown(lang, intent))
        if intent in ("departments", "location"):
            return r.respond(intent, entity, lang)
        return r.respond(intent, entity, lang)

    def free_search(self, question, lang):
        person = self.find_person(question, lang) if question else None
        if person:
            return person
        found = search.search_college_info(question, self.db_path)
        if not found:
            return self.unknown(lang)
        text = found["text"] if lang == "en" else S[lang]["english_only"] + found["text"]
        title = found["section"] or found["topic"]
        return self._make("college_info", None, lang, title, text)

    def handle(self, q, lang):
        """q is an understanding.Question."""
        if q.intent in ("search", "fallback"):
            return self.free_search(q.text, lang)
        # Mostly unfamiliar words: the topic word may be incidental
        # ("who won the cricket match").  Do not answer confidently.
        weak = q.intent not in ("hod", "faculty", "location", "principal", "fees", "greeting", "thanks",
                                "bye", "help", "about_mitra")
        if weak and len(q.unknown) >= 2 and len(q.concepts - {"who", "where", "about"}) <= 1:
            found = search.search_college_info(q.text, self.db_path)
            return self.free_search(q.text, lang) if found else self.unknown(lang)
        return self.answer(q.intent, q.entity, lang, q.text)

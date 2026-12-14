"""Builds spoken + visual answers from the SQLite knowledge base.

Every answer is a plain dict, rendered by static/js/app.js:

    {intent, entity, lang, title, speech, text, blocks[], map{}, suggestions[], mood}
"""
from __future__ import annotations

import heapq
import math
import sqlite3

from .entities import DEPARTMENT_IDS, FACILITY_IDS

LANGS = ("en", "kn", "tu")
METERS_PER_UNIT = 0.35       # map units -> metres (campus ~350 m wide)
WALK_SPEED = 1.2             # m/s

# Department locations inside the Admin Block.
DEPARTMENT_FLOORS = {
    "cse": "2nd Floor",
    "aiml": "3rd Floor",
    "ai_ml": "3rd Floor",
    "aids": "Basement",
    "ai_ds": "Basement",
}


def _l(row, field: str, lang: str) -> str:
    try:
        v = row[f"{field}_{lang}"]
    except (KeyError, IndexError):
        v = None
    return v or row[f"{field}_en"]


# --------------------------------------------------------------------------- #
#  UI-less sentence templates (per language)                                  #
# --------------------------------------------------------------------------- #
T = {
    "en": {
        "title": {"admissions": "Admissions", "fees": "Fee Structure", "departments": "Departments",
                  "hod": "Head of Department", "location": "Find the Way", "timings": "Timings",
                  "placements": "Training & Placement", "scholarship": "Scholarships", "contact": "Contact",
                  "transport": "Transport", "about_college": "About SMVITM", "about_mitra": "About Mitra",
                  "greeting": "Namaste!", "thanks": "You're welcome", "bye": "Goodbye", "help": "How can I help?",
                  "fallback": "Let's try again", "which_dept": "Which department?", "where_to": "Where to?"},
        "dept_info": "{name} is one of our {prog} programmes. It is located in the {loc}.",
        "hod_named": "The Head of the {name} department is {hod}. The HOD cabin is in the {loc}.",
        "hod_unnamed": "The HOD cabin of the {name} department is in the {loc}. Follow the path on the map.",
        "hod_which": "Which department's HOD would you like to meet?",
        "where_which": "Where would you like to go? Tap a place below or say its name.",
        "dept_list": "We have {n} departments: {names}. Tap one to know more.",
        "loc_intro": "{name} is {where}. It is about {m} metres from the entrance, roughly {min} minute walk. Follow the glowing path on the map.",
        "loc_here": "You are at the main entrance right now.",
        "fees_intro": "Here are the approximate annual fees.",
        "fee_line": "{label}: {amount} rupees per year",
        "fee_note": "Indicative fees. Please confirm at the Accounts Section.",
        "fees_one": "The fee for {label} is about {amount} rupees per year. Please confirm at the Accounts Section.",
        "rupees": "₹",
        "steps_go": "Walk straight for {d} m", "steps_left": "Turn left, walk {d} m",
        "steps_right": "Turn right, walk {d} m", "steps_end": "You have arrived at {name}",
        "block": "block", "dept_prog": {"B.E.": "B.E.", "MBA": "MBA"},
        "k_programme": "Programme", "k_location": "Location", "k_hod": "HOD", "k_hod_pending": "Cabin: see map",
        "docs_title": "Documents to carry",
    },
    "kn": {
        "title": {"admissions": "ಪ್ರವೇಶ", "fees": "ಶುಲ್ಕ ವಿವರ", "departments": "ವಿಭಾಗಗಳು",
                  "hod": "ವಿಭಾಗ ಮುಖ್ಯಸ್ಥರು", "location": "ದಾರಿ ತೋರಿಸಿ", "timings": "ಸಮಯ",
                  "placements": "ತರಬೇತಿ ಮತ್ತು ಉದ್ಯೋಗ", "scholarship": "ವಿದ್ಯಾರ್ಥಿವೇತನ", "contact": "ಸಂಪರ್ಕ",
                  "transport": "ಸಾರಿಗೆ", "about_college": "ಎಸ್‌ಎಂವಿಐಟಿಎಂ ಬಗ್ಗೆ", "about_mitra": "ಮಿತ್ರನ ಬಗ್ಗೆ",
                  "greeting": "ನಮಸ್ಕಾರ!", "thanks": "ಸ್ವಾಗತ", "bye": "ಹೋಗಿ ಬನ್ನಿ", "help": "ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?",
                  "fallback": "ಮತ್ತೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ", "which_dept": "ಯಾವ ವಿಭಾಗ?", "where_to": "ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು?"},
        "dept_info": "{name} ನಮ್ಮ {prog} ಕೋರ್ಸ್‌ಗಳಲ್ಲಿ ಒಂದು. ಇದು {loc}ದಲ್ಲಿದೆ.",
        "hod_named": "{name} ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು {hod}. ಎಚ್ಒಡಿ ಕೊಠಡಿ {loc}ದಲ್ಲಿದೆ.",
        "hod_unnamed": "{name} ವಿಭಾಗದ ಎಚ್ಒಡಿ ಕೊಠಡಿ {loc}ದಲ್ಲಿದೆ. ನಕ್ಷೆಯಲ್ಲಿರುವ ಮಾರ್ಗವನ್ನು ಅನುಸರಿಸಿ.",
        "hod_which": "ಯಾವ ವಿಭಾಗದ ಎಚ್ಒಡಿಯನ್ನು ಭೇಟಿ ಮಾಡಬೇಕು?",
        "where_which": "ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು? ಕೆಳಗಿನ ಸ್ಥಳವನ್ನು ಒತ್ತಿ ಅಥವಾ ಹೆಸರು ಹೇಳಿ.",
        "dept_list": "ನಮ್ಮಲ್ಲಿ {n} ವಿಭಾಗಗಳಿವೆ: {names}. ಹೆಚ್ಚು ತಿಳಿಯಲು ಒಂದನ್ನು ಒತ್ತಿ.",
        "loc_intro": "{name} {where}. ಇದು ದ್ವಾರದಿಂದ ಸುಮಾರು {m} ಮೀಟರ್, ಸುಮಾರು {min} ನಿಮಿಷದ ನಡಿಗೆ. ನಕ್ಷೆಯಲ್ಲಿ ಹೊಳೆಯುವ ಮಾರ್ಗವನ್ನು ಅನುಸರಿಸಿ.",
        "loc_here": "ನೀವು ಈಗ ಮುಖ್ಯ ದ್ವಾರದಲ್ಲಿಯೇ ಇದ್ದೀರಿ.",
        "fees_intro": "ಅಂದಾಜು ವಾರ್ಷಿಕ ಶುಲ್ಕ ಇಲ್ಲಿದೆ.",
        "fee_line": "{label}: ವರ್ಷಕ್ಕೆ {amount} ರೂಪಾಯಿ",
        "fee_note": "ಇದು ಅಂದಾಜು ಶುಲ್ಕ. ದಯವಿಟ್ಟು ಲೆಕ್ಕ ವಿಭಾಗದಲ್ಲಿ ದೃಢಪಡಿಸಿಕೊಳ್ಳಿ.",
        "fees_one": "{label} ಶುಲ್ಕ ವರ್ಷಕ್ಕೆ ಸುಮಾರು {amount} ರೂಪಾಯಿ. ದಯವಿಟ್ಟು ಲೆಕ್ಕ ವಿಭಾಗದಲ್ಲಿ ದೃಢಪಡಿಸಿಕೊಳ್ಳಿ.",
        "rupees": "₹",
        "steps_go": "ನೇರವಾಗಿ {d} ಮೀ ನಡೆಯಿರಿ", "steps_left": "ಎಡಕ್ಕೆ ತಿರುಗಿ, {d} ಮೀ ನಡೆಯಿರಿ",
        "steps_right": "ಬಲಕ್ಕೆ ತಿರುಗಿ, {d} ಮೀ ನಡೆಯಿರಿ", "steps_end": "ನೀವು {name} ತಲುಪಿದ್ದೀರಿ",
        "block": "ಕಟ್ಟಡ", "dept_prog": {"B.E.": "ಬಿ.ಇ.", "MBA": "ಎಂಬಿಎ"},
        "k_programme": "ಕೋರ್ಸ್", "k_location": "ಸ್ಥಳ", "k_hod": "ಎಚ್ಒಡಿ", "k_hod_pending": "ಕೊಠಡಿ: ನಕ್ಷೆ ನೋಡಿ",
        "docs_title": "ತರಬೇಕಾದ ದಾಖಲೆಗಳು",
    },
    "tu": {
        "title": {"admissions": "ಪ್ರವೇಶ", "fees": "ಫೀಸ್ ವಿವರ", "departments": "ವಿಭಾಗೊಲು",
                  "hod": "ವಿಭಾಗ ಮುಖ್ಯಸ್ಥೆರ್", "location": "ದಾರಿ ತೋಜಾವುನು", "timings": "ಸಮಯ",
                  "placements": "ತರಬೇತಿ, ಉದ್ಯೋಗ", "scholarship": "ವಿದ್ಯಾರ್ಥಿವೇತನ", "contact": "ಸಂಪರ್ಕ",
                  "transport": "ಸಾರಿಗೆ", "about_college": "ಎಸ್‌ಎಂವಿಐಟಿಎಂ ಬಗ್ಗೆ", "about_mitra": "ಮಿತ್ರೆನ ಬಗ್ಗೆ",
                  "greeting": "ನಮಸ್ಕಾರ!", "thanks": "ಸ್ವಾಗತ", "bye": "ಬರ್ಪೆ", "help": "ಎಂಚ ಸಹಾಯ ಮಲ್ಪುಗ?",
                  "fallback": "ಇನ್ನೊಂಜಿ ಸರೆ ಪ್ರಯತ್ನ ಮಲ್ಪುಲೆ", "which_dept": "ಏತ್ ವಿಭಾಗ?", "where_to": "ಓಲು ಪೋಯೊಡು?"},
        "dept_info": "{name} ನಮ್ಮ {prog} ಕೋರ್ಸ್‌ಲೆಡ್ ಒಂಜಿ. ಇಂದ್ {loc}ಡ್ ಉಂಡು.",
        "hod_named": "{name} ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥೆರ್ {hod}. ಎಚ್ಒಡಿ ಕೊಠಡಿ {loc}ಡ್ ಉಂಡು.",
        "hod_unnamed": "{name} ವಿಭಾಗದ ಎಚ್ಒಡಿ ಕೊಠಡಿ {loc}ಡ್ ಉಂಡು. ನಕ್ಷೆಟ್ ಉಪ್ಪುನ ದಾರಿ ತೂಲೆ.",
        "hod_which": "ಏತ್ ವಿಭಾಗದ ಎಚ್ಒಡಿನ್ ಭೇಟಿ ಆವೊಡು?",
        "where_which": "ಓಲು ಪೋಯೊಡು? ತಿರ್ತ್‌ದ ಜಾಗೆನ್ ಒತ್ತ್ಲೆ, ಅತ್ತಂಡ ಪುದರ್ ಪನ್ಲೆ.",
        "dept_list": "ನಮ್ಮಲ್ಲ್ {n} ವಿಭಾಗೊಲು ಉಂಡು: {names}. ಜಾಸ್ತಿ ತೆರಿಯೊಡಾಂಡ ಒಂಜಿನ್ ಒತ್ತ್ಲೆ.",
        "loc_intro": "{name} {where}. ಬಾಗಿಲ್‌ಡ್ದ್ ಸುಮಾರು {m} ಮೀಟರ್, ಸುಮಾರು {min} ನಿಮಿಷ ನಡಿಗೆ. ನಕ್ಷೆಟ್ ಪ್ರಕಾಶಿಸುನ ದಾರಿ ತೂಲೆ.",
        "loc_here": "ಈರ್ ಇತ್ತೆ ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡೇ ಉಲ್ಲರ್.",
        "fees_intro": "ಅಂದಾಜು ವಾರ್ಷಿಕ ಫೀಸ್ ಇಂದ್.",
        "fee_line": "{label}: ವರ್ಷೊಗು {amount} ರೂಪಾಯಿ",
        "fee_note": "ಇಂದ್ ಅಂದಾಜು ಫೀಸ್. ಲೆಕ್ಕ ವಿಭಾಗೊಡು ದೃಢಪಡಿಸ್‌ಲೆ.",
        "fees_one": "{label} ಫೀಸ್ ವರ್ಷೊಗು ಸುಮಾರು {amount} ರೂಪಾಯಿ. ಲೆಕ್ಕ ವಿಭಾಗೊಡು ದೃಢಪಡಿಸ್‌ಲೆ.",
        "rupees": "₹",
        "steps_go": "ನೇರೊ {d} ಮೀ ನಡಪುಲೆ", "steps_left": "ಎಡತ್ತ್ ತಿರುಗ್, {d} ಮೀ ನಡಪುಲೆ",
        "steps_right": "ಬಲತ್ತ್ ತಿರುಗ್, {d} ಮೀ ನಡಪುಲೆ", "steps_end": "ಈರ್ {name}ಗ್ ತಿಕ್ಕ್ದೆರ್",
        "block": "ಕಟ್ಟಡ", "dept_prog": {"B.E.": "ಬಿ.ಇ.", "MBA": "ಎಂಬಿಎ"},
        "k_programme": "ಕೋರ್ಸ್", "k_location": "ಜಾಗೆ", "k_hod": "ಎಚ್ಒಡಿ", "k_hod_pending": "ಕೊಠಡಿ: ನಕ್ಷೆ ತೂಲೆ",
        "docs_title": "ಒಯ್ಯೊಡಾದ ದಾಖಲೆಲು",
    },
}

# Chip labels used for suggestions and place pickers
CHIP = {
    "en": {"fees": "Fees", "admissions": "Admissions", "departments": "Departments", "hod": "Find HOD",
           "timings": "Timings", "placements": "Placements", "show_map": "Show on map",
           "where_admin": "Admission Office", "where_library": "Library", "where_canteen": "Canteen",
           "where_hostel": "Hostel"},
    "kn": {"fees": "ಶುಲ್ಕ", "admissions": "ಪ್ರವೇಶ", "departments": "ವಿಭಾಗಗಳು", "hod": "ಎಚ್ಒಡಿ ಹುಡುಕಿ",
           "timings": "ಸಮಯ", "placements": "ಉದ್ಯೋಗ", "show_map": "ನಕ್ಷೆಯಲ್ಲಿ ತೋರಿಸಿ",
           "where_admin": "ಪ್ರವೇಶ ಕಚೇರಿ", "where_library": "ಗ್ರಂಥಾಲಯ", "where_canteen": "ಕ್ಯಾಂಟೀನ್",
           "where_hostel": "ಹಾಸ್ಟೆಲ್"},
    "tu": {"fees": "ಫೀಸ್", "admissions": "ಪ್ರವೇಶ", "departments": "ವಿಭಾಗೊಲು", "hod": "ಎಚ್ಒಡಿ ನಾಡ್‌ಲೆ",
           "timings": "ಸಮಯ", "placements": "ಉದ್ಯೋಗ", "show_map": "ನಕ್ಷೆಟ್ ತೋಜಾವ್",
           "where_admin": "ಪ್ರವೇಶ ಕಚೇರಿ", "where_library": "ಗ್ರಂಥಾಲಯ", "where_canteen": "ಕ್ಯಾಂಟೀನ್",
           "where_hostel": "ಹಾಸ್ಟೆಲ್"},
}


def fmt_inr(n: int) -> str:
    """Indian digit grouping: 150000 -> 1,50,000"""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


class Responder:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def _con(self):
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    # ------------------------------------------------------------------ #
    #  public API                                                         #
    # ------------------------------------------------------------------ #
    def respond(self, intent: str | None, entity: str | None, lang: str) -> dict:
        lang = lang if lang in LANGS else "en"
        con = self._con()
        try:
            return self._respond(con, intent, entity, lang)
        finally:
            con.close()

    def route(self, target: str, lang: str = "en"):
        con = self._con()
        try:
            return self._route(con, target, lang)
        finally:
            con.close()

    def map_data(self) -> dict:
        con = self._con()
        try:
            return {
                "viewBox": [0, 0, 1000, 620],
                "origin": "entrance",
                "locations": [dict(r) for r in con.execute("SELECT * FROM locations")],
                "nodes": [dict(r) for r in con.execute("SELECT * FROM map_nodes")],
                "edges": [dict(r) for r in con.execute("SELECT * FROM map_edges")],
            }
        finally:
            con.close()

    def departments(self):
        con = self._con()
        try:
            return [dict(r) for r in con.execute("SELECT * FROM departments ORDER BY rowid")]
        finally:
            con.close()

    def all_speeches(self):
        """Yield (lang, text) for every canned answer - used to pre-generate audio."""
        con = self._con()
        try:
            for lang in LANGS:
                seen = set()
                combos = [(k, None) for k in ("greeting", "welcome", "admissions", "fees", "departments", "hod", "location",
                                              "timings", "placements", "scholarship", "contact", "transport",
                                              "about_college", "about_mitra", "thanks", "bye", "help", "fallback")]
                combos += [("entity_info", e) for e in DEPARTMENT_IDS + FACILITY_IDS + ["cse"]]
                combos += [("hod", e) for e in DEPARTMENT_IDS]
                combos += [("location", e) for e in DEPARTMENT_IDS + FACILITY_IDS]
                combos += [("fees", e) for e in ("mba", "hostel")]
                for intent, ent in combos:
                    if intent == "welcome":
                        txt = self._info(con, "welcome", lang)
                    else:
                        txt = self._respond(con, intent, ent, lang)["speech"]
                    if txt and txt not in seen:
                        seen.add(txt)
                        yield lang, txt
        finally:
            con.close()

    # ------------------------------------------------------------------ #
    #  internals                                                          #
    # ------------------------------------------------------------------ #
    def _info(self, con, key: str, lang: str) -> str:
        row = con.execute("SELECT text FROM info WHERE key=? AND lang=?", (key, lang)).fetchone()
        if not row:
            row = con.execute("SELECT text FROM info WHERE key=? AND lang='en'", (key,)).fetchone()
        return row["text"] if row else ""

    def _loc(self, con, loc_id: str):
        return con.execute("SELECT * FROM locations WHERE id=?", (loc_id,)).fetchone()

    def _mk(self, intent, entity, lang, title, speech, blocks=None, map_=None, suggestions=None, mood=None):
        return {"intent": intent, "entity": entity, "lang": lang, "title": title,
                "speech": speech, "text": speech, "blocks": blocks or [],
                "map": map_, "suggestions": suggestions or [], "mood": mood}

    def _chips(self, lang, *intents):
        return [{"label": CHIP[lang][i], "intent": i} for i in intents]

    def _place_chips(self, lang):
        return [{"label": CHIP[lang][k], "intent": "location", "entity": k.split("_")[1]}
                for k in ("where_admin", "where_library", "where_canteen", "where_hostel")]

    def _dept_chips(self, con, lang, intent="entity_info"):
        return [{"label": _l(r, "name", lang), "intent": intent, "entity": r["code"], "short": r["code"].upper()}
                for r in con.execute("SELECT * FROM departments ORDER BY rowid")]

    def _respond(self, con, intent, entity, lang):
        t = T[lang]
        titles = t["title"]

        # ---- static info intents ------------------------------------------------
        if intent in ("greeting", "thanks", "bye", "help", "about_college", "about_mitra",
                      "timings", "scholarship", "contact", "transport", "placements", "fallback"):
            speech = self._info(con, intent, lang)
            map_ = None
            if intent in ("placements", "scholarship", "contact"):
                map_ = self._route(con, "admin", lang)
            elif intent == "transport":
                map_ = self._route(con, "entrance", lang)
            sugg = self._chips(lang, "admissions", "fees", "departments") if intent in ("greeting", "help", "fallback", "thanks") \
                else self._chips(lang, "admissions", "fees")
            if intent == "fallback":
                sugg = self._chips(lang, "admissions", "fees", "departments", "hod")
            mood = "happy" if intent in ("greeting", "thanks", "bye") else None
            return self._mk(intent, None, lang, titles[intent], speech, map_=map_, suggestions=sugg, mood=mood)

        # ---- admissions ----------------------------------------------------------
        if intent == "admissions":
            speech = self._info(con, "admissions", lang)
            docs = self._info(con, "admissions_docs", lang).split("|")
            return self._mk("admissions", None, lang, titles["admissions"], speech,
                            blocks=[{"type": "checklist", "title": t["docs_title"], "items": docs}],
                            map_=self._route(con, "admin", lang),
                            suggestions=self._chips(lang, "fees", "departments", "timings"))

        # ---- fees ---------------------------------------------------------------
        if intent == "fees":
            ent_key = None
            if entity in ("hostel", "mba"):
                ent_key = entity
            elif entity in DEPARTMENT_IDS:
                ent_key = "be"
            rows = con.execute("SELECT * FROM fees WHERE ? IS NULL OR entity=? ORDER BY rowid",
                               (ent_key, ent_key)).fetchall()
            table = [{"label": _l(r, "label", lang), "value": f"{t['rupees']} {fmt_inr(r['amount'])}"} for r in rows]
            if ent_key and len(rows) == 1:
                r = rows[0]
                speech = t["fees_one"].format(label=_l(r, "label", lang), amount=fmt_inr(r["amount"]))
            else:
                lines = [t["fee_line"].format(label=_l(r, "label", lang), amount=fmt_inr(r["amount"])) for r in rows]
                speech = t["fees_intro"] + " " + ". ".join(lines) + ". " + t["fee_note"]
            ans = self._mk("fees", entity, lang, titles["fees"], speech,
                           blocks=[{"type": "table", "rows": table, "note": t["fee_note"]}],
                           map_=self._route(con, "admin", lang),
                           suggestions=self._chips(lang, "admissions", "departments"))
            if len(rows) > 1:       # the table already shows every figure - keep the on-screen text short
                ans["text"] = t["fees_intro"]
            return ans

        # ---- departments list ------------------------------------------------------
        if intent == "departments":
            deps = con.execute("SELECT * FROM departments ORDER BY rowid").fetchall()
            names = ", ".join(_l(d, "name", lang) for d in deps)
            speech = t["dept_list"].format(n=len(deps), names=names)
            return self._mk("departments", None, lang, titles["departments"], speech,
                            blocks=[{"type": "chips", "items": self._dept_chips(con, lang)}],
                            suggestions=self._chips(lang, "admissions", "hod"))

        # ---- HOD ------------------------------------------------------------------
        if intent == "hod":
            dep = con.execute("SELECT * FROM departments WHERE code=?", (entity,)).fetchone() if entity else None
            if not dep:
                return self._mk("hod", None, lang, titles["which_dept"], t["hod_which"],
                                blocks=[{"type": "chips", "items": self._dept_chips(con, lang, "hod")}])
            loc = self._loc(con, dep["location_id"])
            loc_name = _l(loc, "name", lang)
            floor = DEPARTMENT_FLOORS.get(dep["code"].lower())
            if floor:
                loc_name = f"{loc_name}, {floor}"
            if dep["hod_name"]:
                speech = t["hod_named"].format(name=_l(dep, "name", lang), hod=dep["hod_name"], loc=loc_name)
            else:
                speech = t["hod_unnamed"].format(name=_l(dep, "name", lang), loc=loc_name)
            kv = [{"k": t["k_programme"], "v": _l(dep, "name", lang)},
                  {"k": t["k_hod"], "v": dep["hod_name"] or t["k_hod_pending"]},
                  {"k": t["k_location"], "v": loc_name}]
            return self._mk("hod", entity, lang, titles["hod"], speech, blocks=[{"type": "kv", "rows": kv}],
                            map_=self._route(con, dep["location_id"], lang),
                            suggestions=self._chips(lang, "departments", "fees"))
                # ---- faculty members --------------------------------------------------------
        if intent == "faculty":

            faculty_departments = {
                "cse": "Computer Science and Engineering",
                "ece": "Electronics and Communication Engineering",
                "aiml": "Artificial Intelligence and Machine Learning",
                "aids": "Artificial Intelligence and Data Science",
                "mba": "Master of Business Administration (MBA)"
            }

            # Ask the user to select a department if none was identified.
            if not entity:
                faculty_chips = [
                    {"label": "CSE", "intent": "faculty", "entity": "cse"},
                    {"label": "ECE", "intent": "faculty", "entity": "ece"},
                    {"label": "AI & ML", "intent": "faculty", "entity": "aiml"},
                    {"label": "AI & DS", "intent": "faculty", "entity": "aids"},
                    {"label": "MBA", "intent": "faculty", "entity": "mba"}
                ]

                return self._mk(
                    "faculty", None, lang,
                    "Faculty Members",
                    "Which department's faculty members would you like to know about?",
                    blocks=[{"type": "chips", "items": faculty_chips}]
                )

            dept_name = faculty_departments.get(entity)

            if not dept_name:
                return self._respond(con, "fallback", None, lang)

            rows = con.execute(
                """
                SELECT name, designation
                FROM college_faculty
                WHERE department = ?
                ORDER BY name COLLATE NOCASE
                """,
                (dept_name,)
            ).fetchall()

            if not rows:
                speech = f"No faculty records are currently available for {dept_name}."
                return self._mk(
                    "faculty", entity, lang,
                    "Faculty Members", speech
                )

            # Complete faculty list displayed on the kiosk.
            faculty_lines = [
                f"{index}. {row['name']} - {row['designation'] or 'Faculty'}"
                for index, row in enumerate(rows, start=1)
            ]

            # Spoken answer.
            names = ", ".join(row["name"] for row in rows)
            speech = (
                f"There are {len(rows)} faculty members in {dept_name}. "
                f"The faculty members are: {names}."
            )

            return self._mk(
                "faculty", entity, lang,
                "Faculty Members",
                speech,
                blocks=[
                    {
                        "type": "text",
                        "text": "\n".join(faculty_lines)
                    }
                ]
            )
        

        # ---- location ---------------------------------------------------------------
        if intent == "location":
            if not entity:
                return self._mk("location", None, lang, titles["where_to"], t["where_which"],
                                blocks=[{"type": "chips", "items": self._place_chips(lang) +
                                         self._dept_chips(con, lang, "location")[:4]}])
            return self._location_answer(con, entity, lang)

        # ---- entity only ("library", "CSE department") -------------------------------
        
        # ---- entity only ("library", "CSE department") -------------------------------
        if intent == "entity_info":
            if entity in DEPARTMENT_IDS:
                dep = con.execute(
                    "SELECT * FROM departments WHERE code=?", (entity,)
                ).fetchone()

                if not dep:
                    return self._respond(con, "fallback", None, lang)

                loc = self._loc(con, dep["location_id"])
                loc_name = _l(loc, "name", lang) if loc else "Admin Block"

                floor = DEPARTMENT_FLOORS.get(dep["code"].lower())
                if floor:
                    loc_name = f"{loc_name}, {floor}"

                speech = t["dept_info"].format(
                    name=_l(dep, "name", lang),
                    prog=t["dept_prog"][dep["programme"]],
                    loc=loc_name
                )

                kv = [
                    {"k": t["k_programme"], "v": t["dept_prog"][dep["programme"]]},
                    {"k": t["k_hod"], "v": dep["hod_name"] or t["k_hod_pending"]},
                    {"k": t["k_location"], "v": loc_name}
                ]

                return self._mk(
                    "entity_info", entity, lang,
                    _l(dep, "name", lang), speech,
                    blocks=[{"type": "kv", "rows": kv}],
                    map_=self._route(con, dep["location_id"], lang),
                    suggestions=[
                        {"label": CHIP[lang]["hod"], "intent": "hod", "entity": entity}
                    ] + self._chips(lang, "fees", "admissions")
                )

            if entity in FACILITY_IDS:
                loc = self._loc(con, entity)
                speech = self._info(con, entity, lang)

                # Hostel has information but no map location.
                if not loc:
                    hostel_titles = {
                        "en": "Hostel",
                        "kn": "ಹಾಸ್ಟೆಲ್",
                        "tu": "ಹಾಸ್ಟೆಲ್"
                    }

                    return self._mk(
                        "entity_info", entity, lang,
                        hostel_titles.get(lang, "Hostel"),
                        speech,
                        blocks=[{"type": "text", "text": speech}]
                    )

                ans = self._location_answer(con, entity, lang)
                ans["speech"] = speech + " " + ans["speech"]
                ans["text"] = ans["speech"]
                ans["intent"] = "entity_info"
                ans["blocks"] = [
                    {"type": "text", "text": speech}
                ] + ans["blocks"]
                ans["title"] = _l(loc, "name", lang)
                return ans


        # ---- nothing understood ------------------------------------------------------
        return self._respond(con, "fallback", None, lang)

    # ------------------------------------------------------------------ #
    def _location_answer(self, con, loc_id, lang):
        t = T[lang]
        loc = self._loc(con, loc_id)
        if not loc:
            return self._respond(con, "fallback", None, lang)
        name = _l(loc, "name", lang)
        if loc_id == "entrance":
            return self._mk("location", loc_id, lang, name, t["loc_here"],
                            map_=self._route(con, "entrance", lang),
                            suggestions=self._place_chips(lang)[:3])
        route = self._route(con, loc_id, lang)
        where = _l(loc, "where", lang)
        speech = t["loc_intro"].format(name=name, where=where, m=route["distance_m"], min=max(1, route["minutes"]))
        steps_block = {"type": "steps", "items": route["steps"]}
        return self._mk("location", loc_id, lang, name, speech, blocks=[steps_block], map_=route,
                        suggestions=self._chips(lang, "fees", "admissions"), mood="happy")

    # ------------------------------------------------------------------ #
    #  Route finding on the walkway graph                                 #
    # ------------------------------------------------------------------ #
    def _route(self, con, target: str, lang: str):
        t = T[lang]
        loc = self._loc(con, target)
        if not loc:
            return None
        nodes = {r["id"]: (r["x"], r["y"]) for r in con.execute("SELECT * FROM map_nodes")}
        adj: dict[str, list] = {n: [] for n in nodes}
        for r in con.execute("SELECT * FROM map_edges"):
            d = math.dist(nodes[r["a"]], nodes[r["b"]])
            adj[r["a"]].append((r["b"], d))
            adj[r["b"]].append((r["a"], d))
        src, dst = "E", loc["door_node"]
        dist = {src: 0.0}
        prev: dict[str, str] = {}
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == dst:
                break
            if d > dist.get(u, 1e18):
                continue
            for v, w in adj[u]:
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        path = [dst]
        while path[-1] != src and path[-1] in prev:
            path.append(prev[path[-1]])
        path.reverse()
        pts = [list(nodes[n]) for n in path]
        pts = self._simplify(pts)

        # turn-by-turn steps -----------------------------------------------------
        steps = []
        heading = (0.0, -1.0)   # visitors enter facing north (up the map)
        for a, b in zip(pts, pts[1:]):
            v = (b[0] - a[0], b[1] - a[1])
            length = math.hypot(*v)
            if length < 1:
                continue
            cross = heading[0] * v[1] - heading[1] * v[0]
            dot = heading[0] * v[0] + heading[1] * v[1]
            if abs(cross) < 0.35 * length and dot > 0:
                kind = "steps_go"
            else:
                kind = "steps_right" if cross > 0 else "steps_left"
            heading = (v[0] / length, v[1] / length)
            steps.append((kind, length * METERS_PER_UNIT))
        merged: list[list] = []
        for kind, m in steps:
            if merged and kind == "steps_go" and merged[-1][0] == "steps_go":
                merged[-1][1] += m
            else:
                merged.append([kind, m])
        step_txt = [t[k].format(d=int(round(m, -1)) or int(m) or 10) for k, m in merged]
        step_txt.append(t["steps_end"].format(name=_l(loc, "name", lang)))
        total = sum(m for _, m in steps)
        return {"target": target, "points": pts, "steps": step_txt,
                "distance_m": int(round(total, -1)) if total >= 10 else int(total),
                "minutes": int(round(total / WALK_SPEED / 60))}

    @staticmethod
    def _simplify(pts):
        """Drop collinear middle points."""
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            a, b, c = out[-1], pts[i], pts[i + 1]
            if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) != 0:
                out.append(b)
        out.append(pts[-1])
        return out

"""End-to-end answer test: asks /api/query and checks WHAT Mitra actually says.

    python tests/test_questions.py            # summary + tests/test_report.md
    python tests/test_questions.py -v         # also print every failure

Runs on a temporary COPY of the database, so your data and logs are not touched.
The copy is filled with the starter knowledge only, so the result measures
understanding + retrieval, not the quality of your latest crawl.
"""
import collections
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(os.path.dirname(HERE), "backend")
sys.path.insert(0, BACKEND)

from src.database import db_setup, migrate          # noqa: E402
from src.nlu.answers import Answerer                # noqa: E402
from src.nlu.matcher import Matcher, has_kannada    # noqa: E402
from src.nlu.responder import Responder             # noqa: E402
from src.nlu.understanding import analyse           # noqa: E402

# group: (accepted intents, entity, words the answer MUST contain, words it must NOT contain)
NO_INFO = ["don't have", "ಇಲ್ಲ", "ಇಜ್ಜಿ"]
G = {
    "courses":     ("departments courses", None, ["Computer Science|ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್", "Data Science|ಡೇಟಾ ಸೈನ್ಸ್", "MBA|ಎಂಬಿಎ"], ["rupees"]),
    "admissions":  ("admissions", None, ["CET|ಸಿಇಟಿ"], ["NEFT"]),
    "documents":   ("admissions", None, ["marks cards|ಅಂಕಪಟ್ಟಿ"], []),
    "eligibility": ("admissions", None, ["45%"], []),
    "faculty_cse": ("faculty", "cse", ["24", "Sadananda"], []),
    "faculty_ece": ("faculty", "ece", ["21", "Arun Upadhyaya"], ["Sadananda"]),
    "faculty_mech": ("faculty", "mech", ["11", "Aditya Kudva"], []),
    "faculty_mba": ("faculty", "mba", ["9", "Mahesh Vanjeri"], []),
    "hod_cse":     ("hod", "cse", ["Sadananda"], ["Arun"]),
    "hod_ece":     ("hod", "ece", ["Arun Upadhyaya"], ["Sadananda"]),
    "hod_aiml":    ("hod", "aiml", ["Raghavendra"], ["Sadananda"]),
    "hod_aids":    ("hod", "aids", ["Tejaswini"], []),
    "hod_mech":    ("hod", "mech", ["Aditya Kudva"], []),
    "hod_mba":     ("hod", "mba", ["Mahesh Vanjeri"], []),
    "principal":   ("principal", None, ["Nagaraj Bhat"], ["I am Mitra"]),
    "fees":        ("fees", "*", ["verified|ದೃಢೀಕರಿಸಿದ|ಖಚಿತವಾಯಿನ", "9611615001"], ["65,000", "80,000", "1,50,000"]),
    "scholarship": ("scholarship", None, ["SC|ಎಸ್‌ಸಿ"], []),
    "placements":  ("placements", None, ["Infosys"], ["MBA programme"]),
    "package":     ("placements", None, ["don't have information about package"], ["0LPA"]),
    "hostel":      ("entity_info", "hostel", ["boys|ಹುಡುಗರು|ಗಂಡು", "water|ನೀರು|ನೀರ್"], ["Accenture"]),
    "library":     ("entity_info", "library", ["1,300"], ["hostel"]),
    "labs":        ("entity_info", "labs", ["Language Lab|ಭಾಷಾ"], []),
    "transport":   ("transport", None, ["nine|ಒಂಬತ್ತು|ಒರ್ಂಬ"], []),
    "sports":      ("entity_info", "sports", ["cricket|ಕ್ರಿಕೆಟ್"], []),
    "canteen":     ("entity_info", "canteen", ["Chinese|ಚೈನೀಸ್"], []),
    "wifi":        ("wifi", None, ["1048"], []),
    "medical":     ("medical", None, ["First Aid|ಪ್ರಥಮ"], []),
    "facilities":  ("facilities", None, ["Library|ಗ್ರಂಥಾಲಯ", "hostel|ಹಾಸ್ಟೆಲ್"], []),
    "address":     ("college_location", None, ["Bantakal|ಬಂಟಕಲ್", "574 115"], []),
    "contact":     ("contact", None, ["9611615001", "info@sode-edu.in"], []),
    "about":       ("about_college", None, ["2010"], []),
    "greeting":    ("greeting", None, ["Mitra|ಮಿತ್ರ"], []),
    "go_library":  ("location", "library", ["metres|ಮೀಟರ್"], []),
    "go_canteen":  ("location", "canteen", ["metres|ಮೀಟರ್"], []),
    "go_office":   ("location", "admin", ["Admin|ಆಡಳಿತ"], []),
    "unknown":     ("fallback college_info", None, ["don't have|ಮಾಹಿತಿ ನನ್ನ ಬಳಿ ಇಲ್ಲ|ಮಾಹಿತಿ ಎನ್ನಡ ಇಜ್ಜಿ"], ["Accenture", "574 115", "cricket"]),
}
CATEGORY = {  # which knowledge passage should have been used
    "courses": "B.E. branches offered|ಬಿ.ಇ. ವಿಭಾಗ", "admissions": "E206", "eligibility": "45%",
    "hostel": "hostel|ಹಾಸ್ಟೆಲ್", "library": "1,300", "labs": "Language|ಭಾಷಾ", "transport": "nine|ಒಂಬತ್ತು|ಒರ್ಂಬ",
    "placements": "Recruiters|ಕಂಪನಿ", "scholarship": "scholarship|ವಿದ್ಯಾರ್ಥಿವೇತನ", "contact": "9611615001",
    "address": "574 115", "about": "2010", "principal": "Nagaraj", "sports": "cricket|ಕ್ರಿಕೆಟ್",
    "canteen": "Chinese|ಚೈನೀಸ್", "wifi": "1048", "medical": "First Aid|ಪ್ರಥಮ", "facilities": "ATM|ಎಟಿಎಂ",
    "faculty_cse": "Sadananda", "faculty_ece": "Arun", "faculty_mech": "Kudva", "faculty_mba": "Vanjeri",
}

EN = {
 "courses": ["What courses are available?", "Which branches can I choose?", "What can I study here?",
   "Tell me about the programmes offered.", "What are the academic options available?", "courses??",
   "which streams do you have", "wat corses are there", "list the degrees", "I want to know about engineering branches"],
 "admissions": ["How can I get admission?", "I want to join this college", "admisson process", "how do I apply here",
   "is there management quota", "what is the KCET code", "can diploma students join second year"],
 "documents": ["what documents are required for admission"],
 "eligibility": ["what is the eligibility for B.E.", "what percentage do I need to get in", "am I eligible to join"],
 "faculty_cse": ["List CSE faculty", "who teaches computer science", "show me the teachers in cse"],
 "faculty_ece": ["electronics department professors", "faculty of ECE"],
 "faculty_mech": ["mechanical teaching staff"], "faculty_mba": ["MBA faculty members"],
 "hod_cse": ["Who is the HOD of CSE?", "who heads the computer science department", "cse head name", "hod cse"],
 "hod_ece": ["who is in charge of electronics", "ECE HOD"], "hod_aiml": ["Who is the HOD of AI ML?"],
 "hod_aids": ["head of AI and data science"], "hod_mech": ["mechnical hod"], "hod_mba": ["who is the MBA head"],
 "principal": ["Who is the principal?", "principal name please", "who is the college principle"],
 "fees": ["What is the fee?", "how much does it cost to study here", "hostel fees", "MBA fee structure", "feez for cse"],
 "scholarship": ["Are there any scholarships?", "is financial aid available", "scholership details"],
 "placements": ["Tell me about placements", "which companies come for recruitment", "will I get a job after this", "placment"],
 "package": ["what is the highest package"],
 "hostel": ["Where can I stay?", "Does the college provide accommodation?", "Is there a hostel?",
   "What are the hostel facilities?", "do girls get rooms to live in", "hostle facility", "lodging for outstation students"],
 "library": ["Tell me about the library", "is there a place to borrow books", "libary"],
 "labs": ["what laboratories are there", "do you have labs"],
 "transport": ["Is there a college bus?", "how do students commute daily", "transportation facility"],
 "sports": ["what sports facilities are there", "can I play football here"],
 "canteen": ["is there a canteen", "where do students eat food"],
 "wifi": ["do you have wifi on campus"], "medical": ["what if a student falls sick, is there a doctor"],
 "facilities": ["What facilities does the college have?", "campus amenities"],
 "address": ["Where is the college located?", "college address", "how to reach the college"],
 "contact": ["How can I contact the college?", "give me the phone number", "email id of the college"],
 "about": ["Tell me about the college", "when was smvitm established", "is it affiliated to VTU"],
 "greeting": ["hello mitra"],
 "go_library": ["Where is the library?", "take me to the library"], "go_canteen": ["way to the canteen"],
 "go_office": ["where is the admission office"],
 "unknown": ["Do you have a swimming pool?", "Is there a metro near campus?", "what is the weather today",
   "who won the cricket match", "is there a cinema nearby", "what is the dress code", "asdf qwer"],
}
KN = {
 "courses": ["ಯಾವ ಕೋರ್ಸ್‌ಗಳು ಲಭ್ಯವಿದೆ", "ಇಲ್ಲಿ ಏನು ಓದಬಹುದು", "ಯಾವ ಯಾವ ಬ್ರಾಂಚ್ ಇದೆ"],
 "admissions": ["ಪ್ರವೇಶ ಹೇಗೆ ಪಡೆಯುವುದು", "ನಾನು ಕಾಲೇಜಿಗೆ ಸೇರಬೇಕು"],
 "faculty_cse": ["ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ಅಧ್ಯಾಪಕರು ಯಾರು"], "hod_cse": ["ಸಿಎಸ್ಇ ಎಚ್ಒಡಿ ಯಾರು"],
 "hod_ece": ["ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು ಯಾರು"], "principal": ["ಪ್ರಾಂಶುಪಾಲರು ಯಾರು"],
 "fees": ["ಶುಲ್ಕ ಎಷ್ಟು", "ಹಾಸ್ಟೆಲ್ ಫೀಸ್ ಎಷ್ಟು"], "scholarship": ["ವಿದ್ಯಾರ್ಥಿವೇತನ ಸಿಗುತ್ತಾ"],
 "placements": ["ಉದ್ಯೋಗ ಅವಕಾಶ ಇದೆಯಾ", "ಯಾವ ಕಂಪನಿಗಳು ಬರುತ್ತವೆ"],
 "hostel": ["ಹಾಸ್ಟೆಲ್ ಇದೆಯಾ", "ಉಳಿಯಲು ವ್ಯವಸ್ಥೆ ಇದೆಯಾ", "ವಸತಿ ಸೌಲಭ್ಯ ಬಗ್ಗೆ ಹೇಳಿ"],
 "library": ["ಗ್ರಂಥಾಲಯದ ಬಗ್ಗೆ ತಿಳಿಸಿ"], "labs": ["ಪ್ರಯೋಗಾಲಯಗಳು ಇವೆಯಾ"], "transport": ["ಬಸ್ ಸೌಲಭ್ಯ ಇದೆಯಾ"],
 "facilities": ["ಕಾಲೇಜಿನಲ್ಲಿ ಯಾವ ಸೌಲಭ್ಯಗಳಿವೆ"], "address": ["ಕಾಲೇಜು ಎಲ್ಲಿದೆ"],
 "contact": ["ಕಾಲೇಜಿನ ಫೋನ್ ನಂಬರ್ ಕೊಡಿ"], "about": ["ಕಾಲೇಜಿನ ಬಗ್ಗೆ ಹೇಳಿ"], "greeting": ["ನಮಸ್ಕಾರ"],
 "go_library": ["ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ"], "go_office": ["ಪ್ರವೇಶ ಕಚೇರಿ ಎಲ್ಲಿದೆ"],
 "unknown": ["ಹತ್ತಿರ ಸಿನಿಮಾ ಮಂದಿರ ಉಂಟಾ", "ಇವತ್ತು ಮಳೆ ಬರುತ್ತಾ"],
}
TU = {
 "courses": ["ಏತ್ ಕೋರ್ಸ್ ಉಂಡು", "ಮುಲ್ಪ ದಾದ ಕಲ್ಪೊಲಿ"], "admissions": ["ಪ್ರವೇಶ ಎಂಚ ಆವುಂಡು"],
 "hod_cse": ["ಸಿಎಸ್ಇ ಎಚ್ಒಡಿ ಏರ್"], "principal": ["ಪ್ರಾಂಶುಪಾಲೆರ್ ಏರ್"], "fees": ["ಫೀಸ್ ಎತ್ತ್"],
 "scholarship": ["ವಿದ್ಯಾರ್ಥಿವೇತನ ತಿಕ್ಕುಂಡಾ"], "placements": ["ಉದ್ಯೋಗ ತಿಕ್ಕುಂಡಾ"],
 "hostel": ["ಹಾಸ್ಟೆಲ್ ಉಂಡಾ", "ಉಂತ್ಯೆರೆ ವ್ಯವಸ್ಥೆ ಉಂಡಾ"], "library": ["ಲೈಬ್ರರಿ ಬಗ್ಗೆ ಪನ್ಲೆ"],
 "transport": ["ಬಸ್ ಉಂಡಾ"], "facilities": ["ದಾದ ಸೌಲಭ್ಯ ಉಂಡು"], "contact": ["ಫೋನ್ ನಂಬರ್ ಕೊರ್ಲೆ"],
 "address": ["ಕಾಲೇಜು ಓಲು ಉಂಡು"], "go_library": ["ಗ್ರಂಥಾಲಯ ಓಲು ಉಂಡು"],
}
# (first question, follow-up, group expected for the follow-up)
FOLLOW_UPS = [
    ("Tell me about the CSE department", "who is the HOD?", "hod_cse"),
    ("Who is the HOD of ECE?", "and the faculty?", "faculty_ece"),
    ("Who is the HOD of CSE?", "what about electronics?", "hod_ece"),
    ("List mechanical faculty", "who heads it", "hod_mech"),
    ("What departments are available?", "Who is the HOD of CSE?", "hod_cse"),
]


def setup():
    folder = tempfile.mkdtemp()
    db = os.path.join(folder, "test.db")
    real = migrate.DB_PATH
    if os.path.exists(real):
        shutil.copy(real, db)
    else:
        db_setup.build(db, verbose=False)
    con = sqlite3.connect(db)          # test against the starter knowledge only
    for table in ("college_chunks", "college_faculty"):
        con.execute(f"DROP TABLE IF EXISTS {table}")
    con.commit()
    con.close()
    migrate.migrate(db, make_backup=False)
    return folder, db


def main(verbose=False):
    import app as server                          # phrase lists for greetings etc.
    matcher = Matcher(server.INTENTS, server.ENTITIES)
    folder, db = setup()
    answerer = Answerer(Responder(db), db)
    answerer._verified = lambda name: False       # default: fees/timings unverified

    def ask(text, lang, context=None):
        if lang == "en" and has_kannada(text):
            lang = "kn"
        q = analyse(text, matcher, context)
        return q, answerer.handle(q, lang)

    cases = [(t, lang, group, None) for lang, data in (("en", EN), ("kn", KN), ("tu", TU))
             for group, texts in data.items() for t in texts]
    cases += [(second, "en", group, first) for first, second, group in FOLLOW_UPS]

    results, started = [], time.perf_counter()
    for text, lang, group, first in cases:
        context = None
        if first:
            _, previous = ask(first, lang)
            context = {"intent": previous["intent"], "entity": previous["entity"]}
        q, ans = ask(text, lang, context)
        intents, entity, must, must_not = G[group]
        shown = " ".join([ans["text"], ans["speech"], json.dumps(ans["blocks"], ensure_ascii=False)])
        low = shown.lower()
        intent_ok = ans["intent"] in intents.split()
        entity_ok = entity in (None, "*") or ans["entity"] == entity
        missing = [m for m in must if not any(o.lower() in low for o in m.split("|"))]
        extra = [w for w in must_not if w.lower() in low]
        retrieval = None
        if group in CATEGORY:
            retrieval = any(o.lower() in low for o in CATEGORY[group].split("|"))
        correct = intent_ok and entity_ok and not missing and not extra
        said_no = ans["title"] in ("Not available", "ಮಾಹಿತಿ ಇಲ್ಲ", "ಮಾಹಿತಿ ಇಜ್ಜಿ")
        status = "correct" if correct else "unanswered" if said_no else "incorrect"
        results.append(dict(q=text, lang=lang, group=group, status=status, intent_ok=intent_ok,
                            entity_ok=entity_ok if entity not in (None, "*") else None,
                            retrieval=retrieval, got=f"{ans['intent']}/{ans['entity']}: {ans['text'][:90]}",
                            why=f"missing {missing} extra {extra}"))
    ms = (time.perf_counter() - started) * 1000 / len(cases)
    shutil.rmtree(folder, ignore_errors=True)

    def pct(rows, key):
        rows = [r for r in rows if r[key] is not None]
        return f"{sum(bool(r[key]) for r in rows)}/{len(rows)} ({100 * sum(bool(r[key]) for r in rows) / max(len(rows), 1):.1f}%)"

    count = collections.Counter(r["status"] for r in results)
    lines = ["# CampusVoice test report", "",
             f"- Total questions: **{len(results)}**",
             f"- Correct answers: **{count['correct']}** ({100 * count['correct'] / len(results):.1f}%)",
             f"- Incorrect answers: **{count['incorrect']}**",
             f"- Unanswered (said it has no information when it should have): **{count['unanswered']}**",
             f"- Intent accuracy: {pct(results, 'intent_ok')}",
             f"- Entity accuracy: {pct(results, 'entity_ok')}",
             f"- Retrieval accuracy: {pct(results, 'retrieval')}",
             f"- Average time per question: {ms:.0f} ms", "",
             "These questions were written by the developer who built the fixes and the code was tuned "
             "until they passed, so treat this as a regression check, not as real-world accuracy.", "",
             "| Language | Correct | Total |", "|---|---|---|"]
    for lang, name in (("en", "English"), ("kn", "Kannada"), ("tu", "Tulu")):
        rows = [r for r in results if r["lang"] == lang]
        lines.append(f"| {name} | {sum(r['status'] == 'correct' for r in rows)} | {len(rows)} |")
    lines += ["", "| Question | Language | Result | What Mitra said (start) |", "|---|---|---|---|"]
    for r in results:
        said = r["got"].replace("\n", " ").replace("|", "/")
        lines.append(f"| {r['q']} | {r['lang']} | {r['status']} | {said} |")
    with open(os.path.join(HERE, "test_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[2:11]))
    for lang in ("en", "kn", "tu"):
        rows = [r for r in results if r["lang"] == lang]
        print(f"  {lang}: {sum(r['status'] == 'correct' for r in rows)}/{len(rows)}")
    if verbose:
        for r in results:
            if r["status"] != "correct":
                print(f"{r['status']} [{r['lang']}] {r['group']} {r['q']!r} -> {r['got']!r} {r['why']}")
    return 0 if count["correct"] == len(results) else 1


if __name__ == "__main__":
    sys.exit(main("-v" in sys.argv))

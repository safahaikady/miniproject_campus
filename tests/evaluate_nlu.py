"""
NLU accuracy + latency benchmark for the synopsis targets
(>= 90 % intent accuracy, < 5 ms classification).

    python tests/evaluate_nlu.py            # prints a report, exit code 1 if below target
    python tests/evaluate_nlu.py -v         # also list every miss

The utterances below are written the way visitors actually talk: colloquial,
code-mixed (English words inside Kannada / Tulu sentences), mis-spelt, or
slightly mis-recognised by speech-to-text.  EXTEND THIS LIST with real
recordings from your own demo day to get a trustworthy figure.
"""
import os
import statistics
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "backend"))

from app import INTENTS            # noqa: E402
from src.nlu.entities import ENTITIES   # noqa: E402
from src.nlu.matcher import Matcher     # noqa: E402

# (utterance, expected_intent, expected_entity)
CASES = [
    # ---- English ----
    ("hello mitra", "greeting", None),
    ("good morning", "greeting", None),
    ("hi there", "greeting", None),
    ("how can i get admission here", "admissions", None),
    ("tell me about the admission process", "admissions", None),
    ("i want to join this college", "admissions", None),
    ("what documents are required for admission", "admissions", None),
    ("is there a seat available through comedk", "admissions", None),
    ("what is the fee structure", "fees", None),
    ("how much is the tuition fee", "fees", None),
    ("fees details please", "fees", None),
    ("how much does mba cost", "fees", "mba"),
    ("hostel fees", "fees", "hostel"),
    ("what are the departments", "departments", None),
    ("which courses do you offer", "departments", None),
    ("list the engineering branches", "departments", None),
    ("tell me about the computer science department", "entity_info", "cse"),
    ("who is the hod of cse", "hod", "cse"),
    ("where is the hod of electronics", "hod", "ece"),
    ("i want to meet the head of department of mechanical", "hod", "mech"),
    ("civil hod cabin", "hod", "civil"),
    ("where is the library", "location", "library"),
    ("how do i reach the canteen", "location", "canteen"),
    ("show me the way to the auditorium", "location", "auditorium"),
    ("where can i find the admission office", "location", "admin"),
    ("where is the principal's office", "location", "admin"),
    ("where is cse department", "location", "cse"),
    ("take me to the hostel", "location", "hostel"),
    ("where do i park my car", "location", "parking"),
    ("where is the sports ground", "location", "sports"),
    ("what are the college timings", "timings", None),
    ("what time does the office open", "timings", None),
    ("tell me about placements", "placements", None),
    ("do you have campus placement", "placements", None),
    ("are there any scholarships", "scholarship", None),
    ("i need the contact number", "contact", None),
    ("is there a college bus", "transport", None),
    ("tell me about the college", "about_college", None),
    ("who are you", "about_mitra", None),
    ("thank you so much", "thanks", None),
    ("goodbye", "bye", None),
    ("what can you do", "help", None),
    ("library", "entity_info", "library"),
    ("mba department", "entity_info", "mba"),
    # misspelt / STT-style errors
    ("where is the libary", "location", "library"),
    ("admisson process", "admissions", None),
    ("fee struture", "fees", None),
    ("were is the cantin", "location", "canteen"),
    ("who is the h o d of c s e", "hod", "cse"),
    ("mechnical department", "entity_info", "mech"),
    # ---- Kannada script ----
    ("ನಮಸ್ಕಾರ", "greeting", None),
    ("ಪ್ರವೇಶ ಹೇಗೆ ಪಡೆಯುವುದು", "admissions", None),
    ("ನಾನು ಕಾಲೇಜಿಗೆ ಸೇರಬೇಕು", "admissions", None),
    ("ಶುಲ್ಕ ಎಷ್ಟು", "fees", None),
    ("ಫೀಸ್ ಎಷ್ಟು ಆಗುತ್ತೆ", "fees", None),
    ("ಹಾಸ್ಟೆಲ್ ಶುಲ್ಕ ಎಷ್ಟು", "fees", "hostel"),
    ("ಯಾವ ಯಾವ ವಿಭಾಗಗಳಿವೆ", "departments", None),
    ("ಯಾವ ಕೋರ್ಸ್ ಇದೆ", "departments", None),
    ("ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ", "location", "library"),
    ("ಕ್ಯಾಂಟೀನ್ ಹೇಗೆ ಹೋಗುವುದು", "location", "canteen"),
    ("ಸಭಾಂಗಣಕ್ಕೆ ದಾರಿ ತೋರಿಸಿ", "location", "auditorium"),
    ("ಪ್ರವೇಶ ಕಚೇರಿ ಎಲ್ಲಿದೆ", "location", "admin"),
    ("ಪ್ರವೇಶ ದ್ವಾರ ಎಲ್ಲಿದೆ", "location", "entrance"),
    ("ಸಿಎಸ್ಇ ಎಚ್ಒಡಿ ಯಾರು", "hod", "cse"),
    ("ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು ಎಲ್ಲಿದ್ದಾರೆ", "hod", "cse"),
    ("ಮೆಕ್ಯಾನಿಕಲ್ ಎಚ್ಒಡಿ", "hod", "mech"),
    ("ಸಿವಿಲ್ ವಿಭಾಗ ಎಲ್ಲಿದೆ", "location", "civil"),
    ("ಕಾಲೇಜು ಸಮಯ ಎಷ್ಟು", "timings", None),
    ("ಉದ್ಯೋಗ ಅವಕಾಶ ಇದೆಯಾ", "placements", None),
    ("ವಿದ್ಯಾರ್ಥಿವೇತನ ಸಿಗುತ್ತಾ", "scholarship", None),
    ("ಬಸ್ ಸೌಲಭ್ಯ ಇದೆಯಾ", "transport", None),
    ("ಧನ್ಯವಾದಗಳು", "thanks", None),
    ("ನೀವು ಯಾರು", "about_mitra", None),
    ("ಹಾಸ್ಟೆಲ್", "entity_info", "hostel"),
    ("ಎಲ್ಲಿದೆ ಗ್ರಂಥಾಲಯ", "location", "library"),
    ("ಪಾರ್ಕಿಂಗ್ ಎಲ್ಲಿದೆ", "location", "parking"),
    # ---- code-mixed Kannada + English ----
    ("CSE HOD ಎಲ್ಲಿದ್ದಾರೆ", "hod", "cse"),
    ("library ಎಲ್ಲಿದೆ", "location", "library"),
    ("fees ಎಷ್ಟು", "fees", None),
    ("admission ಹೇಗೆ", "admissions", None),
    ("canteen ಗೆ ದಾರಿ", "location", "canteen"),
    ("ISE department ಎಲ್ಲಿದೆ", "location", "ise"),
    # ---- Tulu (Kannada script) ----
    ("ನಮಸ್ಕಾರ ಎಂಚ ಉಲ್ಲರ್", "greeting", None),
    ("ಫೀಸ್ ಎತ್ತ್", "fees", None),
    ("ಪ್ರವೇಶ ಎಂಚ ಆವುಂಡು", "admissions", None),
    ("ಗ್ರಂಥಾಲಯ ಓಲು ಉಂಡು", "location", "library"),
    ("ಕ್ಯಾಂಟೀನ್ ಓಲು ಉಂಡು", "location", "canteen"),
    ("ಸಿಎಸ್ಇ ಎಚ್ಒಡಿ ಏರ್", "hod", "cse"),
    ("ಏತ್ ವಿಭಾಗೊಲು ಉಂಡು", "departments", None),
    ("ಹಾಸ್ಟೆಲ್ ಫೀಸ್ ಎತ್ತ್", "fees", "hostel"),
    ("ಸಮಯ ಎತ್ತ್", "timings", None),
    ("ಧನ್ಯವಾದ", "thanks", None),
    ("ಬರ್ಪೆ", "bye", None),
    ("ಎಂಬಿಎ ವಿಭಾಗ ಓಲು ಉಂಡು", "location", "mba"),
    # ---- romanised Kannada ("Kanglish") ----
    ("library ellide", "location", "library"),
    ("namaskara", "greeting", None),
    ("fees eshtu", "fees", None),
    # ---- out of scope should NOT be forced into an intent ----
    ("what is the weather today", "fallback", None),
    ("who won the cricket match", "fallback", None),
    ("asdf qwer", "fallback", None),
]


def main(verbose=False):
    m = Matcher(INTENTS, ENTITIES)
    print(f"NLU engine: {'RapidFuzz' if m.using_rapidfuzz else 'difflib fallback (install rapidfuzz for the real speed)'}")
    ok_intent = ok_entity = n_entity = 0
    lat = []
    misses = []
    for text, want_i, want_e in CASES:
        t0 = time.perf_counter()
        p = m.parse(text)
        lat.append((time.perf_counter() - t0) * 1000)
        got_i = p.intent or "fallback"
        # an entity-only parse counts as correct for "location" asks answered via entity_info
        good_i = got_i == want_i
        if good_i:
            ok_intent += 1
        else:
            misses.append((text, want_i, want_e, got_i, p.entity))
        if want_e is not None:
            n_entity += 1
            if p.entity == want_e:
                ok_entity += 1
            elif good_i:
                misses.append((text, want_i, want_e, got_i, p.entity))
    n = len(CASES)
    acc = 100 * ok_intent / n
    print(f"\nUtterances         : {n}")
    print(f"Intent accuracy    : {ok_intent}/{n} = {acc:.1f}%   (target >= 90%)")
    print(f"Entity accuracy    : {ok_entity}/{n_entity} = {100 * ok_entity / n_entity:.1f}%")
    print(f"Latency  mean/p95/max: {statistics.mean(lat):.2f} / {sorted(lat)[int(.95 * n) - 1]:.2f} / {max(lat):.2f} ms"
          f"   (target < 5 ms with RapidFuzz)")
    if verbose or misses:
        print("\nMisses:")
        for text, wi, we, gi, ge in misses:
            print(f"  {text!r:55} want {wi}/{we}  got {gi}/{ge}")
    return 0 if acc >= 90 else 1


if __name__ == "__main__":
    sys.exit(main("-v" in sys.argv))

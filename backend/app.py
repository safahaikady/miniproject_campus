
"""
CampusVoice Kiosk - Flask server
================================
Offline multilingual (Kannada / Tulu / English) voice assistant for SMVITM.

    python app.py            ->  http://localhost:5000

Routes
    /                  kiosk display (Mitra + map)
    /admin             usage dashboard
    /api/status        health check
    /api/query         POST {text|intent[,entity],lang}
    /api/tts           POST {text,lang} -> audio
    /api/stt           POST raw 16 kHz mono WAV
    /api/map           campus map geometry
    /api/route         campus directions
    /api/feedback      POST {rating 1-5, query_id}
"""

from __future__ import annotations

import os
import socket
import sys
import time
import webbrowser
from threading import Timer

from flask import Flask, Response, jsonify, render_template, request

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
PROJECT_ROOT = os.path.dirname(ROOT)

from src.database import db_setup
from src.nlu.entities import ENTITIES
from src.nlu.matcher import Matcher, has_kannada
from src.nlu.responder import Responder
from src.nlu.college_search import search_college_info
from src.voice.stt import get_vosk
from src.voice.tts import tts_service


# --------------------------------------------------------------------------- #
# INTENTS
# --------------------------------------------------------------------------- #

INTENTS = {
    "greeting": {
        "en": ["hello", "hi", "hey", "hey mitra", "hello mitra", "good morning", "good afternoon", "good evening",
               "namaste", "howdy"],
        "kn": ["ನಮಸ್ಕಾರ", "ನಮಸ್ತೆ", "ಹಲೋ", "ಹಾಯ್", "ಶುಭೋದಯ", "ಶುಭ ಮಧ್ಯಾಹ್ನ", "ಶುಭ ಸಂಜೆ", "namaskara", "namaskar"],
        "tu": ["ಎಂಚ ಉಲ್ಲರ್", "ಎಂಚ ಉಲ್ಲಾರ್", "ಎಂಚ ಉಲ್ಲೆರ್", "ಕುಶಲ", "ಎಂಚಿನ", "enchina", "yenchina"],
    },
    "admissions": {
        "en": ["admission", "admissions", "how to join", "how can i join", "how to apply", "apply for admission",
               "want to join", "join the college", "seat", "eligibility", "kcet", "cet", "comedk", "counselling",
               "counseling", "documents required", "required documents", "admission process", "take admission"],
        "kn": ["ಪ್ರವೇಶ", "ಅಡ್ಮிஷನ್", "ದಾಖಲಾತಿ", "ಸೇರಲು", "ಸೇರಬೇಕು", "ಸೀಟು", "ಸೀಟ್", "ಅರ್ಜಿ", "ಸಿಇಟಿ",
               "ಕಾಮೆಡ್", "ಅರ್ಹತೆ", "ಕೌನ್ಸೆಲಿಂಗ್", "pravesha", "admission bekku"],
        "tu": ["ಪ್ರವೇಶ", "ಅಡ್ಮಿಷನ್", "ಸೇರ್ಪುಗ", "ಸೇರೊಡು", "ಸೀಟ್", "ಅರ್ಜಿ", "ಸೇರ್‌ವೊಡು"],
    },
    "fees": {
        "en": ["fees", "fee", "fee structure", "how much fee", "tuition fee", "tuition", "cost of course",
               "what is the fee", "fee details", "how much does it cost", "payment", "charges", "how much to pay"],
        "kn": ["ಶುಲ್ಕ", "ಫೀಸ್", "ಫೀಸು", "ಎಷ್ಟು ಶುಲ್ಕ", "ಶುಲ್ಕ ಎಷ್ಟು", "ಹಣ ಎಷ್ಟು", "ಖರ್ಚು ಎಷ್ಟು", "ಪಾವತಿ",
               "ಫೀಸ್ ಎಷ್ಟು", "shulka", "fees eshtu"],
        "tu": ["ಫೀಸ್", "ಶುಲ್ಕ", "ಫೀಸ್ ಎತ್ತ್", "ಫೀಸ್ ಎಷ್ಟ್", "ಎತ್ತ್ ಫೀಸ್", "ಪಣ ಎತ್ತ್", "ಖರ್ಚು ಎತ್ತ್"],
    },
    "departments": {
        "en": ["departments", "department", "list of departments", "which courses", "what courses", "courses offered",
               "branches", "engineering branches", "programs offered", "programmes offered", "courses available",
               "which branches", "streams"],
        "kn": ["ವಿಭಾಗಗಳು", "ವಿಭಾಗ", "ಕೋರ್ಸ್", "ಕೋರ್ಸ್‌ಗಳು", "ಕೋರ್ಸುಗಳು", "ಶಾಖೆಗಳು", "ಯಾವ ವಿಭಾಗ", "ಬ್ರಾಂಚ್", "ಬ್ರಾಂಚ್‌ಗಳು"],
        "tu": ["ವಿಭಾಗೊಲು", "ವಿಭಾಗ", "ಕೋರ್ಸ್", "ಕೋರ್ಸ್‌ಲು", "ಬ್ರಾಂಚ್", "ಏತ್ ವಿಭಾಗ", "ಯಾವ ವಿಭಾಗ"],
    },
    "hod": {
        "en": [
    "hod", "h o d", "head of department",
    "head of the department", "who is the hod",
    "hod cabin", "hod office", "department head",
    "meet the hod", "department chief",
    "head of cse", "head of the cse department",
    "main of cse", "main of the cse department",
    "who is the cse head", "cse department head",
    "who leads cse"
],
        "kn": ["ಎಚ್ಒಡಿ", "ಹೆಚ್ಒಡಿ", "ಎಚ್.ಒ.ಡಿ", "ಹೆಚ್ ಓ ಡಿ", "ಎಚ್ ಒ ಡಿ", "ವಿಭಾಗ ಮುಖ್ಯಸ್ಥ", "ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥ",
               "ಮುಖ್ಯಸ್ಥರು", "ಮುಖ್ಯಸ್ಥ", "ಎಚ್ಒಡಿ ಯಾರು"],
        "tu": ["ಎಚ್ಒಡಿ", "ಹೆಚ್ಒಡಿ", "ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥೆರ್", "ಮುಖ್ಯಸ್ಥೆರ್", "ಮುಖ್ಯಸ್ಥೆ", "ಎಚ್ಒಡಿ ಏರ್"],
    },
        "faculty": {
        "en": [
            "faculty", "faculties", "faculty members",
            "teaching staff", "staff members",
            "list of faculty", "show faculty",
            "faculty details", "teachers in department",
            "lecturers"
        ],
        "kn": [
            "faculty", "faculties", "faculty members",
            "teaching staff", "teachers"
        ],
        "tu": [
            "faculty", "faculties", "faculty members",
            "teaching staff", "teachers"
        ],
    },
    "location": {
        "en": ["where is", "where's", "where can i find", "how to reach", "how do i reach", "how do i go to",
               "how to go to", "show me the way", "show the way", "directions to", "direction", "way to", "find",
               "take me to", "navigate to", "location of", "route to", "path to", "go to", "wheres", "where"],
        "kn": ["ಎಲ್ಲಿದೆ", "ಎಲ್ಲಿದ್ದಾರೆ", "ಎಲ್ಲಿ", "ದಾರಿ ಯಾವುದು", "ದಾರಿ ತೋರಿಸಿ", "ದಾರಿ", "ಹೇಗೆ ಹೋಗುವುದು",
               "ಹೋಗುವುದು ಹೇಗೆ", "ಹೇಗೆ ಹೋಗಬೇಕು", "ಕರೆದುಕೊಂಡು ಹೋಗಿ", "ಹೋಗಬೇಕು", "ಇರುವುದು ಎಲ್ಲಿ", "ellide", "elli"],
        "tu": ["ಓಲು ಉಂಡು", "ಎಲ್ಲಿ ಉಂಡು", "ಓಲು", "ದಾರಿ ತೋಜಾವ್", "ದಾರಿ ಎಂಚ", "ಪೋಪುಂದು ಎಂಚ", "ಓಲು ಉಲ್ಲೆರ್",
               "ಪೋಯೊಡು", "ದಾರಿ ತೋಜಾವುಲೆ"],
    },
    "timings": {
        "en": ["timings", "timing", "what time", "opening hours", "working hours", "college hours", "open time",
               "closing time", "when does it open", "office hours", "time table"],
        "kn": ["ಸಮಯ", "ಸಮಯ ಎಷ್ಟು", "ಯಾವಾಗ ತೆರೆಯುತ್ತದೆ", "ಕೆಲಸದ ಸಮಯ", "ಕಾಲೇಜು ಸಮಯ", "ಗಂಟೆ ಎಷ್ಟು", "ತೆರೆಯುವ ಸಮಯ"],
        "tu": ["ಸಮಯ", "ಸಮಯ ಎತ್ತ್", "ಎಪ್ಪ ತೆರೆಪುಂಡು", "ಕೆಲಸದ ಸಮಯ", "ಕಾಲೇಜು ಸಮಯ"],
    },
    "placements": {
        "en": ["placement", "placements", "campus placement", "jobs", "recruitment", "companies visit",
               "training and placement", "job opportunities", "internship"],
        "kn": ["ಉದ್ಯೋಗ", "ಪ್ಲೇಸ್‌ಮೆಂಟ್", "ಪ್ಲೇಸ್ಮೆಂಟ್", "ನೌಕರಿ", "ಕಂಪನಿ", "ಇಂಟರ್ನ್‌ಶಿಪ್", "ಕ್ಯಾಂಪಸ್ ಸಂದರ್ಶನ"],
        "tu": ["ಉದ್ಯೋಗ", "ಪ್ಲೇಸ್‌ಮೆಂಟ್", "ಪ್ಲೇಸ್ಮೆಂಟ್", "ನೌಕರಿ", "ಕಂಪನಿ"],
    },
    "scholarship": {
        "en": ["scholarship", "scholarships", "financial aid", "fee concession", "fee waiver", "stipend", "bursary"],
        "kn": ["ವಿದ್ಯಾರ್ಥಿವೇತನ", "ಸ್ಕಾಲರ್‌ಶಿಪ್", "ಸ್ಕಾಲರ್ಶಿಪ್", "ಶುಲ್ಕ ವಿನಾಯಿತಿ", "ಧನಸಹಾಯ"],
        "tu": ["ವಿದ್ಯಾರ್ಥಿವೇತನ", "ಸ್ಕಾಲರ್‌ಶಿಪ್", "ಸ್ಕಾಲರ್ಶಿಪ್", "ಫೀಸ್ ವಿನಾಯಿತಿ"],
    },
    "contact": {
        "en": ["contact", "phone number", "phone", "call", "email", "contact number", "helpline", "reach the college",
               "talk to someone"],
        "kn": ["ಸಂಪರ್ಕ", "ಫೋನ್ ನಂಬರ್", "ಫೋನ್", "ದೂರವಾಣಿ", "ಇಮೇಲ್", "ಕರೆ ಮಾಡಲು", "ಮೊಬೈಲ್ ನಂಬರ್"],
        "tu": ["ಸಂಪರ್ಕ", "ಫೋನ್ ನಂಬರ್", "ಫೋನ್", "ದೂರವಾಣಿ", "ಇಮೇಲ್"],
    },
    "transport": {
        "en": ["bus", "college bus", "bus route", "bus pass", "transport", "bus facility", "bus timing", "bus stop"],
        "kn": ["ಬಸ್", "ಕಾಲೇಜು ಬಸ್", "ಬಸ್ ಮಾರ್ಗ", "ಸಾರಿಗೆ", "ಬಸ್ ನಿಲ್ದಾಣ", "ಬಸ್ ಪಾಸ್"],
        "tu": ["ಬಸ್", "ಕಾಲೇಜು ಬಸ್", "ಬಸ್ ಮಾರ್ಗ", "ಸಾರಿಗೆ", "ಬಸ್ ಪಾಸ್"],
    },
    "principal": {
        "en": [
            "principal",
            "who is the principal",
            "who is our principal",
            "name of the principal",
            "college principal",
            "tell me about the principal"
        ],
        "kn": [],
        "tu": [],
    },
    "about_college": {
        "en": ["about the college", "about college", "about smvitm", "tell me about the college", "what is smvitm",
               "about this college", "college information", "smvit", "smvitm"],
        "kn": ["ಕಾಲೇಜಿನ ಬಗ್ಗೆ", "ಕಾಲೇಜು ಬಗ್ಗೆ", "ಎಸ್‌ಎಂವಿಐಟಿಎಂ ಬಗ್ಗೆ", "ಕಾಲೇಜು ಮಾಹಿತಿ", "ಈ ಕಾಲೇಜು ಬಗ್ಗೆ"],
        "tu": ["ಕಾಲೇಜುದ ಬಗ್ಗೆ", "ಕಾಲೇಜು ಬಗ್ಗೆ", "ಎಸ್‌ಎಂವಿಐಟಿಎಂ ಬಗ್ಗೆ", "ಕಾಲೇಜು ಮಾಹಿತಿ"],
    },
    "about_mitra": {
        "en": ["who are you", "what are you", "your name", "what is your name", "who is mitra", "about mitra",
               "are you a robot", "introduce yourself", "tell me about yourself"],
        "kn": ["ನೀನು ಯಾರು", "ನೀವು ಯಾರು", "ನಿನ್ನ ಹೆಸರೇನು", "ನಿಮ್ಮ ಹೆಸರೇನು", "ಮಿತ್ರ ಯಾರು", "ಮಿತ್ರನ ಬಗ್ಗೆ", "ಪರಿಚಯ ಮಾಡಿಕೊಳ್ಳಿ"],
        "tu": ["ಈರ್ ಏರ್", "ನೀನು ಏರ್", "ಈರೆ ಪುದರ್ ಎಂಚ", "ಈರೆನ ಪುದರ್", "ಮಿತ್ರ ಏರ್", "ಮಿತ್ರೆನ ಬಗ್ಗೆ"],
    },
    "thanks": {
        "en": ["thanks", "thank you", "thank you so much", "thanks a lot", "great help", "that helped"],
        "kn": ["ಧನ್ಯವಾದ", "ಧನ್ಯವಾದಗಳು", "ಥ್ಯಾಂಕ್ಸ್", "ಥ್ಯಾಂಕ್ ಯು", "ಸಹಾಯಕ್ಕೆ ಧನ್ಯವಾದ"],
        "tu": ["ಧನ್ಯವಾದ", "ಧನ್ಯವಾದೊಲು", "ಥ್ಯಾಂಕ್ಸ್", "ಬಲೆ ಧನ್ಯವಾದ"],
    },
    "bye": {
        "en": ["bye", "goodbye", "good bye", "see you", "see you later", "take care"],
        "kn": ["ಹೋಗಿ ಬರುತ್ತೇನೆ", "ಬೈ", "ವಿದಾಯ", "ಮತ್ತೆ ಸಿಗೋಣ", "ಹೋಗಿ ಬರ್ತೀನಿ"],
        "tu": ["ಬರ್ಪೆ", "ಬೈ", "ಬೊಕ್ಕ ಸಿಗುವ", "ಪೋಂಡು ಬರ್ಪೆ"],
    },
    "help": {
        "en": ["help", "help me", "what can you do", "what can i ask", "how does this work", "options"],
        "kn": ["ಸಹಾಯ", "ಸಹಾಯ ಮಾಡಿ", "ನೀನು ಏನು ಮಾಡಬಹುದು", "ಏನು ಕೇಳಬಹುದು", "ನೀವು ಏನು ಮಾಡಬಲ್ಲಿರಿ"],
        "tu": ["ಸಹಾಯ", "ಸಹಾಯ ಮಲ್ಪುಲೆ", "ಈರ್ ಎಂಚ ಸಹಾಯ ಮಲ್ಪುವೆರ್", "ಏತ್ ಕೇನೊಲಿ"],
    },

}


# --------------------------------------------------------------------------- #
# FLASK APPLICATION
# --------------------------------------------------------------------------- #

app = Flask(
    __name__,
    template_folder=os.path.join(PROJECT_ROOT, "frontend", "templates"),
    static_folder=os.path.join(PROJECT_ROOT, "frontend", "static"),
    static_url_path="/static"
)

app.config["JSON_AS_ASCII"] = False
app.json.ensure_ascii = False

DB_PATH = db_setup.ensure()
matcher = Matcher(INTENTS, ENTITIES)
responder = Responder(DB_PATH)
vosk_service = get_vosk()
STARTED = time.time()


def _db():
    import sqlite3
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


_net_cache = {"t": 0.0, "ok": False}


def internet_available() -> bool:
    """Cheap, cached reachability probe."""
    if time.time() - _net_cache["t"] < 8:
        return _net_cache["ok"]

    ok = False

    try:
        socket.create_connection(("1.1.1.1", 53), timeout=0.6).close()
        ok = True
    except OSError:
        pass

    _net_cache.update(t=time.time(), ok=ok)
    return ok


# --------------------------------------------------------------------------- #
# MAIN PAGES
# --------------------------------------------------------------------------- #

@app.get("/")
def index():
    return render_template("index.html")


@app.get("/admin")
def admin():
    return render_template("admin.html")


# --------------------------------------------------------------------------- #
# STATUS
# --------------------------------------------------------------------------- #

@app.get("/api/status")
def status():
    con = _db()

    try:
        counts = {
            t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("departments", "locations", "fees", "info", "query_log")
        }
        db_ok = True

    except Exception as exc:
        counts, db_ok = {"error": str(exc)}, False

    finally:
        con.close()

    return jsonify({
        "status": "ok" if db_ok else "degraded",
        "uptime_s": int(time.time() - STARTED),
        "database": {
            "ok": db_ok,
            "path": os.path.relpath(DB_PATH, ROOT),
            **counts
        },
        "nlu": {
            "engine": "rapidfuzz" if matcher.using_rapidfuzz else "difflib-fallback",
            "phrases": len(matcher.phrases),
            "aliases": len(matcher.aliases)
        },
        "vosk": vosk_service.status(),
        "tts": tts_service.status(),
        "internet": internet_available()
    })


# --------------------------------------------------------------------------- #
# QUERY API
# --------------------------------------------------------------------------- #

@app.post("/api/query")
def query():
    t0 = time.perf_counter()

    body = request.get_json(silent=True) or {}
    text = (body.get("text") or "").strip()

    lang = body.get("lang") if body.get("lang") in ("en", "kn", "tu") else "en"

    intent = body.get("intent")
    entity = body.get("entity")
    conf = 100.0

    source = "touch" if intent else "voice"

    # Run normal NLU when an intent is not already supplied.
    if not intent:
        parsed = matcher.parse(text)

        intent = parsed.intent
        entity = parsed.entity
        conf = parsed.confidence

        # Detect Kannada script.
        if lang == "en" and has_kannada(text):
            lang = "kn"

        if intent is None:
            intent = "fallback"

    # Get the normal answer first.
    ans = responder.respond(intent, entity, lang)

    # Search college chunks for relevant English information questions.
    # Preserve structured responses for fees, HOD, locations, timings,
    # greetings, and other special intents.
    chunk_search_intents = {
    "fallback",
    "admissions",
    "departments",
    "placements",
    "about_college",
    "principal",
    "transport",
    "scholarship",
    "contact"
}

    if lang == "en" and text and intent in chunk_search_intents:

        result = search_college_info(text)

        if result and result["score"] >= 0.7:

            # Make sure placement questions do not receive unrelated
            # department or MBA information.
            if intent == "placements":
                topic = result["topic"].lower()
                section = result["section"].lower()
                answer = result["text"].lower()

                if not any(word in topic + " " + section + " " + answer
                           for word in ["placement", "recruitment", "career", "training"]):
                    result = None

        if result and result["score"] >= 0.7:

            title = result["topic"]

            if result["section"]:
                title += " - " + result["section"]

            speech = result["text"]

            ans.update({
                "intent": "college_info",
                "entity": None,
                "title": title,
                "speech": speech,
                "text": speech,
                "blocks": [],
                "map": None,
                "mood": None
            })

    # Calculate response time.
    latency = round((time.perf_counter() - t0) * 1000, 2)

    # Save query in database.
    qid = None

    try:
        con = _db()

        cur = con.execute(
            "INSERT INTO query_log "
            "(text, lang, intent, entity, confidence, latency_ms, source) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                text or f"[{intent}]",
                lang,
                ans["intent"],
                entity,
                conf,
                latency,
                source
            )
        )

        qid = cur.lastrowid

        con.commit()
        con.close()

    except Exception as exc:
        print("Query log error:", exc)

    ans.update({
        "query_id": qid,
        "confidence": round(conf, 1),
        "latency_ms": latency,
        "heard": text
    })

    return jsonify(ans)


# --------------------------------------------------------------------------- #
# TEXT TO SPEECH
# --------------------------------------------------------------------------- #

@app.post("/api/tts")
def tts():
    body = request.get_json(silent=True) or {}

    text = (body.get("text") or "").strip()
    lang = body.get("lang", "en")

    if not text:
        return jsonify({"error": "empty text"}), 400

    try:
        data, mime, engine = tts_service.synthesize(text, lang)

    except Exception as exc:
        return jsonify({
            "fallback": "browser",
            "reason": str(exc)[:300]
        }), 503

    resp = Response(data, mimetype=mime)
    resp.headers["X-TTS-Engine"] = engine
    resp.headers["Cache-Control"] = "no-store"

    return resp


# --------------------------------------------------------------------------- #
# SPEECH TO TEXT
# --------------------------------------------------------------------------- #

@app.post("/api/stt")
def stt():
    lang = request.args.get("lang", "en")
    wav = request.get_data()

    audio_dir = os.path.join(PROJECT_ROOT, "data", "audio_cache")
    os.makedirs(audio_dir, exist_ok=True)

    with open(os.path.join(audio_dir, "test_recording.wav"), "wb") as f:
        f.write(wav)

    print("Audio saved:", len(wav), "bytes")

    if not wav:
        return jsonify({"error": "no audio"}), 400

    try:
        text = vosk_service.transcribe(wav, lang)

    except Exception as exc:
        return jsonify({
            "error": str(exc),
            "available": vosk_service.loaded
        }), 503

    return jsonify({
        "text": text,
        "engine": "vosk"
    })


# --------------------------------------------------------------------------- #
# CAMPUS MAP
# --------------------------------------------------------------------------- #

@app.get("/api/map")
def map_data():
    return jsonify(responder.map_data())


# --------------------------------------------------------------------------- #
# CAMPUS ROUTE
# --------------------------------------------------------------------------- #

@app.get("/api/route")
def route():
    r = responder.route(
        request.args.get("to", ""),
        request.args.get("lang", "en")
    )

    return (jsonify(r), 200) if r else (
        jsonify({"error": "unknown location"}),
        404
    )


# --------------------------------------------------------------------------- #
# FEEDBACK
# --------------------------------------------------------------------------- #

@app.post("/api/feedback")
def feedback():
    body = request.get_json(silent=True) or {}

    try:
        rating = int(body.get("rating"))

    except (TypeError, ValueError):
        return jsonify({"error": "rating 1-5 required"}), 400

    if not 1 <= rating <= 5:
        return jsonify({"error": "rating 1-5 required"}), 400

    con = _db()

    con.execute(
        "INSERT INTO feedback (query_id, rating) VALUES (?,?)",
        (body.get("query_id"), rating)
    )

    con.commit()
    con.close()

    return jsonify({"ok": True})


# --------------------------------------------------------------------------- #
# ADMIN DASHBOARD STATISTICS
# --------------------------------------------------------------------------- #

@app.get("/api/admin/stats")
def admin_stats():
    con = _db()

    q = lambda sql, *a: [
        dict(r) for r in con.execute(sql, a)
    ]

    out = {
        "total": con.execute(
            "SELECT COUNT(*) FROM query_log"
        ).fetchone()[0],

        "avg_latency_ms": con.execute(
            "SELECT ROUND(AVG(latency_ms),2) FROM query_log"
        ).fetchone()[0],

        "max_latency_ms": con.execute(
            "SELECT ROUND(MAX(latency_ms),2) FROM query_log"
        ).fetchone()[0],

        "fallbacks": con.execute(
            "SELECT COUNT(*) FROM query_log WHERE intent='fallback'"
        ).fetchone()[0],

        "avg_rating": con.execute(
            "SELECT ROUND(AVG(rating),2) FROM feedback"
        ).fetchone()[0],

        "ratings": con.execute(
            "SELECT COUNT(*) FROM feedback"
        ).fetchone()[0],

        "by_lang": q(
            "SELECT lang AS k, COUNT(*) AS n "
            "FROM query_log GROUP BY lang ORDER BY n DESC"
        ),

        "by_intent": q(
            "SELECT intent AS k, COUNT(*) AS n "
            "FROM query_log GROUP BY intent ORDER BY n DESC LIMIT 12"
        ),

        "by_source": q(
            "SELECT source AS k, COUNT(*) AS n "
            "FROM query_log GROUP BY source"
        ),

        "recent": q(
            "SELECT id, ts, text, lang, intent, entity, confidence, latency_ms, source "
            "FROM query_log ORDER BY id DESC LIMIT 25"
        )
    }

    con.close()

    return jsonify(out)


# --------------------------------------------------------------------------- #
# DISABLE CACHE FOR KIOSK FILES
# --------------------------------------------------------------------------- #

@app.after_request
def no_cache_static(resp):
    if request.path.startswith("/static/") or request.path == "/":
        resp.headers["Cache-Control"] = "no-cache"

    return resp


# --------------------------------------------------------------------------- #
# START SERVER
# --------------------------------------------------------------------------- #

if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    print("=" * 62)
    print("  CampusVoice Kiosk  -  SMVITM")
    print(f"  Open  http://localhost:{port}   (admin: /admin, health: /api/status)")
    print(
        f"  NLU engine : "
        f"{'RapidFuzz' if matcher.using_rapidfuzz else 'difflib fallback (pip install rapidfuzz)'}"
    )
    print(
        f"  Vosk       : "
        f"{'loaded' if vosk_service.loaded else 'not loaded (optional)'}"
    )
    print(
        f"  TTS cache  : "
        f"{tts_service.status()['cache_files']} pre-generated audio files"
    )
    print("=" * 62)

    Timer(
        1.5,
        lambda: webbrowser.open(f"http://127.0.0.1:{port}")
    ).start()

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False,
        threaded=True
    )

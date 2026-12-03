# CampusVoice Kiosk — SMVITM

**An offline multilingual (Kannada · Tulu · English) voice assistant for college navigation and information**
Project Group 03 · Dept. of CSE · 2026-27 · Shri Madhwa Vadiraja Institute of Technology & Management, Bantakal, Udupi

Software-only TV kiosk: a Flask server on any laptop/PC + Chrome in kiosk mode on an HDMI TV (₹0 hardware).

## What is in the box (synopsis → code)

| Synopsis item | Where it is |
|---|---|
| Animated robot **Mitra** (Idle / Listening / Thinking / Speaking / Happy, real-time lip-sync, 60 FPS) | `templates/mitra.svg.html`, `static/js/mascot.js`, `static/css/mitra.css` |
| Glassmorphic 1080p dark UI, standby → language → listen flow | `templates/index.html`, `static/css/style.css`, `static/js/app.js` |
| Dual-engine voice (Sarvam Bulbul → Edge neural → gTTS → on-disk cache → browser voice) with **circuit breaker** | `src/voice/tts.py`, `static/js/voice.js` |
| Offline speech recognition (Web Speech, automatic fallback to **Vosk**) | `static/js/voice.js`, `src/voice/stt.py` |
| **RapidFuzz** multilingual intent classifier (EN / KN / TU, code-mixed) | `src/nlu/matcher.py`, `src/nlu/entities.py`, `INTENTS` in `app.py` |
| Normalised **SQLite** knowledge base | `src/database/db_setup.py` → `data/campusvoice.db` |
| Interactive **SVG campus map** with route highlighting + turn-by-turn steps | `static/js/map.js`, route finder in `src/nlu/responder.py` |
| One-click launch | `start_kiosk.bat` (Windows), `start_kiosk.sh` (Ubuntu) |
| Metrics (accuracy, latency, satisfaction rating) | `tests/evaluate_nlu.py`, `/admin` dashboard |

## Quick start
```bat
cd campusvoice-kiosk
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py            :: open http://localhost:5000
```
or double-click `start_kiosk.bat`. Shortcuts: **Space** = microphone, **Esc** = standby, keyboard icon = type a question.
Health check: `/api/status` · analytics: `/admin`.

## Going fully offline (important)
1. **Speech output.** Run once while online: `python -m src.voice.prewarm`. It caches every canned answer (all 3 languages) in `data/audio_cache/`; afterwards the kiosk speaks in the neural voice with no internet. Optional: `set SARVAM_API_KEY=...` for Sarvam Bulbul as primary.
   *Note:* `edge-tts` and `gTTS` themselves call online services — the cache (and the browser voice) is what makes the offline fallback work.
2. **Speech input.** Chrome's Web Speech API needs internet. Offline, the kiosk switches to Vosk (manual §4). Official Vosk models exist for English (Indian); a Kannada model must be supplied by you — without one, Kannada/Tulu offline input uses the touch cards.
3. Tulu has no TTS/ASR engine; Tulu is written in Kannada script and spoken with the Kannada voice (as in the synopsis).

## ⚠ Replace the sample data before the demo
`src/database/db_setup.py` contains **placeholder** fees, timings, HOD names (blank), and a *schematic* floor plan. Replace with official SMVITM data and trace the real blueprint into `LOCATIONS`/`MAP_NODES`/`MAP_EDGES`, then `python src/database/db_setup.py`. Have the Kannada/Tulu strings checked by native speakers (the Tulu is best-effort).

## Extending
* New keywords → `INTENTS` in `app.py`; new place/department aliases → `src/nlu/entities.py`.
* Accuracy test: `python tests/evaluate_nlu.py -v` (add real recordings to `CASES`).

## Layout
```
app.py  start_kiosk.bat/.sh  requirements.txt
src/database/db_setup.py   src/nlu/{matcher,entities,responder,fuzzy}.py   src/voice/{tts,stt,prewarm}.py
templates/{index,admin}.html, mitra.svg.html     static/{css,js}/     data/{campusvoice.db,vosk_models,audio_cache}
tests/evaluate_nlu.py
```

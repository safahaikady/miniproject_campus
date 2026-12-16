"""Dual-engine text-to-speech with a circuit breaker and an on-disk audio cache.

    request ─► audio cache hit? ──yes──► play instantly (works 100 % offline)
                    │ no
                    ▼
      PRIMARY   Sarvam AI "Bulbul"   (cloud, set SARVAM_API_KEY)      ┐ circuit
      SECONDARY Microsoft Edge neural (edge-tts, kn-IN-GaganNeural)   │ breaker
      TERTIARY  gTTS                                                  ┘ per engine
                    │ all failed / no internet
                    ▼
      the browser falls back to the OS speech-synthesis voice (see static/js/voice.js)

Offline operation: run  `python -m src.voice.prewarm`  once while online.  Every
canned answer is then cached under data/audio_cache/ and is played back with
studio quality and zero network latency - even with the cable unplugged.

Tulu has no commercial TTS voice; Tulu answers are written in Kannada script and
are spoken with the Kannada voice (as stated in the project synopsis).
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE_DIR = os.path.join(ROOT, "data", "audio_cache")
# Audio generated before the code moved into backend/ lives in the project's data folder.
OLD_CACHE_DIR = os.path.join(os.path.dirname(ROOT), "data", "audio_cache")

EDGE_VOICES = {"en": "en-IN-PrabhatNeural", "kn": "kn-IN-GaganNeural", "tu": "kn-IN-GaganNeural"}
SARVAM_LANG = {"en": "en-IN", "kn": "kn-IN", "tu": "kn-IN"}
GTTS_LANG = {"en": "en", "kn": "kn", "tu": "kn"}


class CircuitBreaker:
    """Opens after `threshold` consecutive failures; half-opens after `reset_s`."""

    def __init__(self, threshold=2, reset_s=60):
        self.threshold, self.reset_s = threshold, reset_s
        self.failures, self.opened_at = 0, 0.0

    @property
    def is_open(self) -> bool:
        if self.failures < self.threshold:
            return False
        if time.time() - self.opened_at >= self.reset_s:   # half-open: allow one trial
            self.failures = self.threshold - 1
            return False
        return True

    def ok(self):
        self.failures = 0

    def fail(self):
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = time.time()

    def state(self) -> str:
        return "open" if self.is_open else "closed"


def _mod_available(name: str) -> bool:
    try:
        __import__(name)
        return True
    except ImportError:
        return False


class TTSService:
    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        self.breakers = {"sarvam": CircuitBreaker(), "edge": CircuitBreaker(), "gtts": CircuitBreaker()}
        self.sarvam_key = os.environ.get("SARVAM_API_KEY", "").strip()
        self.sarvam_speaker = os.environ.get("SARVAM_SPEAKER", "abhilash")
        self.sarvam_model = os.environ.get("SARVAM_MODEL", "bulbul:v2")
        self.last_engine = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ #
    def status(self) -> dict:
        n = len({f for d in (CACHE_DIR, OLD_CACHE_DIR) if os.path.isdir(d)
                 for f in os.listdir(d) if f.endswith((".mp3", ".wav"))})
        return {
            "sarvam": {"configured": bool(self.sarvam_key), "breaker": self.breakers["sarvam"].state()},
            "edge_tts": {"installed": _mod_available("edge_tts"), "breaker": self.breakers["edge"].state()},
            "gtts": {"installed": _mod_available("gtts"), "breaker": self.breakers["gtts"].state()},
            "cache_files": n,
            "last_engine": self.last_engine,
        }

    @staticmethod
    def _key(text: str, lang: str) -> str:
        return hashlib.sha1(f"{lang}|{text}".encode("utf-8")).hexdigest()

    def _cache_get(self, key):
        for folder in (CACHE_DIR, OLD_CACHE_DIR):
            for ext, mime in (("mp3", "audio/mpeg"), ("wav", "audio/wav")):
                p = os.path.join(folder, f"{key}.{ext}")
                if os.path.exists(p):
                    with open(p, "rb") as f:
                        return f.read(), mime
        return None

    def _cache_put(self, key, data, mime):
        ext = "wav" if mime == "audio/wav" else "mp3"
        with open(os.path.join(CACHE_DIR, f"{key}.{ext}"), "wb") as f:
            f.write(data)

    # ------------------------------------------------------------------ #
    def synthesize(self, text: str, lang: str = "en", use_cache=True):
        """Return (audio_bytes, mime, engine).  Raises RuntimeError if every engine fails."""
        text = (text or "").strip()
        if not text:
            raise RuntimeError("empty text")
        lang = lang if lang in EDGE_VOICES else "en"
        key = self._key(text, lang)
        if use_cache:
            hit = self._cache_get(key)
            if hit:
                self.last_engine = "cache"
                return hit[0], hit[1], "cache"

        engines = [("sarvam", self._sarvam), ("edge", self._edge), ("gtts", self._gtts)]
        errors = []
        for name, fn in engines:
            br = self.breakers[name]
            if br.is_open:
                continue
            if name == "sarvam" and not self.sarvam_key:
                continue
            try:
                data, mime = fn(text, lang)
                br.ok()
                self._cache_put(key, data, mime)
                self.last_engine = name
                return data, mime, name
            except Exception as exc:  # network down, quota, library missing ...
                br.fail()
                errors.append(f"{name}: {exc.__class__.__name__}: {exc}")
        raise RuntimeError("; ".join(errors) or "no TTS engine available")

    # ---- engines ------------------------------------------------------- #
    def _sarvam(self, text, lang):
        import requests
        r = requests.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": self.sarvam_key, "Content-Type": "application/json"},
            json={"inputs": [text[:500]], "target_language_code": SARVAM_LANG[lang],
                  "speaker": self.sarvam_speaker, "model": self.sarvam_model,
                  "pace": 1.0, "enable_preprocessing": True},
            timeout=6)
        r.raise_for_status()
        audio_b64 = r.json()["audios"][0]
        return base64.b64decode(audio_b64), "audio/wav"

    def _edge(self, text, lang):
        import edge_tts  # noqa: F401  (ImportError -> breaker opens, falls through)

        async def run():
            comm = edge_tts.Communicate(text, EDGE_VOICES[lang], rate="+0%")
            chunks = []
            async for ch in comm.stream():
                if ch["type"] == "audio":
                    chunks.append(ch["data"])
            return b"".join(chunks)

        data = asyncio.run(asyncio.wait_for(run(), timeout=8))
        if not data:
            raise RuntimeError("edge-tts returned no audio")
        return data, "audio/mpeg"

    def _gtts(self, text, lang):
        from io import BytesIO
        from gtts import gTTS
        buf = BytesIO()
        gTTS(text=text, lang=GTTS_LANG[lang]).write_to_fp(buf)
        return buf.getvalue(), "audio/mpeg"


tts_service = TTSService()

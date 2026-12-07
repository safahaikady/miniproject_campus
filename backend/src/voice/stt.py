
"""Offline speech recognition with Vosk (Kaldi)."""

from __future__ import annotations

import io
import json
import os
import threading
import wave

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..","..", "..")
)
MODEL_DIR = os.path.join(ROOT, "data", "vosk_models")


class VoskService:
    def __init__(self):
        self.models = {}
        self.names = {}
        self.error = None
        self._lock = threading.Lock()
        self._load()

    def _load(self):
        try:
            import vosk
        except ImportError:
            self.error = "vosk package not installed"
            return

        vosk.SetLogLevel(-1)

        if not os.path.isdir(MODEL_DIR):
            self.error = "no data/vosk_models folder"
            return

        for name in sorted(os.listdir(MODEL_DIR)):
            path = os.path.join(MODEL_DIR, name)

            if not os.path.isdir(path):
                continue

            if not os.path.isdir(os.path.join(path, "am")):
                continue

            low = name.lower()
            lang = "kn" if "-kn" in low else "hi" if "-hi" in low else "en"

            if lang in self.models:
                continue

            try:
                self.models[lang] = vosk.Model(path)
                self.names[lang] = name
                print(f"[OK] Vosk model loaded: {name} ({lang})")
            except Exception as exc:
                self.error = str(exc)

    @property
    def loaded(self):
        return bool(self.models)

    def status(self):
        return {
            "loaded": self.loaded,
            "models": self.names,
            "error": None if self.loaded else self.error
        }

    def transcribe(self, wav_bytes: bytes, lang: str = "en") -> str:
        if not self.loaded:
            raise RuntimeError(self.error or "Vosk model not loaded")

        import vosk
        from array import array

        model = (
            self.models.get(lang)
            or self.models.get("en")
            or next(iter(self.models.values()))
        )

        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            frames = wf.getnframes()

            print("Audio channels:", channels)
            print("Sample width:", sample_width)
            print("Sample rate:", sample_rate)
            print("Audio duration:", frames / sample_rate)

            if channels != 1 or sample_width != 2:
                raise ValueError("Expected 16-bit mono WAV")

            audio_data = wf.readframes(frames)
            with open("test_recording.wav", "wb") as f:
                f.write(wav_bytes)
            print("Test recording saved!")

            samples = array("h", audio_data)
            peak = max(map(abs, samples), default=0)
            print("Audio peak:", peak)

            rec = vosk.KaldiRecognizer(model, sample_rate)
            rec.AcceptWaveform(audio_data)

            result = json.loads(rec.FinalResult())
            recognized = result.get("text", "").strip()

            print("Vosk recognized:", recognized)

            return recognized


_instance = None


def get_vosk():
    global _instance

    if _instance is None:
        _instance = VoskService()

    return _instance

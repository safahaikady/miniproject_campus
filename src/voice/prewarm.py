"""Pre-generate the audio for every canned answer so the kiosk can speak offline.

    python -m src.voice.prewarm            # run once while the PC is online

It walks every intent x entity x language combination known to the responder and
synthesises each sentence through the dual-engine pipeline, storing the result in
data/audio_cache/.  Re-run it after editing campus data.
"""
import sys
import time

from src.database import db_setup
from src.nlu.responder import Responder
from src.voice.tts import tts_service


def main():
    db = db_setup.ensure()
    items = list(Responder(db).all_speeches())
    print(f"Pre-generating {len(items)} answers ...")
    ok = fail = 0
    for i, (lang, text) in enumerate(items, 1):
        try:
            _, _, engine = tts_service.synthesize(text, lang)
            ok += 1
            print(f"  [{i:3}/{len(items)}] {lang} {engine:6} {text[:60]}")
        except Exception as exc:
            fail += 1
            print(f"  [{i:3}/{len(items)}] {lang} FAILED  {exc}")
            if fail >= 5 and ok == 0:
                print("\nNo TTS engine reachable. Connect to the internet and install:  pip install edge-tts gTTS")
                return 1
        time.sleep(0.05)
    print(f"\nDone: {ok} cached, {fail} failed.  Cache: {tts_service.status()['cache_files']} files")
    return 0 if fail == 0 else 2


if __name__ == "__main__":
    sys.exit(main())

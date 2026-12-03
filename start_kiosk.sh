#!/usr/bin/env bash
# CampusVoice Kiosk launcher for Ubuntu / Linux
cd "$(dirname "$0")"
[ -d venv ] || { python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt; }
. venv/bin/activate
# export SARVAM_API_KEY="your-key-here"     # optional cloud voice
python app.py &
sleep 3
BROWSER=$(command -v google-chrome || command -v chromium-browser || command -v chromium)
exec "$BROWSER" --kiosk --autoplay-policy=no-user-gesture-required --use-fake-ui-for-media-stream \
     --user-data-dir="$PWD/data/chrome_profile" http://localhost:5000

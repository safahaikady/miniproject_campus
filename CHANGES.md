# CampusVoice improvements — what changed and how to run it

## Install (one new package)
    pip install -r backend/requirements.txt      # adds beautifulsoup4 (reads web pages for the crawler)

## Database update (safe, automatic)
The app does this at start-up; or run it yourself from the `backend` folder:
    python src/database/migrate.py
It makes a backup copy of `data/campusvoice.db`, adds tables `college_chunks` and `college_faculty`
(plus `*_archive` tables), adds the AI&ML and AI&DS departments, and loads `backend/knowledge_seed.json`.
Nothing is deleted. Old rows replaced by the crawler are moved to the archive tables.

## Run
    cd backend
    python app.py                                # kiosk on http://localhost:5000
    python -m src.crawler.crawl --dry-run        # crawler: look only (needs internet)
    python -m src.crawler.crawl                  # crawler: update the database
    cd .. && python tests/test_questions.py -v   # answer tests  -> tests/test_report.md
    python tests/evaluate_nlu.py                 # original NLU benchmark (still 100%)

## Files
New: backend/src/crawler/crawl.py, src/database/migrate.py, src/nlu/{understanding,concepts,answers}.py,
     backend/knowledge_seed.json, backend/verified_data.json, tests/test_questions.py, tests/unseen_questions.json
Changed: backend/app.py (uses new modules; same endpoints), src/nlu/college_search.py (rewritten retrieval),
     src/voice/stt.py, src/voice/tts.py, frontend/static/js/app.js, frontend/static/css/style.css

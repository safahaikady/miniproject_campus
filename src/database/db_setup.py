"""
CampusVoice Kiosk - database setup
==================================
Creates and populates  data/campusvoice.db  (SQLite3, normalized campus
knowledge base).

    python src/database/db_setup.py          # (re)create + populate

HOW TO EDIT CAMPUS DATA
-----------------------
All institutional data lives in the constants below (DEPARTMENTS, FEES, INFO,
LOCATIONS, MAP_NODES, MAP_EDGES).  Edit, then re-run this script.

IMPORTANT - VERIFY BEFORE GOING LIVE
------------------------------------
The values marked  # SAMPLE  (fee amounts, timings, HOD names, floor-plan
geometry) are placeholders so that the project runs end-to-end.  Replace them
with the official SMVITM figures, and have the Kannada / Tulu strings reviewed
by native speakers (the synopsis calls this "multilingual linguistic curation").
"""
from __future__ import annotations

import os
import sqlite3
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(ROOT, "data", "campusvoice.db")

# --------------------------------------------------------------------------- #
#  DEPARTMENTS                                                                #
#  hod_name: leave "" until confirmed - the kiosk then answers with the       #
#  HOD cabin location only.                                                   #
# --------------------------------------------------------------------------- #
DEPARTMENTS = [
    # code, programme, name_en, name_kn, name_tu, hod_name
    ("cse", "B.E.", "Computer Science and Engineering",
     "ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ಮತ್ತು ಎಂಜಿನಿಯರಿಂಗ್",
     "ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ಬೊಕ್ಕ ಎಂಜಿನಿಯರಿಂಗ್", ""),
    ("ise", "B.E.", "Information Science and Engineering",
     "ಇನ್ಫರ್ಮೇಶನ್ ಸೈನ್ಸ್ ಮತ್ತು ಎಂಜಿನಿಯರಿಂಗ್",
     "ಇನ್ಫರ್ಮೇಶನ್ ಸೈನ್ಸ್ ಬೊಕ್ಕ ಎಂಜಿನಿಯರಿಂಗ್", ""),
    ("ece", "B.E.", "Electronics and Communication Engineering",
     "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ಮತ್ತು ಕಮ್ಯುನಿಕೇಶನ್ ಎಂಜಿನಿಯರಿಂಗ್",
     "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ಬೊಕ್ಕ ಕಮ್ಯುನಿಕೇಶನ್ ಎಂಜಿನಿಯರಿಂಗ್", ""),
    ("mech", "B.E.", "Mechanical Engineering",
     "ಮೆಕ್ಯಾನಿಕಲ್ ಎಂಜಿನಿಯರಿಂಗ್", "ಮೆಕ್ಯಾನಿಕಲ್ ಎಂಜಿನಿಯರಿಂಗ್", ""),
    ("civil", "B.E.", "Civil Engineering",
     "ಸಿವಿಲ್ ಎಂಜಿನಿಯರಿಂಗ್", "ಸಿವಿಲ್ ಎಂಜಿನಿಯರಿಂಗ್", ""),
    ("mba", "MBA", "Master of Business Administration (MBA)",
     "ಮಾಸ್ಟರ್ ಆಫ್ ಬಿಸಿನೆಸ್ ಅಡ್ಮಿನಿಸ್ಟ್ರೇಶನ್ (ಎಂಬಿಎ)",
     "ಮಾಸ್ಟರ್ ಆಫ್ ಬಿಸಿನೆಸ್ ಅಡ್ಮಿನಿಸ್ಟ್ರೇಶನ್ (ಎಂಬಿಎ)", ""),
]

# --------------------------------------------------------------------------- #
#  FEES   (amounts in INR per year)                       # SAMPLE            #
# --------------------------------------------------------------------------- #
FEES = [
    # key, entity(for "hostel fees"/"MBA fees" lookups), label_en, label_kn, label_tu, amount, note_en
    ("be_cet", "be", "B.E. - CET / Government quota",
     "ಬಿ.ಇ. - ಸಿಇಟಿ / ಸರ್ಕಾರಿ ಕೋಟಾ", "ಬಿ.ಇ. - ಸಿಇಟಿ / ಸರ್ಕಾರಿ ಕೋಟಾ", 65000, "Tuition, per year"),
    ("be_comedk", "be", "B.E. - COMEDK quota",
     "ಬಿ.ಇ. - ಕಾಮೆಡ್-ಕೆ ಕೋಟಾ", "ಬಿ.ಇ. - ಕಾಮೆಡ್-ಕೆ ಕೋಟಾ", 150000, "Tuition, per year"),
    ("be_mgmt", "be", "B.E. - Management quota",
     "ಬಿ.ಇ. - ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ಕೋಟಾ", "ಬಿ.ಇ. - ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ಕೋಟಾ", 250000, "Tuition, per year"),
    ("mba", "mba", "MBA", "ಎಂಬಿಎ", "ಎಂಬಿಎ", 70000, "Tuition, per year"),
    ("hostel", "hostel", "Hostel (room + mess)",
     "ಹಾಸ್ಟೆಲ್ (ಕೊಠಡಿ + ಊಟ)", "ಹಾಸ್ಟೆಲ್ (ಕೊಠಡಿ + ಊಟ)", 80000, "Per year"),
]

# --------------------------------------------------------------------------- #
#  INFO  - static answers.  key -> {lang: text}                               #
#  Facility keys (library, hostel, canteen, sports, parking, auditorium,      #
#  entrance, admin) are shown when the visitor asks about that place.         #
# --------------------------------------------------------------------------- #
INFO = {
    "greeting": {
        "en": "Namaste! I am Mitra, your campus friend. Ask me about admissions, fees, departments, or tell me where you want to go.",
        "kn": "ನಮಸ್ಕಾರ! ನಾನು ಮಿತ್ರ, ನಿಮ್ಮ ಕ್ಯಾಂಪಸ್ ಸ್ನೇಹಿತ. ಪ್ರವೇಶ, ಶುಲ್ಕ, ವಿಭಾಗಗಳ ಬಗ್ಗೆ ಕೇಳಿ, ಅಥವಾ ನೀವು ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು ಎಂದು ಹೇಳಿ.",
        "tu": "ನಮಸ್ಕಾರ! ಎನ್ನ ಪುದರ್ ಮಿತ್ರ. ಪ್ರವೇಶ, ಫೀಸ್, ವಿಭಾಗೊಲೆ ಬಗ್ಗೆ ಕೇಣ್ಲೆ. ಓಲು ಪೋಯೊಡು ಪನ್ಲೆ, ಯಾನ್ ದಾರಿ ತೋಜಾವೆ.",
    },
    "welcome": {   # spoken when a language is chosen on the standby screen
        "en": "Welcome to SMVITM! I am Mitra. Tap the microphone and ask me anything about the campus.",
        "kn": "ಎಸ್‌ಎಂವಿಐಟಿಎಂಗೆ ಸ್ವಾಗತ! ನಾನು ಮಿತ್ರ. ಮೈಕ್ ಒತ್ತಿ ಕ್ಯಾಂಪಸ್ ಬಗ್ಗೆ ಏನು ಬೇಕಾದರೂ ಕೇಳಿ.",
        "tu": "ಎಸ್‌ಎಂವಿಐಟಿಎಂಗ್ ಸ್ವಾಗತ! ಎನ್ನ ಪುದರ್ ಮಿತ್ರ. ಮೈಕ್ ಒತ್ತ್ ದ್ ಕ್ಯಾಂಪಸ್ ಬಗ್ಗೆ ಎಂಚಾಂಡಲಾ ಕೇಣ್ಲೆ.",
    },
    "admissions": {
        "en": "Admissions to the B.E. programmes are through KCET and COMEDK counselling, and the management quota. For MBA, admission is through the PGCET and the college. Please visit the Admission Office in the Administrative Block with your marks cards, rank letter, ID proof and passport photos.",
        "kn": "ಬಿ.ಇ. ಕೋರ್ಸ್‌ಗಳ ಪ್ರವೇಶ ಸಿಇಟಿ ಮತ್ತು ಕಾಮೆಡ್-ಕೆ ಕೌನ್ಸೆಲಿಂಗ್ ಹಾಗೂ ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ಕೋಟಾ ಮೂಲಕ ನಡೆಯುತ್ತದೆ. ಎಂಬಿಎ ಪ್ರವೇಶ ಪಿಜಿಸಿಇಟಿ ಮೂಲಕ. ದಯವಿಟ್ಟು ಅಂಕಪಟ್ಟಿ, ರ‍್ಯಾಂಕ್ ಪತ್ರ, ಗುರುತಿನ ಚೀಟಿ ಮತ್ತು ಫೋಟೋಗಳೊಂದಿಗೆ ಆಡಳಿತ ಕಟ್ಟಡದ ಪ್ರವೇಶ ಕಚೇರಿಗೆ ಭೇಟಿ ನೀಡಿ.",
        "tu": "ಬಿ.ಇ. ಕೋರ್ಸ್‌ಗ್ ಪ್ರವೇಶ ಸಿಇಟಿ, ಕಾಮೆಡ್-ಕೆ ಕೌನ್ಸೆಲಿಂಗ್ ಬೊಕ್ಕ ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ಕೋಟಾದ ಮೂಲಕ ಉಂಡು. ಎಂಬಿಎಗ್ ಪಿಜಿಸಿಇಟಿ. ಅಂಕಪಟ್ಟಿ, ರ‍್ಯಾಂಕ್ ಪತ್ರ, ಗುರುತಿನ ಚೀಟಿ, ಫೋಟೋ ದೀತ್ ಆಡಳಿತ ಕಟ್ಟಡದ ಪ್ರವೇಶ ಕಚೇರಿಗ್ ಬಲ್ಲೆ.",
    },
    "admissions_docs": {
        "en": "10th and 12th marks cards|CET / COMEDK rank letter|Transfer and conduct certificate|Caste / income certificate (if applicable)|Aadhaar or ID proof|Passport size photographs",
        "kn": "10 ಮತ್ತು 12ನೇ ತರಗತಿ ಅಂಕಪಟ್ಟಿ|ಸಿಇಟಿ / ಕಾಮೆಡ್-ಕೆ ರ‍್ಯಾಂಕ್ ಪತ್ರ|ವರ್ಗಾವಣೆ ಮತ್ತು ನಡತೆ ಪ್ರಮಾಣಪತ್ರ|ಜಾತಿ / ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ (ಅನ್ವಯಿಸಿದರೆ)|ಆಧಾರ್ ಅಥವಾ ಗುರುತಿನ ಚೀಟಿ|ಪಾಸ್‌ಪೋರ್ಟ್ ಗಾತ್ರದ ಫೋಟೋಗಳು",
        "tu": "10, 12ನೇ ತರಗತಿ ಅಂಕಪಟ್ಟಿ|ಸಿಇಟಿ / ಕಾಮೆಡ್-ಕೆ ರ‍್ಯಾಂಕ್ ಪತ್ರ|ವರ್ಗಾವಣೆ, ನಡತೆ ಪ್ರಮಾಣಪತ್ರ|ಜಾತಿ / ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ (ಬೇಕಾದಾಗ)|ಆಧಾರ್ ಅತ್ತಂಡ ಗುರುತಿನ ಚೀಟಿ|ಪಾಸ್‌ಪೋರ್ಟ್ ಸೈಜ್ ಫೋಟೋ",
    },
    "timings": {                                                         # SAMPLE
        "en": "The college is open from 9:00 AM to 4:30 PM, Monday to Saturday. The office and admission counter work from 9:30 AM to 4:00 PM.",
        "kn": "ಕಾಲೇಜು ಸೋಮವಾರದಿಂದ ಶನಿವಾರದವರೆಗೆ ಬೆಳಿಗ್ಗೆ 9 ರಿಂದ ಸಂಜೆ 4.30 ರವರೆಗೆ ತೆರೆದಿರುತ್ತದೆ. ಕಚೇರಿ ಮತ್ತು ಪ್ರವೇಶ ಕೌಂಟರ್ ಬೆಳಿಗ್ಗೆ 9.30 ರಿಂದ ಸಂಜೆ 4 ರವರೆಗೆ.",
        "tu": "ಕಾಲೇಜು ಸೋಮವಾರದ್ ಶನಿವಾರದ ಮಟ್ಟ ಬೈಲ್ಲೆ 9ರ್ ಡ್ದ್ ಸಂಜೆ 4.30ರ ಮಟ್ಟ ತೆರೆದ್ ಉಪ್ಪುಂಡು. ಕಚೇರಿ, ಪ್ರವೇಶ ಕೌಂಟರ್ ಬೈಲ್ಲೆ 9.30ರ್ ಡ್ದ್ ಸಂಜೆ 4ರ ಮಟ್ಟ.",
    },
    "placements": {
        "en": "The Training and Placement Cell connects students with recruiters through campus drives, aptitude training and internships. It is located in the Administrative Block.",
        "kn": "ತರಬೇತಿ ಮತ್ತು ಉದ್ಯೋಗ ಕೋಶವು ಕ್ಯಾಂಪಸ್ ಡ್ರೈವ್, ಆಪ್ಟಿಟ್ಯೂಡ್ ತರಬೇತಿ ಮತ್ತು ಇಂಟರ್ನ್‌ಶಿಪ್ ಮೂಲಕ ವಿದ್ಯಾರ್ಥಿಗಳನ್ನು ಕಂಪನಿಗಳೊಂದಿಗೆ ಜೋಡಿಸುತ್ತದೆ. ಇದು ಆಡಳಿತ ಕಟ್ಟಡದಲ್ಲಿದೆ.",
        "tu": "ತರಬೇತಿ ಬೊಕ್ಕ ಉದ್ಯೋಗ ಕೋಶ ಕ್ಯಾಂಪಸ್ ಡ್ರೈವ್, ಆಪ್ಟಿಟ್ಯೂಡ್ ತರಬೇತಿ, ಇಂಟರ್ನ್‌ಶಿಪ್ ಮೂಲಕ ವಿದ್ಯಾರ್ಥಿಲೆನ್ ಕಂಪನಿಲೆ ಒಟ್ಟು ಸೇರ್ಪಾವುಂಡು. ಅಯ್ಯೆ ಆಡಳಿತ ಕಟ್ಟಡೊಡು ಉಂಡು.",
    },
    "scholarship": {
        "en": "Scholarships such as the State Government and SC/ST/OBC post-matric schemes are available for eligible students. Please meet the Accounts Section in the Administrative Block with your income and caste certificates.",
        "kn": "ಅರ್ಹ ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ರಾಜ್ಯ ಸರ್ಕಾರ ಮತ್ತು ಎಸ್‌ಸಿ/ಎಸ್‌ಟಿ/ಒಬಿಸಿ ವಿದ್ಯಾರ್ಥಿವೇತನ ಲಭ್ಯವಿದೆ. ಆದಾಯ ಮತ್ತು ಜಾತಿ ಪ್ರಮಾಣಪತ್ರದೊಂದಿಗೆ ಆಡಳಿತ ಕಟ್ಟಡದ ಲೆಕ್ಕ ವಿಭಾಗವನ್ನು ಭೇಟಿ ಮಾಡಿ.",
        "tu": "ಅರ್ಹ ವಿದ್ಯಾರ್ಥಿಲೆಗ್ ರಾಜ್ಯ ಸರ್ಕಾರ, ಎಸ್‌ಸಿ/ಎಸ್‌ಟಿ/ಒಬಿಸಿ ವಿದ್ಯಾರ್ಥಿವೇತನ ಉಂಡು. ಆದಾಯ, ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ ದೀತ್ ಆಡಳಿತ ಕಟ್ಟಡದ ಲೆಕ್ಕ ವಿಭಾಗೊಗು ಪೋಲೆ.",
    },
    "contact": {
        "en": "You can reach the college office at the reception of the Administrative Block. The staff there will be happy to help you.",
        "kn": "ಆಡಳಿತ ಕಟ್ಟಡದ ಸ್ವಾಗತ ಕಚೇರಿಯಲ್ಲಿ ಕಾಲೇಜು ಕಚೇರಿಯನ್ನು ಸಂಪರ್ಕಿಸಬಹುದು. ಅಲ್ಲಿನ ಸಿಬ್ಬಂದಿ ನಿಮಗೆ ಸಹಾಯ ಮಾಡುತ್ತಾರೆ.",
        "tu": "ಆಡಳಿತ ಕಟ್ಟಡದ ಸ್ವಾಗತ ಕಚೇರಿಡ್ ಕಾಲೇಜು ಕಚೇರಿನ್ ಸಂಪರ್ಕ ಮಲ್ಪುಲೆ. ಅಲ್ಪುಲ್ಲ ಸಿಬ್ಬಂದಿ ಸಹಾಯ ಮಲ್ಪುವೆರ್.",
    },
    "transport": {
        "en": "College buses and public buses stop near the main entrance. For bus routes and passes, please ask at the Administrative Block office.",
        "kn": "ಕಾಲೇಜು ಬಸ್ ಮತ್ತು ಸಾರ್ವಜನಿಕ ಬಸ್‌ಗಳು ಮುಖ್ಯ ದ್ವಾರದ ಬಳಿ ನಿಲ್ಲುತ್ತವೆ. ಬಸ್ ಮಾರ್ಗ ಮತ್ತು ಪಾಸ್ ಬಗ್ಗೆ ಆಡಳಿತ ಕಟ್ಟಡದ ಕಚೇರಿಯಲ್ಲಿ ವಿಚಾರಿಸಿ.",
        "tu": "ಕಾಲೇಜು ಬಸ್, ಸಾರ್ವಜನಿಕ ಬಸ್ ಮುಖ್ಯ ಬಾಗಿಲ್‌ದ ಹತ್ತರ ನಿಲ್ಪುಂಡು. ಬಸ್ ಮಾರ್ಗ, ಪಾಸ್ ಬಗ್ಗೆ ಆಡಳಿತ ಕಟ್ಟಡದ ಕಚೇರಿಟ್ ಕೇಣ್ಲೆ.",
    },
    "about_college": {
        "en": "Shri Madhwa Vadiraja Institute of Technology and Management, SMVITM, is an engineering and management college at Vishwothama Nagar, Bantakal, Udupi.",
        "kn": "ಶ್ರೀ ಮಧ್ವ ವಾದಿರಾಜ ಇನ್‌ಸ್ಟಿಟ್ಯೂಟ್ ಆಫ್ ಟೆಕ್ನಾಲಜಿ ಆ್ಯಂಡ್ ಮ್ಯಾನೇಜ್ಮೆಂಟ್, ಎಸ್‌ಎಂವಿಐಟಿಎಂ, ಉಡುಪಿಯ ಬಂಟಕಲ್ಲಿನ ವಿಶ್ವೋತ್ತಮ ನಗರದಲ್ಲಿರುವ ಎಂಜಿನಿಯರಿಂಗ್ ಮತ್ತು ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ಕಾಲೇಜು.",
        "tu": "ಶ್ರೀ ಮಧ್ವ ವಾದಿರಾಜ ಇನ್‌ಸ್ಟಿಟ್ಯೂಟ್ ಆಫ್ ಟೆಕ್ನಾಲಜಿ ಆ್ಯಂಡ್ ಮ್ಯಾನೇಜ್ಮೆಂಟ್, ಎಸ್‌ಎಂವಿಐಟಿಎಂ, ಉಡುಪಿದ ಬಂಟಕಲ್ಲುಡು ವಿಶ್ವೋತ್ತಮ ನಗರೊಡು ಉಪ್ಪುನ ಎಂಜಿನಿಯರಿಂಗ್, ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ಕಾಲೇಜು.",
    },
    "about_mitra": {
        "en": "I am Mitra, which means friend. I am a voice assistant who lives at the college entrance. I work completely on this computer, so I can help even without the internet.",
        "kn": "ನಾನು ಮಿತ್ರ, ಅಂದರೆ ಸ್ನೇಹಿತ. ಕಾಲೇಜಿನ ಪ್ರವೇಶದಲ್ಲಿರುವ ಧ್ವನಿ ಸಹಾಯಕ. ನಾನು ಈ ಕಂಪ್ಯೂಟರ್‌ನಲ್ಲೇ ಕೆಲಸ ಮಾಡುತ್ತೇನೆ, ಹಾಗಾಗಿ ಇಂಟರ್ನೆಟ್ ಇಲ್ಲದಿದ್ದರೂ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.",
        "tu": "ಯಾನ್ ಮಿತ್ರ, ಪಂಡ ದೋಸ್ತಿ. ಕಾಲೇಜುದ ಬಾಗಿಲ್‌ಡ್ ಉಪ್ಪುನ ಧ್ವನಿ ಸಹಾಯಕ. ಯಾನ್ ಈ ಕಂಪ್ಯೂಟರ್‌ಡೇ ಕೆಲಸ ಮಲ್ಪುವೆ, ಇಂಟರ್ನೆಟ್ ಇಜ್ಜಿಂಡಲಾ ಸಹಾಯ ಮಲ್ಪುವೆ.",
    },
    "thanks": {
        "en": "You are most welcome! Ask me anything else, or have a wonderful day at SMVITM.",
        "kn": "ಸ್ವಾಗತ! ಇನ್ನೇನಾದರೂ ಕೇಳಬೇಕಿದ್ದರೆ ಕೇಳಿ. ಎಸ್‌ಎಂವಿಐಟಿಎಂನಲ್ಲಿ ನಿಮ್ಮ ದಿನ ಚೆನ್ನಾಗಿರಲಿ.",
        "tu": "ಸ್ವಾಗತ! ಇಂದೆತ್ತ್ ಕೇಣೊಡಾಂಡ ಕೇಣ್ಲೆ. ಎಸ್‌ಎಂವಿಐಟಿಎಂಡ್ ನಿಕ್ಕ್ ಒಳ್ಳೆ ದಿನ ಆವರ್ಂಡ.",
    },
    "bye": {
        "en": "Goodbye! Mitra will be right here whenever you need help.",
        "kn": "ಹೋಗಿ ಬನ್ನಿ! ಸಹಾಯ ಬೇಕಾದಾಗ ಮಿತ್ರ ಇಲ್ಲೇ ಇರುತ್ತಾನೆ.",
        "tu": "ಬರ್ಪೆ! ಸಹಾಯ ಬೋಡಾದಾಗ ಮಿತ್ರ ಇಲ್ಲೆ ಉಪ್ಪುವೆ.",
    },
    "help": {
        "en": "You can ask me things like: What are the fees? Where is the library? Who is the HOD of Computer Science? Or tap any card below.",
        "kn": "ನೀವು ಹೀಗೆ ಕೇಳಬಹುದು: ಶುಲ್ಕ ಎಷ್ಟು? ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ? ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ಎಚ್ಒಡಿ ಯಾರು? ಅಥವಾ ಕೆಳಗಿನ ಯಾವುದೇ ಕಾರ್ಡ್ ಒತ್ತಿ.",
        "tu": "ನೀವು ಈ ರೀತಿ ಕೇಳಬಹುದು: ಫೀಸ್ ಎತ್ತ್? ಗ್ರಂಥಾಲಯ ಓಲು ಉಂಡು? ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ಎಚ್ಒಡಿ ಏರ್? ಅತ್ತಂಡ ತಿರ್ತ್‌ದ ಕಾರ್ಡ್ ಒತ್ತ್ಲೆ.",
    },
    "fallback": {
        "en": "Sorry, I did not catch that. Please try asking about admissions, fees, departments, a HOD, or a place on the campus.",
        "kn": "ಕ್ಷಮಿಸಿ, ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಪ್ರವೇಶ, ಶುಲ್ಕ, ವಿಭಾಗ, ಎಚ್ಒಡಿ ಅಥವಾ ಕ್ಯಾಂಪಸ್‌ನ ಸ್ಥಳದ ಬಗ್ಗೆ ಕೇಳಿ.",
        "tu": "ಕ್ಷಮಿಸಿ, ಎನಕ್ ಅರ್ಥ ಆಜಿಜಿ. ಪ್ರವೇಶ, ಫೀಸ್, ವಿಭಾಗ, ಎಚ್ಒಡಿ ಅತ್ತಂಡ ಕ್ಯಾಂಪಸ್ ಜಾಗೆದ ಬಗ್ಗೆ ಕೇಣ್ಲೆ.",
    },
    # ---- facilities (shown when the entity is asked about) ----
    "library": {
        "en": "The Central Library has a large collection of textbooks, reference books, journals and a digital reading section. It is open on working days during college hours.",
        "kn": "ಕೇಂದ್ರ ಗ್ರಂಥಾಲಯದಲ್ಲಿ ಪಠ್ಯಪುಸ್ತಕ, ಉಲ್ಲೇಖ ಪುಸ್ತಕ, ನಿಯತಕಾಲಿಕೆ ಮತ್ತು ಡಿಜಿಟಲ್ ಓದುವ ವಿಭಾಗವಿದೆ. ಕೆಲಸದ ದಿನಗಳಲ್ಲಿ ಕಾಲೇಜು ಅವಧಿಯಲ್ಲಿ ತೆರೆದಿರುತ್ತದೆ.",
        "tu": "ಕೇಂದ್ರ ಗ್ರಂಥಾಲಯೊಡು ಪಠ್ಯಪುಸ್ತಕ, ಉಲ್ಲೇಖ ಪುಸ್ತಕ, ನಿಯತಕಾಲಿಕೆ, ಡಿಜಿಟಲ್ ಓದುನ ವಿಭಾಗ ಉಂಡು. ಕೆಲಸದ ದಿನೊಲೆಡ್ ಕಾಲೇಜು ಅವಧಿಟ್ ತೆರೆದ್ ಉಪ್ಪುಂಡು.",
    },
    "hostel": {
        "en": "Separate hostels for boys and girls are available on campus with rooms, a mess, Wi-Fi and 24 hour security. Hostel admission is handled by the college office.",
        "kn": "ಕ್ಯಾಂಪಸ್‌ನಲ್ಲಿ ಹುಡುಗರು ಮತ್ತು ಹುಡುಗಿಯರಿಗೆ ಪ್ರತ್ಯೇಕ ಹಾಸ್ಟೆಲ್ ಇದೆ; ಕೊಠಡಿ, ಊಟದ ಮನೆ, ವೈ-ಫೈ ಮತ್ತು 24 ಗಂಟೆ ಭದ್ರತೆ ಇದೆ. ಹಾಸ್ಟೆಲ್ ಪ್ರವೇಶವನ್ನು ಕಾಲೇಜು ಕಚೇರಿ ನೋಡಿಕೊಳ್ಳುತ್ತದೆ.",
        "tu": "ಕ್ಯಾಂಪಸ್‌ಡ್ ಗಂಡು ಮಕ್ಕಲೆಗ್, ಪೊಣ್ಣು ಮಕ್ಕಲೆಗ್ ಬೇರೆ ಬೇರೆ ಹಾಸ್ಟೆಲ್ ಉಂಡು; ಕೊಠಡಿ, ಊಟ, ವೈ-ಫೈ, 24 ಗಂಟೆ ಭದ್ರತೆ ಉಂಡು. ಹಾಸ್ಟೆಲ್ ಪ್ರವೇಶ ಕಾಲೇಜು ಕಚೇರಿಟ್ ಉಂಡು.",
    },
    "canteen": {
        "en": "The canteen serves breakfast, lunch, snacks and tea for students, staff and visitors during college hours.",
        "kn": "ಕ್ಯಾಂಟೀನ್‌ನಲ್ಲಿ ಕಾಲೇಜು ಅವಧಿಯಲ್ಲಿ ವಿದ್ಯಾರ್ಥಿಗಳು, ಸಿಬ್ಬಂದಿ ಮತ್ತು ಸಂದರ್ಶಕರಿಗೆ ಉಪಾಹಾರ, ಊಟ, ತಿಂಡಿ ಮತ್ತು ಚಹಾ ಸಿಗುತ್ತದೆ.",
        "tu": "ಕ್ಯಾಂಟೀನ್‌ಡ್ ಕಾಲೇಜು ಅವಧಿಟ್ ವಿದ್ಯಾರ್ಥಿಲೆಗ್, ಸಿಬ್ಬಂದಿಗ್, ಅತಿಥಿಲೆಗ್ ಉಪಾಹಾರ, ಊಟ, ತಿಂಡಿ, ಚಾ ಸಿಕ್ಕುಂಡು.",
    },
    "sports": {
        "en": "The sports ground has facilities for cricket, football, volleyball and athletics. Students can use it after class hours.",
        "kn": "ಕ್ರೀಡಾಂಗಣದಲ್ಲಿ ಕ್ರಿಕೆಟ್, ಫುಟ್ಬಾಲ್, ವಾಲಿಬಾಲ್ ಮತ್ತು ಅಥ್ಲೆಟಿಕ್ಸ್ ಸೌಲಭ್ಯವಿದೆ. ತರಗತಿ ನಂತರ ವಿದ್ಯಾರ್ಥಿಗಳು ಬಳಸಬಹುದು.",
        "tu": "ಕ್ರೀಡಾಂಗಣೊಡು ಕ್ರಿಕೆಟ್, ಫುಟ್ಬಾಲ್, ವಾಲಿಬಾಲ್, ಅಥ್ಲೆಟಿಕ್ಸ್ ಸೌಲಭ್ಯ ಉಂಡು. ತರಗತಿ ಬೊಕ್ಕ ವಿದ್ಯಾರ್ಥಿಲು ಬಳಸೊಲಿ.",
    },
    "parking": {
        "en": "Visitor parking for cars and two-wheelers is available near the main entrance.",
        "kn": "ಮುಖ್ಯ ದ್ವಾರದ ಬಳಿ ಕಾರು ಮತ್ತು ದ್ವಿಚಕ್ರ ವಾಹನಗಳಿಗೆ ಸಂದರ್ಶಕರ ನಿಲುಗಡೆ ಇದೆ.",
        "tu": "ಮುಖ್ಯ ಬಾಗಿಲ್‌ದ ಹತ್ತರ ಕಾರ್, ಬೈಕ್‌ಗ್ ಅತಿಥಿಲೆ ಪಾರ್ಕಿಂಗ್ ಉಂಡು.",
    },
    "auditorium": {
        "en": "The auditorium hosts seminars, cultural programmes, orientation sessions and convocation events.",
        "kn": "ಸಭಾಂಗಣದಲ್ಲಿ ವಿಚಾರ ಸಂಕಿರಣ, ಸಾಂಸ್ಕೃತಿಕ ಕಾರ್ಯಕ್ರಮ, ಓರಿಯಂಟೇಶನ್ ಮತ್ತು ಘಟಿಕೋತ್ಸವ ನಡೆಯುತ್ತವೆ.",
        "tu": "ಸಭಾಂಗಣೊಡು ವಿಚಾರ ಸಂಕಿರಣ, ಸಾಂಸ್ಕೃತಿಕ ಕಾರ್ಯಕ್ರಮ, ಓರಿಯಂಟೇಶನ್, ಘಟಿಕೋತ್ಸವ ನಡಪುಂಡು.",
    },
    "entrance": {
        "en": "You are here, at the main entrance. The security desk and visitor registration are at the gate.",
        "kn": "ನೀವು ಈಗ ಮುಖ್ಯ ದ್ವಾರದಲ್ಲಿದ್ದೀರಿ. ಭದ್ರತಾ ಮೇಜು ಮತ್ತು ಸಂದರ್ಶಕರ ನೋಂದಣಿ ದ್ವಾರದಲ್ಲಿದೆ.",
        "tu": "ಈರ್ ಇತ್ತೆ ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡ್ ಉಲ್ಲರ್. ಭದ್ರತಾ ಮೇಜ್, ಸಂದರ್ಶಕರ ನೋಂದಣಿ ಬಾಗಿಲ್‌ಡ್ ಉಂಡು.",
    },
    "admin": {
        "en": "The Administrative Block houses the Principal's office, Admission Office, Accounts Section, and the Training and Placement Cell.",
        "kn": "ಆಡಳಿತ ಕಟ್ಟಡದಲ್ಲಿ ಪ್ರಾಂಶುಪಾಲರ ಕಚೇರಿ, ಪ್ರವೇಶ ಕಚೇರಿ, ಲೆಕ್ಕ ವಿಭಾಗ ಮತ್ತು ತರಬೇತಿ ಹಾಗೂ ಉದ್ಯೋಗ ಕೋಶ ಇವೆ.",
        "tu": "ಆಡಳಿತ ಕಟ್ಟಡೊಡು ಪ್ರಾಂಶುಪಾಲೆರ್ ಕಚೇರಿ, ಪ್ರವೇಶ ಕಚೇರಿ, ಲೆಕ್ಕ ವಿಭಾಗ, ತರಬೇತಿ ಬೊಕ್ಕ ಉದ್ಯೋಗ ಕೋಶ ಉಂಡು.",
    },
}

# --------------------------------------------------------------------------- #
#  LOCATIONS  - schematic SVG floor plan (viewBox 0 0 1000 620)  # SAMPLE     #
#  Replace x/y/w/h with coordinates traced from the real SMVITM blueprint.    #
#  door_node must exist in MAP_NODES.                                         #
# --------------------------------------------------------------------------- #
LOCATIONS = [
    # id, kind, name_en, name_kn, name_tu, x, y, w, h, door_node, where_en, where_kn, where_tu
    ("entrance", "gate", "Main Entrance", "ಮುಖ್ಯ ದ್ವಾರ", "ಮುಖ್ಯ ಬಾಗಿಲ್",
     440, 560, 120, 40, "E",
     "right here at the main gate", "ಇಲ್ಲೇ ಮುಖ್ಯ ದ್ವಾರದಲ್ಲಿದೆ", "ಇಂಚೆನೆ ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡ್ ಉಂಡು"),
    ("admin", "admin", "Administrative Block", "ಆಡಳಿತ ಕಟ್ಟಡ", "ಆಡಳಿತ ಕಟ್ಟಡ",
     420, 50, 160, 120, "d_admin",
     "straight ahead from the main gate, at the end of the main avenue",
     "ಮುಖ್ಯ ದ್ವಾರದಿಂದ ನೇರವಾಗಿ, ಮುಖ್ಯ ರಸ್ತೆಯ ಕೊನೆಯಲ್ಲಿದೆ",
     "ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡ್ದ್ ನೇರೊ, ಮುಖ್ಯ ರಸ್ತೆದ ಕೊನೆಟ್ ಉಂಡು"),
    ("cse", "academic", "CSE Block", "ಸಿಎಸ್ಇ ಬ್ಲಾಕ್", "ಸಿಎಸ್ಇ ಬ್ಲಾಕ್",
     60, 60, 170, 110, "d_cse",
     "in the first row of academic blocks, on the far left beyond the Administrative Block",
     "ಶೈಕ್ಷಣಿಕ ಕಟ್ಟಡಗಳ ಮೊದಲ ಸಾಲಿನಲ್ಲಿ, ಎಡ ತುದಿಯಲ್ಲಿದೆ",
     "ಶೈಕ್ಷಣಿಕ ಕಟ್ಟಡೊಲೆ ಮದಲ್ನೆ ಸಾಲ್‌ಡ್, ಎಡ ತುದಿಟ್ ಉಂಡು"),
    ("ise", "academic", "ISE Block", "ಐಎಸ್ಇ ಬ್ಲಾಕ್", "ಐಎಸ್ಇ ಬ್ಲಾಕ್",
     245, 60, 150, 110, "d_ise",
     "next to the Administrative Block, on its left side",
     "ಆಡಳಿತ ಕಟ್ಟಡದ ಪಕ್ಕದಲ್ಲಿ, ಎಡಭಾಗದಲ್ಲಿದೆ",
     "ಆಡಳಿತ ಕಟ್ಟಡದ ಪಕ್ಕೊಡು, ಎಡ ಭಾಗೊಡು ಉಂಡು"),
    ("ece", "academic", "ECE Block", "ಇಸಿಇ ಬ್ಲಾಕ್", "ಇಸಿಇ ಬ್ಲಾಕ್",
     605, 60, 150, 110, "d_ece",
     "next to the Administrative Block, on its right side",
     "ಆಡಳಿತ ಕಟ್ಟಡದ ಪಕ್ಕದಲ್ಲಿ, ಬಲಭಾಗದಲ್ಲಿದೆ",
     "ಆಡಳಿತ ಕಟ್ಟಡದ ಪಕ್ಕೊಡು, ಬಲ ಭಾಗೊಡು ಉಂಡು"),
    ("mech", "academic", "Mechanical Block", "ಮೆಕ್ಯಾನಿಕಲ್ ಬ್ಲಾಕ್", "ಮೆಕ್ಯಾನಿಕಲ್ ಬ್ಲಾಕ್",
     770, 60, 170, 110, "d_mech",
     "on the far right of the first row of academic blocks",
     "ಶೈಕ್ಷಣಿಕ ಕಟ್ಟಡಗಳ ಮೊದಲ ಸಾಲಿನ ಬಲ ತುದಿಯಲ್ಲಿದೆ",
     "ಶೈಕ್ಷಣಿಕ ಕಟ್ಟಡೊಲೆ ಮದಲ್ನೆ ಸಾಲ್‌ದ ಬಲ ತುದಿಟ್ ಉಂಡು"),
    ("civil", "academic", "Civil Block", "ಸಿವಿಲ್ ಬ್ಲಾಕ್", "ಸಿವಿಲ್ ಬ್ಲಾಕ್",
     60, 235, 150, 110, "d_civil",
     "in the second row on the left, just before the library",
     "ಎರಡನೇ ಸಾಲಿನಲ್ಲಿ ಎಡಭಾಗದಲ್ಲಿ, ಗ್ರಂಥಾಲಯದ ಮೊದಲು ಇದೆ",
     "ರಡ್ಡನೆ ಸಾಲ್‌ಡ್ ಎಡಭಾಗೊಡು, ಗ್ರಂಥಾಲಯದ ಮದಲ್ ಉಂಡು"),
    ("library", "facility", "Central Library", "ಕೇಂದ್ರ ಗ್ರಂಥಾಲಯ", "ಕೇಂದ್ರ ಗ್ರಂಥಾಲಯ",
     225, 235, 180, 110, "d_library",
     "on your left, just after the first crossing from the main gate",
     "ಮುಖ್ಯ ದ್ವಾರದಿಂದ ಮೊದಲ ಛೇದನದ ನಂತರ ನಿಮ್ಮ ಎಡಭಾಗದಲ್ಲಿದೆ",
     "ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡ್ದ್ ಮದಲ್ನೆ ಛೇದನದ ಬೊಕ್ಕ ಎಡ ಭಾಗೊಡು ಉಂಡು"),
    ("mba", "academic", "MBA Block", "ಎಂಬಿಎ ಬ್ಲಾಕ್", "ಎಂಬಿಎ ಬ್ಲಾಕ್",
     595, 235, 150, 110, "d_mba",
     "on your right, in the second row, opposite the library",
     "ಎರಡನೇ ಸಾಲಿನಲ್ಲಿ ಬಲಭಾಗದಲ್ಲಿ, ಗ್ರಂಥಾಲಯದ ಎದುರು ಇದೆ",
     "ರಡ್ಡನೆ ಸಾಲ್‌ಡ್ ಬಲಭಾಗೊಡು, ಗ್ರಂಥಾಲಯದ ಎದುರು ಉಂಡು"),
    ("auditorium", "facility", "Auditorium", "ಸಭಾಂಗಣ", "ಸಭಾಂಗಣ",
     760, 235, 180, 110, "d_aud",
     "on the right side, behind the MBA block",
     "ಬಲಭಾಗದಲ್ಲಿ, ಎಂಬಿಎ ಬ್ಲಾಕ್‌ನ ಹಿಂದೆ ಇದೆ",
     "ಬಲಭಾಗೊಡು, ಎಂಬಿಎ ಬ್ಲಾಕ್‌ದ ಬೊಕ್ಕೊಡು ಉಂಡು"),
    ("sports", "sports", "Sports Ground", "ಕ್ರೀಡಾಂಗಣ", "ಕ್ರೀಡಾಂಗಣ",
     60, 420, 190, 130, "d_sports",
     "on the left side of the campus, near the entrance",
     "ಕ್ಯಾಂಪಸ್‌ನ ಎಡಭಾಗದಲ್ಲಿ, ದ್ವಾರದ ಹತ್ತಿರ ಇದೆ",
     "ಕ್ಯಾಂಪಸ್‌ದ ಎಡಭಾಗೊಡು, ಬಾಗಿಲ್‌ದ ಹತ್ತರ ಉಂಡು"),
    ("canteen", "facility", "Canteen", "ಕ್ಯಾಂಟೀನ್", "ಕ್ಯಾಂಟೀನ್",
     270, 425, 150, 95, "d_canteen",
     "on your left, a short walk from the main gate",
     "ಮುಖ್ಯ ದ್ವಾರದಿಂದ ಸ್ವಲ್ಪ ದೂರದಲ್ಲಿ ನಿಮ್ಮ ಎಡಭಾಗದಲ್ಲಿದೆ",
     "ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡ್ದ್ ಒಂಜಿ ಕಮ್ಮಿ ದೂರೊಡು ಎಡಭಾಗೊಡು ಉಂಡು"),
    ("parking", "facility", "Visitor Parking", "ಸಂದರ್ಶಕರ ನಿಲುಗಡೆ", "ಪಾರ್ಕಿಂಗ್",
     590, 425, 160, 95, "d_parking",
     "on your right, near the main gate",
     "ಮುಖ್ಯ ದ್ವಾರದ ಬಳಿ ನಿಮ್ಮ ಬಲಭಾಗದಲ್ಲಿದೆ",
     "ಮುಖ್ಯ ಬಾಗಿಲ್‌ದ ಹತ್ತರ ಬಲಭಾಗೊಡು ಉಂಡು"),
    ("hostel", "residence", "Hostels", "ಹಾಸ್ಟೆಲ್", "ಹಾಸ್ಟೆಲ್",
     785, 420, 155, 130, "d_hostel",
     "at the far right of the campus, behind the parking area",
     "ಕ್ಯಾಂಪಸ್‌ನ ಬಲ ತುದಿಯಲ್ಲಿ, ಪಾರ್ಕಿಂಗ್ ಹಿಂದೆ ಇದೆ",
     "ಕ್ಯಾಂಪಸ್‌ದ ಬಲ ತುದಿಟ್, ಪಾರ್ಕಿಂಗ್‌ದ ಬೊಕ್ಕೊಡು ಉಂಡು"),
]

# Walkway graph used for route finding (same coordinate system as the map).
MAP_NODES = [
    ("E", 500, 585),
    ("j_low", 500, 380), ("j_up", 500, 200),
    # lower walkway (y=380)
    ("w_civil", 100, 380), ("w_sports", 180, 380), ("w_lib", 290, 380), ("w_canteen", 370, 380),
    ("w_mba", 640, 380), ("w_parking", 720, 380), ("w_aud", 830, 380), ("w_hostel", 900, 380),
    # upper walkway (y=200)
    ("u_cse", 140, 200), ("u_ise", 310, 200), ("u_ece", 690, 200), ("u_mech", 860, 200),
    # doors
    ("d_admin", 500, 170), ("d_cse", 140, 170), ("d_ise", 310, 170), ("d_ece", 690, 170), ("d_mech", 860, 170),
    ("d_civil", 100, 345), ("d_library", 290, 345), ("d_mba", 640, 345), ("d_aud", 830, 345),
    ("d_sports", 180, 420), ("d_canteen", 370, 425), ("d_parking", 720, 425), ("d_hostel", 900, 420),
]
MAP_EDGES = [
    ("E", "j_low"), ("j_low", "j_up"), ("j_up", "d_admin"),
    ("w_civil", "w_sports"), ("w_sports", "w_lib"), ("w_lib", "w_canteen"), ("w_canteen", "j_low"),
    ("j_low", "w_mba"), ("w_mba", "w_parking"), ("w_parking", "w_aud"), ("w_aud", "w_hostel"),
    ("u_cse", "u_ise"), ("u_ise", "j_up"), ("j_up", "u_ece"), ("u_ece", "u_mech"),
    ("u_cse", "d_cse"), ("u_ise", "d_ise"), ("u_ece", "d_ece"), ("u_mech", "d_mech"),
    ("w_civil", "d_civil"), ("w_lib", "d_library"), ("w_mba", "d_mba"), ("w_aud", "d_aud"),
    ("w_sports", "d_sports"), ("w_canteen", "d_canteen"), ("w_parking", "d_parking"), ("w_hostel", "d_hostel"),
]

SCHEMA = """
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS departments;  DROP TABLE IF EXISTS fees;      DROP TABLE IF EXISTS info;
DROP TABLE IF EXISTS locations;    DROP TABLE IF EXISTS map_nodes; DROP TABLE IF EXISTS map_edges;

CREATE TABLE map_nodes (id TEXT PRIMARY KEY, x REAL NOT NULL, y REAL NOT NULL);
CREATE TABLE map_edges (a TEXT NOT NULL REFERENCES map_nodes(id), b TEXT NOT NULL REFERENCES map_nodes(id),
                        PRIMARY KEY (a, b));
CREATE TABLE locations (
    id TEXT PRIMARY KEY, kind TEXT NOT NULL,
    name_en TEXT NOT NULL, name_kn TEXT NOT NULL, name_tu TEXT NOT NULL,
    x REAL, y REAL, w REAL, h REAL,
    door_node TEXT REFERENCES map_nodes(id),
    where_en TEXT, where_kn TEXT, where_tu TEXT);
CREATE TABLE departments (
    code TEXT PRIMARY KEY, programme TEXT NOT NULL,
    name_en TEXT NOT NULL, name_kn TEXT NOT NULL, name_tu TEXT NOT NULL,
    hod_name TEXT DEFAULT '',
    location_id TEXT REFERENCES locations(id));
CREATE TABLE fees (
    key TEXT PRIMARY KEY, entity TEXT NOT NULL,
    label_en TEXT, label_kn TEXT, label_tu TEXT,
    amount INTEGER NOT NULL, note_en TEXT);
CREATE TABLE info (key TEXT NOT NULL, lang TEXT NOT NULL, text TEXT NOT NULL, PRIMARY KEY (key, lang));

-- Runtime tables are kept across re-runs (never dropped)
CREATE TABLE IF NOT EXISTS query_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
    text TEXT, lang TEXT, intent TEXT, entity TEXT,
    confidence REAL, latency_ms REAL, source TEXT);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
    query_id INTEGER, rating INTEGER);
"""


def build(db_path: str = DB_PATH, verbose: bool = True) -> str:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.executemany("INSERT INTO map_nodes VALUES (?,?,?)", MAP_NODES)
        con.executemany("INSERT INTO map_edges VALUES (?,?)", MAP_EDGES)
        con.executemany("INSERT INTO locations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", LOCATIONS)
        con.executemany(
            "INSERT INTO departments (code, programme, name_en, name_kn, name_tu, hod_name, location_id) "
            "VALUES (?,?,?,?,?,?,?)",
            [(c, p, en, kn, tu, hod, c) for (c, p, en, kn, tu, hod) in DEPARTMENTS])
        con.executemany("INSERT INTO fees VALUES (?,?,?,?,?,?,?)", FEES)
        con.executemany("INSERT INTO info VALUES (?,?,?)",
                        [(k, lang, txt) for k, langs in INFO.items() for lang, txt in langs.items()])
        con.commit()
        if verbose:
            n = lambda t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"[OK] Database ready: {db_path}")
            print(f"     {n('departments')} departments, {n('locations')} locations, "
                  f"{n('fees')} fee rows, {n('info')} info strings, "
                  f"{n('map_nodes')} map nodes / {n('map_edges')} edges")
    finally:
        con.close()
    return db_path


def ensure(db_path: str = DB_PATH) -> str:
    """Create the database on first run."""
    if not os.path.exists(db_path):
        build(db_path)
    return db_path


if __name__ == "__main__":
    build()
    sys.exit(0)

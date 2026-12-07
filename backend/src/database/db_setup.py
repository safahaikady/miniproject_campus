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

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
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
     "ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ ಬೊಕ್ಕ ಎಂಜಿನಿಯರಿಂಗ್", "Dr. Sadananda L"),


    ("ece", "B.E.", "Electronics and Communication Engineering",
     "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ಮತ್ತು ಕಮ್ಯುನಿಕೇಶನ್ ಎಂಜಿನಿಯರಿಂಗ್",
     "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ಬೊಕ್ಕ ಕಮ್ಯುನಿಕೇಶನ್ ಎಂಜಿನಿಯರಿಂಗ್", "Dr. Arun Upadhyaya"),

    ("mech", "B.E.", "Mechanical Engineering",
     "ಮೆಕ್ಯಾನಿಕಲ್ ಎಂಜಿನಿಯರಿಂಗ್",
     "ಮೆಕ್ಯಾನಿಕಲ್ ಎಂಜಿನಿಯರಿಂಗ್", "Mr. Aditya Kudva S (In-charge HOD)"),

    ("civil", "B.E.", "Civil Engineering",
     "ಸಿವಿಲ್ ಎಂಜಿನಿಯರಿಂಗ್",
     "ಸಿವಿಲ್ ಎಂಜಿನಿಯರಿಂಗ್", ""),

    ("mba", "MBA", "Master of Business Administration (MBA)",
     "ಮಾಸ್ಟರ್ ಆಫ್ ಬಿಸಿನೆಸ್ ಅಡ್ಮಿನಿಸ್ಟ್ರೇಶನ್ (ಎಂಬಿಎ)",
     "ಮಾಸ್ಟರ್ ಆಫ್ ಬಿಸಿನೆಸ್ ಅಡ್ಮಿನಿಸ್ಟ್ರೇಶನ್ (ಎಂಬಿಎ)", "Dr. Mahesh Vanjeri"),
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
    # id, kind, name_en, name_kn, name_tu, x, y, w, h,
    # door_node, where_en, where_kn, where_tu

    ("entrance", "gate", "Main Entrance", "ಮುಖ್ಯ ದ್ವಾರ", "ಮುಖ್ಯ ಬಾಗಿಲ್",
     440, 565, 120, 35, "E",
     "at the main entrance of the campus",
     "ಕ್ಯಾಂಪಸ್‌ನ ಮುಖ್ಯ ದ್ವಾರದಲ್ಲಿ",
     "ಕ್ಯಾಂಪಸ್‌ದ ಮುಖ್ಯ ಬಾಗಿಲ್‌ಡ್"),

    ("admin", "admin", "A - Admin Block", "ಆಡಳಿತ ಕಟ್ಟಡ", "ಆಡಳಿತ ಕಟ್ಟಡ",
     380, 220, 240, 130, "d_admin",
     "The ground floor has the Principal, Vice-Principal, Dean offices, seminar hall and meeting rooms. The first floor has first-year CSE, AI and ML, and AI and DS classrooms. The second floor has the CSE department and HOD office. The third floor has the AI and ML department and HOD office. The basement has the AI and DS department.",
     "ನೆಲ ಮಹಡಿಯಲ್ಲಿ ಪ್ರಾಂಶುಪಾಲರು, ಉಪಪ್ರಾಂಶುಪಾಲರು, ಡೀನ್ ಕಚೇರಿಗಳು, ಸೆಮಿನಾರ್ ಹಾಲ್ ಮತ್ತು ಸಭಾ ಕೊಠಡಿಗಳಿವೆ.",
     "ನೆಲ ಮಹಡಿಡ್ ಪ್ರಾಂಶುಪಾಲೆರ್, ಉಪ ಪ್ರಾಂಶುಪಾಲೆರ್, ಡೀನ್ ಕಚೇರಿ, ಸೆಮಿನಾರ್ ಹಾಲ್ ಬೊಕ್ಕ ಸಭಾ ಕೊಠಡಿಲು ಉಂಡು."),

    ("ece", "academic", "E - ECE Building", "ಇಸಿಇ ಕಟ್ಟಡ", "ಇಸಿಇ ಕಟ್ಟಡ",
     100, 250, 160, 110, "d_ece",
     "in the Electronics and Communication Engineering building",
     "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ಮತ್ತು ಕಮ್ಯುನಿಕೇಶನ್ ಎಂಜಿನಿಯರಿಂಗ್ ಕಟ್ಟಡದಲ್ಲಿ",
     "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ ಬೊಕ್ಕ ಕಮ್ಯುನಿಕೇಶನ್ ಎಂಜಿನಿಯರಿಂಗ್ ಕಟ್ಟಡೊಡು"),

    ("mech", "academic", "M - Mechanical Building", "ಮೆಕ್ಯಾನಿಕಲ್ ಕಟ್ಟಡ", "ಮೆಕ್ಯಾನಿಕಲ್ ಕಟ್ಟಡ",
     280, 65, 160, 100, "d_mech",
     "in the Mechanical Engineering building",
     "ಮೆಕ್ಯಾನಿಕಲ್ ಎಂಜಿನಿಯರಿಂಗ್ ಕಟ್ಟಡದಲ್ಲಿ",
     "ಮೆಕ್ಯಾನಿಕಲ್ ಎಂಜಿನಿಯರಿಂಗ್ ಕಟ್ಟಡೊಡು"),

    ("nursing", "academic", "N - Nirmaya Nursing", "ನಿರ್ಮಯ ನರ್ಸಿಂಗ್", "ನಿರ್ಮಯ ನರ್ಸಿಂಗ್",
     490, 55, 160, 100, "d_nursing",
     "in the Nirmaya Nursing building",
     "ನಿರ್ಮಯ ನರ್ಸಿಂಗ್ ಕಟ್ಟಡದಲ್ಲಿ",
     "ನಿರ್ಮಯ ನರ್ಸಿಂಗ್ ಕಟ್ಟಡೊಡು"),

    ("labs", "facility", "L - Labs and Workshop", "ಪ್ರಯೋಗಾಲಯ ಮತ್ತು ಕಾರ್ಯಾಗಾರ", "ಲ್ಯಾಬ್ ಬೊಕ್ಕ ವರ್ಕ್‌ಶಾಪ್",
     710, 100, 180, 110, "d_labs",
     "in the laboratories and workshop building",
     "ಪ್ರಯೋಗಾಲಯ ಮತ್ತು ಕಾರ್ಯಾಗಾರ ಕಟ್ಟಡದಲ್ಲಿ",
     "ಲ್ಯಾಬ್ ಬೊಕ್ಕ ವರ್ಕ್‌ಶಾಪ್ ಕಟ್ಟಡೊಡು"),

    ("library", "facility", "L&M - Library and MBA Block", "ಗ್ರಂಥಾಲಯ ಮತ್ತು ಎಂಬಿಎ ಕಟ್ಟಡ", "ಲೈಬ್ರರಿ ಬೊಕ್ಕ ಎಂಬಿಎ ಕಟ್ಟಡ",
     700, 260, 230, 130, "d_library",
     "The ground floor contains the library. The basement contains the MBA block.",
     "ನೆಲ ಮಹಡಿಯಲ್ಲಿ ಗ್ರಂಥಾಲಯ ಮತ್ತು ನೆಲಮಾಳಿಗೆಯಲ್ಲಿ ಎಂಬಿಎ ವಿಭಾಗವಿದೆ.",
     "ನೆಲ ಮಹಡಿಡ್ ಲೈಬ್ರರಿ ಬೊಕ್ಕ ನೆಲಮಾಳಿಗೆಡ್ ಎಂಬಿಎ ವಿಭಾಗ ಉಂಡು."),

    ("canteen", "facility", "C - Canteen", "ಕ್ಯಾಂಟೀನ್", "ಕ್ಯಾಂಟೀನ್",
     750, 450, 150, 85, "d_canteen",
     "in the campus canteen",
     "ಕ್ಯಾಂಪಸ್ ಕ್ಯಾಂಟೀನ್‌ನಲ್ಲಿ",
     "ಕ್ಯಾಂಪಸ್ ಕ್ಯಾಂಟೀನ್‌ಡ್"),

    ("temple", "facility", "T - Temple", "ದೇವಸ್ಥಾನ", "ದೇವಸ್ಥಾನ",
     320, 455, 100, 75, "d_temple",
     "near the campus temple",
     "ಕ್ಯಾಂಪಸ್ ದೇವಸ್ಥಾನದ ಬಳಿ",
     "ಕ್ಯಾಂಪಸ್ ದೇವಸ್ಥಾನದ ಹತ್ತರ"),
]

# Walkway graph used for route finding (same coordinate system as the map).

MAP_NODES = [
    # Main entrance and central walkway
    ("E", 500, 585),
    ("j_gate", 500, 500),
    ("j_center", 500, 390),

    # Building entrance nodes
    ("d_admin", 500, 350),
    ("w_ece", 180, 390),
    ("d_ece", 180, 310),

    ("w_mech", 360, 200),
    ("d_mech", 360, 165),

    ("w_nursing", 570, 190),
    ("d_nursing", 570, 155),

    ("w_labs", 790, 220),
    ("d_labs", 790, 210),

    ("w_library", 790, 410),
    ("d_library", 790, 390),

    ("w_canteen", 820, 500),
    ("d_canteen", 820, 475),

    ("w_temple", 370, 500),
    ("d_temple", 370, 490),
]

MAP_EDGES = [
    # Entrance to central campus
    ("E", "j_gate"),
    ("j_gate", "j_center"),
    ("j_center", "d_admin"),

    # ECE building
    ("j_center", "w_ece"),
    ("w_ece", "d_ece"),

    # Mechanical building
    ("j_center", "w_mech"),
    ("w_mech", "d_mech"),

    # Nirmaya Nursing
    ("j_center", "w_nursing"),
    ("w_nursing", "d_nursing"),

    # Labs and Workshop
    ("j_center", "w_labs"),
    ("w_labs", "d_labs"),

    # Library and MBA
    ("j_center", "w_library"),
    ("w_library", "d_library"),

    # Canteen
    ("j_gate", "w_canteen"),
    ("w_canteen", "d_canteen"),

    # Temple
    ("j_gate", "w_temple"),
    ("w_temple", "d_temple"),
]


SCHEMA = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS departments;
DROP TABLE IF EXISTS fees;
DROP TABLE IF EXISTS info;
DROP TABLE IF EXISTS map_edges;
DROP TABLE IF EXISTS locations;
DROP TABLE IF EXISTS map_nodes;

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
        con.executemany(
            "INSERT INTO locations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            LOCATIONS
        )

        building_map = {
            "cse": "admin",
            "ise": "admin",
            "ece": "ece",
            "mech": "mech",
            "civil": "admin",
            "mba": "library",
        }

        con.executemany(
            "INSERT INTO departments (code, programme, name_en, name_kn, name_tu, hod_name, location_id) "
            "VALUES (?,?,?,?,?,?,?)",
            [
                (c, p, en, kn, tu, hod, building_map.get(c, "admin"))
                for (c, p, en, kn, tu, hod) in DEPARTMENTS
            ]
        )

        con.executemany("INSERT INTO fees VALUES (?,?,?,?,?,?,?)", FEES)

        con.executemany(
            "INSERT INTO info VALUES (?,?,?)",
            [(k, lang, txt) for k, langs in INFO.items() for lang, txt in langs.items()]
        )

        con.commit()

        if verbose:
            n = lambda t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"[OK] Database ready: {db_path}")
            print(
                f"     {n('departments')} departments, {n('locations')} locations, "
                f"{n('fees')} fee rows, {n('info')} info strings, "
                f"{n('map_nodes')} map nodes / {n('map_edges')} edges"
            )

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

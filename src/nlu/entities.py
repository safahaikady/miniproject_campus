"""Entity aliases (English / Kannada / Tulu / common romanised Kannada).

Each key is a location id from the database.  The department codes
(cse, ise, ece, mech, civil, mba) are *also* location ids, so one entity can be
used both as "a department" and as "a place on the map".

Add an alias by appending to the list - no other change is needed.
"""

ENTITIES = {
    "cse": ["cse", "c s e", "computer science", "computer engineering", "computers", "computer department",
            "ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್", "ಕಂಪ್ಯೂಟರ್", "ಸಿಎಸ್ಇ", "ಸಿ ಎಸ್ ಇ", "ಸಿಎಸ್‌ಇ", "ಸಿ.ಎಸ್.ಇ"],
    "ise": ["ise", "i s e", "information science", "information technology", "is department",
            "ಇನ್ಫರ್ಮೇಶನ್ ಸೈನ್ಸ್", "ಇನ್ಫರ್ಮೇಶನ್", "ಮಾಹಿತಿ ವಿಜ್ಞಾನ", "ಐಎಸ್ಇ", "ಐ ಎಸ್ ಇ", "ಐಎಸ್‌ಇ"],
    "ece": ["ece", "e c e", "electronics", "communication engineering", "electronics and communication",
            "ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್", "ಕಮ್ಯುನಿಕೇಶನ್", "ಇಸಿಇ", "ಇ ಸಿ ಇ", "ಇಸಿಇ"],
    "mech": ["mech", "mechanical", "mechanics", "me department",
             "ಮೆಕ್ಯಾನಿಕಲ್", "ಮೆಕಾನಿಕಲ್", "ಯಂತ್ರ ವಿಭಾಗ"],
    "civil": ["civil", "civil engineering", "ಸಿವಿಲ್"],
    "mba": ["mba", "m b a", "management studies", "business administration", "management department",
            "ಎಂಬಿಎ", "ಎಂ ಬಿ ಎ", "ಮ್ಯಾನೇಜ್ಮೆಂಟ್ ವಿಭಾಗ", "ಬಿಸಿನೆಸ್ ಅಡ್ಮಿನಿಸ್ಟ್ರೇಶನ್"],
    "library": ["library", "libary", "librery", "books", "reading room", "lybrary",
                "ಗ್ರಂಥಾಲಯ", "ಲೈಬ್ರರಿ", "ಪುಸ್ತಕಾಲಯ", "ಲೈಬ್ರೆರಿ", "granthalaya"],
    "auditorium": ["auditorium", "audi", "seminar hall", "main hall", "convention hall", "auditoriam",
                   "ಸಭಾಂಗಣ", "ಆಡಿಟೋರಿಯಂ", "ಸೆಮಿನಾರ್ ಹಾಲ್", "ಸಭಾ ಭವನ"],
    "canteen": ["canteen", "cafeteria", "food court", "tea shop", "snacks", "lunch", "breakfast", "cantin",
                "ಕ್ಯಾಂಟೀನ್", "ಕ್ಯಾಂಟಿನ್", "ಊಟ", "ತಿಂಡಿ", "ಉಪಾಹಾರ", "ಕಾಫಿ", "ಚಹಾ"],
    "hostel": ["hostel", "hostels", "accommodation", "dormitory", "pg stay", "mess", "hostal",
               "ಹಾಸ್ಟೆಲ್", "ವಸತಿ ನಿಲಯ", "ವಸತಿ", "ಹಾಸ್ಟೆಲ್‌", "ಹಾಸ್ಟೆಲು"],
    "sports": ["sports ground", "playground", "play ground", "cricket ground", "sports", "ground",
               "ಕ್ರೀಡಾಂಗಣ", "ಆಟದ ಮೈದಾನ", "ಮೈದಾನ", "ಕ್ರೀಡಾ", "ಸ್ಪೋರ್ಟ್ಸ್"],
    "parking": ["parking", "park my car", "park my bike", "vehicle parking", "car park", "parkin",
                "ಪಾರ್ಕಿಂಗ್", "ವಾಹನ ನಿಲುಗಡೆ", "ವಾಹನ ನಿಲ್ದಾಣ"],
    "entrance": ["main gate", "main entrance", "entrance", "gate", "front gate", "exit",
                 "ಪ್ರವೇಶ ದ್ವಾರ", "ಮುಖ್ಯ ದ್ವಾರ", "ದ್ವಾರ", "ಗೇಟ್", "ಮುಖ್ಯ ಬಾಗಿಲ್", "ಬಾಗಿಲ್"],
    "admin": ["administrative block", "admin block", "administration", "admin", "principal", "principal office",
              "principal's office", "admission office", "admissions office", "accounts", "accounts section",
              "accounts office", "fee counter", "placement cell", "training and placement", "tpo", "office",
              "reception", "main office",
              "ಆಡಳಿತ ಕಟ್ಟಡ", "ಆಡಳಿತ", "ಪ್ರಾಂಶುಪಾಲ", "ಪ್ರಿನ್ಸಿಪಾಲ್", "ಪ್ರವೇಶ ಕಚೇರಿ", "ಕಚೇರಿ", "ಆಫೀಸ್",
              "ಲೆಕ್ಕ ವಿಭಾಗ", "ಅಕೌಂಟ್ಸ್", "ಪ್ಲೇಸ್‌ಮೆಂಟ್ ಸೆಲ್", "ಪ್ಲೇಸ್ಮೆಂಟ್ ಸೆಲ್", "ಸ್ವಾಗತ ಕಚೇರಿ"],
}

# Entities that are academic departments (used for HOD / department answers)
DEPARTMENT_IDS = ["cse", "ise", "ece", "mech", "civil", "mba"]

# Entities that carry their own static "about" paragraph in the info table
FACILITY_IDS = ["library", "hostel", "canteen", "sports", "parking", "auditorium", "entrance", "admin"]

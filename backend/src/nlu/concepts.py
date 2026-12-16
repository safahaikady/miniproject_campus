"""Vocabulary of MEANINGS, not of questions.

Each concept lists words that point to one idea.  A new way of asking
usually works without any change; add a word here only when visitors use a
word the kiosk has never seen.

Latin words match whole words (plural "s" is handled).  Kannada / Tulu
entries match the START of a word, so endings like -ಗಳು still match.
"""

CONCEPTS = {
    "hostel": """hostel accommodation stay staying lodging lodge reside residence residential room rooms
        dormitory dorm boarding mess warden hostal ಹಾಸ್ಟೆಲ್ ವಸತಿ ಉಳಿಯ ಉಳಿದುಕೊ ಇರಲು ತಂಗ ಕುಲ್ಲ ಉಂತೆರೆ ಉಂತ್ಯೆರೆ""",
    "courses": """course branch programme program study studies studying stream degree academic specialization
        specialisation subject curriculum learn ಕೋರ್ಸ್ ಬ್ರಾಂಚ್ ಶಾಖೆ ಓದ ಓದು ಕಲಿಯ ಕಲಿ ಕಲ್ಪ ಅಧ್ಯಯನ""",
    "departments": """department dept ವಿಭಾಗ ಡಿಪಾರ್ಟ್ಮೆಂಟ್""",
    "admissions": """admission admissions admit enroll enrol enrollment apply application join joining seat seats
        kcet cet comedk get_into counselling counseling quota lateral dcet documents ಪ್ರವೇಶ ಅಡ್ಮಿಷನ್ ಅಡ್ಮிಷನ್ ದಾಖಲಾತಿ ಸೇರ
        ಸೀಟ ಅರ್ಜಿ ಸಿಇಟಿ ಕಾಮೆಡ್ ಕೌನ್ಸೆಲಿಂಗ್ pravesha serbeku""",
    "eligibility": """eligibility eligible qualification qualify marks percentage pcm criteria ಮಾರ್ಕ್ಸ್ requirement ಅರ್ಹತೆ ಅಂಕ""",
    "fees": """fee fees tuition cost charge charges price payment pay amount expensive ಶುಲ್ಕ ಫೀಸ ಖರ್ಚು ಪಾವತಿ ಹಣ ಪಣ shulka""",
    "scholarship": """scholarship scholarships stipend bursary financial money_help concession waiver ವಿದ್ಯಾರ್ಥಿವೇತನ ಸ್ಕಾಲರ್ ವಿನಾಯಿತಿ ಧನಸಹಾಯ""",
    "placements": """placement placements placed job jobs recruit recruiter recruiters recruitment company companies
        career package salary ಬೇಲೆ internship hiring hire ಉದ್ಯೋಗ ಕೆಲಸ_ಸಿಗ ನೌಕರಿ ಪ್ಲೇಸ್ ಕಂಪನಿ ಕಂಪೆನಿ ಇಂಟರ್ನ್ ಸಂಬಳ""",
    "transport": """bus buses transport transportation commute travel route routes pickup ಬಸ್ ಸಾರಿಗೆ""",
    "library": """library libraries book books borrow reading ಗ್ರಂಥಾಲಯ ಲೈಬ್ರರಿ ಲೈಬ್ರೆರಿ ಪುಸ್ತಕ granthalaya""",
    "labs": """lab labs laboratory laboratories workshop practical practicals ಪ್ರಯೋಗಾಲಯ ಲ್ಯಾಬ್""",
    "canteen": """canteen cafeteria food eat eating lunch breakfast snacks tea coffee ಕ್ಯಾಂಟೀನ್ ಕ್ಯಾಂಟಿನ್ ಊಟ ತಿಂಡಿ ಉಪಾಹಾರ ಆಹಾರ""",
    "sports": """sport sports game games playground ground gym ಗ್ರೌಂಡ್ cricket football basketball volleyball athletics
        ಕ್ರೀಡೆ ಕ್ರೀಡಾ ಆಟ ಮೈದಾನ ಜಿಮ್ ಸ್ಪೋರ್ಟ್ಸ್ ಗೊಬ್ಬು""",
    "wifi": """wifi wi_fi internet network ವೈಫೈ ವೈ_ಫೈ ಇಂಟರ್ನೆಟ್""",
    "medical": """medical doctor ಡಾಕ್ಟರ್ ಹುಷಾರಿಲ್ಲ health clinic first_aid sick ವೈದ್ಯ ಆರೋಗ್ಯ ಚಿಕಿತ್ಸೆ""",
    "atm": """atm ಎಟಿಎಂ""",
    "stationery": """stationery photocopy xerox ಜೆರಾಕ್ಸ್ ಸ್ಟೇಷನರಿ""",
    "facilities": """facility facilities amenity amenities infrastructure ಸೌಲಭ್ಯ ವ್ಯವಸ್ಥೆ""",
    "contact": """contact phone telephone mobile number email mail mail_id call helpline enquiry inquiry whatsapp
        ಸಂಪರ್ಕ ಫೋನ್ ದೂರವಾಣಿ ಇಮೇಲ್ ನಂಬರ್ ಮೊಬೈಲ್""",
    "address": """address postal railway_station location located situated directions ವಿಳಾಸ""",
    "about": """about history started trust established founded ಶುರು affiliated affiliation accreditation accredited naac nba
        vtu aicte overview ಬಗ್ಗೆ ಇತಿಹಾಸ ಸ್ಥಾಪನೆ""",
    "timings": """timing timings time hours open opens close closes schedule ಸಮಯ ಗಂಟೆ ತೆರೆ""",
    "hod": """hod incharge head_of h_o_d chief in_charge leads heads ಎಚ್ಒಡಿ ಹೆಚ್ಒಡಿ ಎಚ್_ಒಡಿ ಹೆಚ್_ಓ_ಡಿ ಎಚ್_ಒ_ಡಿ ಮುಖ್ಯಸ್ಥ""",
    "faculty": """faculty faculties teacher teachers teaching professor professors lecturer lecturers ಟೀಚರ್ ಮಾಸ್ಟ್ರ್ staff teaches
        ಅಧ್ಯಾಪಕ ಶಿಕ್ಷಕ ಉಪನ್ಯಾಸಕ ಪ್ರಾಧ್ಯಾಪಕ ಫ್ಯಾಕಲ್ಟಿ""",
    "principal": """principal ಪ್ರಾಂಶುಪಾಲ ಪ್ರಿನ್ಸಿಪಾಲ""",
    "where": """where wheres reach way navigate take_me show_me go_to ಎಲ್ಲಿ ಎಲ್ಲಿದೆ ದಾರಿ ಓಲು ಹೋಗ ಪೋಪ ಪೋಯೊ ellide elli""",
    "who": """who whom name ಯಾರು ಏರ್ yaaru""",
}

# Words that carry no topic.  They are ignored when judging whether the kiosk
# understood a question.
FILLER = set("""a an the is are am was were be been being do does did can could would should will shall may might
must i me my we us our you your he she it its they them their this that these those there here what which when
why how much many any some all of in on at to for from with by and or but if then than as so about into near
please kindly tell say give show explain know want need wish like looking look get got have has had is there
available availability provide provided provides offer offered offers offering option options choose chosen
college campus institute institution smvitm smvit sode mitra hello hey sir madam ma am ok okay also more
details detail information info regarding related list types type kind kinds got your our own one ones new
student students child son daughter parent boys girls boy girl ladies gents first second year years give me
let lets interested thinking planning after puc 12th pu currently exactly really very good best nearest
inside outside around side whole full some anyone someone something anything everything per annum semester
engineering be b e m tech course's place places area not no yes whats what's hows i'm im dont don't
process procedure procedures steps step started whats cell office officer member members section block total number count mind thing things stuff brief pls plz u r even category sc st obc govt government id sending runs reach from
ಇದೆ ಇದೆಯಾ ಇವೆ ಉಂಡು ಉಂಡಾ ಯಾವ ಯಾವುದು ಏನು ಎಷ್ಟು ಬೇಕು ನನಗೆ ನಿಮ್ಮ ಕಾಲೇಜು ಕಾಲೇಜಿನ ಕಾಲೇಜಿನಲ್ಲಿ ಕ್ಯಾಂಪಸ್ ಹೇಳಿ
ತಿಳಿಸಿ ಪನ್ಲೆ ಎಂಚ ಎತ್ತ್ ದಾದ ಓವು ಆ ಈ ಮತ್ತು ಬಗ್ಗೆ""".split())

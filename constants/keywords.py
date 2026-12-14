from telethon.tl.types import PeerChat

# Group IDs to monitor (refreshed 2026-12-04 from data/groups.csv: the OFM / hiring-related groups).
PRIVATE_GROUP_ID = PeerChat(4760383950)   # "test group": where the bot reports who it texted
PUBLIC_GROUP_ID = -1002579059359

# Groups we READ and react to.
GROUPS = [
    PRIVATE_GROUP_ID,
    # Original watch list
    -1002011497032,  # OFM BunnyFap | Jobs
    -1001987285014,  # OFM - Jobs, Hiring, VAs
    -1001854701169,  # OFM HIRE VA's X PRINCE FORTUNATUS
    -1001891392293,  # OFM Jobs, Hiring, VAs
    -1001952636329,  # CreatorGrow.io OF Jobs
    -1001971671774,  # Chatters Venture OF
    # Added 2026-12-04
    -1002501290895,  # OFM Pros - OFM Hiring, VAs & Jobs
    -1002231735325,  # Jobs, VAs, Chatters, Hiring - CHIC OFM
    -1001800559124,  # OFM Reddit Network
    -1002196111979,  # OFM Cult | Dmitry
    -1002249261450,  # CHIC OFM
    -1003619984050,  # OFM HYBRID
    -1002020462782,  # TDM Business (OFM)
    -1001771856368,  # OFM Empire
    -1003587779414,  # TRAFFIC HYBRID
    -1001502613135,  # Creator Growth (Free OFM Group)
    -1003076681026,  # Ghost OFM Chatroom
    -1002692063641,  # Max Growth Hub
    -1001876588302,  # OFM MOGULS JOBS & HIRES
]

# Groups we POST our pitch into every 24h. Deliberately NOT the same as GROUPS: posting into
# 18 new groups at once is a quick way to get banned. Add groups here one at a time, after
# checking each group's rules.
BROADCAST_GROUPS = [
    PRIVATE_GROUP_ID,
    -1002011497032, -1001987285014, -1001854701169, -1001891392293, -1001952636329, -1001971671774,
]

# --- Classifier vocabulary -------------------------------------------------
# Each entry is a regex fragment, matched case-insensitively on word boundaries
# (see classifier/keyword_classifier.py). Weight 2 = strong signal, 1 = weak.

EMPLOYER_PATTERNS = {
    2: [
        r"we(?:'|’)?re hiring", r"we are hiring", r"now hiring", r"hiring now",
        r"urgently hiring", r"immediate hire", r"we are looking for", r"we(?:'|’)?re looking for",
        r"looking for (?:a|an|someone|experienced|reliable)", r"we need (?:a|an|someone)", r"need (?:a|an)",
        r"join our team", r"join us", r"work with us", r"job opening", r"open position",
        r"positions? available", r"vacancy", r"recruiting", r"apply now", r"to apply",
        r"dm to apply", r"send (?:your )?(?:cv|resume|résumé)", r"submit (?:an )?application",
        r"fill out this form", r"what we offer", r"responsibilities", r"requirements",
        r"salary", r"compensation", r"\$\s?\d+(?:[.,]\d+)?\s?(?:/|per )\s?(?:hr|hour|month|week)",
        r"must have", r"shift available",
    ],
    1: [
        r"seeking", r"opportunity", r"commission", r"required", r"currently need someone",
        r"work opportunity",
    ],
}

FREELANCER_PATTERNS = {
    2: [
        r"hire me", r"available for hire", r"looking for work", r"seeking (?:a )?job",
        r"need a job", r"job seeker", r"open to (?:work|opportunities)", r"ready to work",
        r"i(?:'|’)?m available", r"i am available", r"i can work", r"i can start",
        r"my portfolio", r"portfolio", r"proof of work", r"my rate", r"i offer", r"i specialize in",
        r"i(?:'|’)?m (?:an? )?(?:experienced|skilled|expert)", r"i have \d+\+? years",
        r"my skills", r"my services", r"let me help", r"dm me", r"i(?:'|’)?m experienced in",
        r"i have experience", r"can start immediately",
    ],
    1: [
        r"freelancer", r"willing to learn", r"open for collaboration", r"i(?:'|’)?m a",
        r"i(?:'|’)?m from", r"services",
    ],
}

# Topics the owner never wants to answer. A single hit makes the message 'barred'.
# (Original list had upper-case entries like "IOS"/"PH"/"DA" that could never match
# the lower-cased text, and plain substrings such as "lead" matching "leader".)
BARRED_PATTERNS = [
    r"sent a dm", r"hack(?:s|ers?|ed)?", r"unbans?", r"can(?:'|’)?t send message", r"can(?:'|’)?t dm",
    r"automat(?:e|es|ion)", r"buying", r"limited spots?", r"limited space", r"needs traffic",
    r"banned", r"removal", r"spanish", r"french", r"danish", r"swap", r"recovery",
    r"chatters?", r"filipino", r"philippines", r"ph",
    r"threads?", r"instagram", r"ig", r"dating", r"tinder", r"grindr", r"bumble", r"da",
    # Non-English chatter / model-recruiting ads (the English list above missed these).
    r"чаттер\w*", r"секстер\w*", r"поиск\w* моделей", r"набор агентов", r"агент\w* по поиску",
    r"оператор\w* (?:чата|стрим\w*)", r"chatteu[rs]\w*",
    # Region-locked posts (owner: the Spanish shift-based marketing ad should not pass).
    r"espa[ñn]ol\w*", r"peninsular", r"vacante",
]

# Owner takes jailbroken-phone account jobs (2026-12-14). A post that asks for a jailbroken phone is
# therefore not barred just for naming the apps the phone is used for; every other barred word still applies.
# iPhone / iOS count too (owner: "those are the platform the jailbroken devices will be on").
JAILBREAK_PATTERNS = [r"jail[- ]?br(?:eak|oken)\w*", r"jailbreak[ée]\w*", r"jb", r"iphones?", r"ios"]
ALLOWED_WITH_JAILBREAK = [r"threads?", r"instagram", r"ig"]

# Soft negatives: each hit subtracts 1 from the employer score instead of blocking outright.
SOFT_NEGATIVE_PATTERNS = [r"do not", r"don(?:'|’)?t", r"welcome", r"leads?", r"broken"]

GROUP_MESSAGE_INTERVAL = 3600  # Time between full rounds (e.g., 1 hour)
PER_GROUP_DELAY = 10

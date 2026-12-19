"""Read what a job post ADVERTISES: kind of work, gear, hours, pay, limits. Regex only, so it is
repeatable and free; it misses things said in unusual words, and "not stated" means just that."""
import re

I = re.IGNORECASE


def _r(p):
    return re.compile(p, I)


HIRING = _r(r"hiring|we(?:'|’)?re looking|we are looking|looking for|we need|i need|need(?:ed)?\b|wanted|recruit|recrut|"
            r"vacanc|open(?:ing)? (?:role|position)|join (?:our|the|my)|apply|требу|ищем|ищу|набор|cherch|se busca|buscamos")
SELF_AD = _r(r"\b(?:i am a|i(?:'|’)?m a|im a|my name is|hire me|hire a va|looking for (?:a )?(?:job|work|agency|new role|opportunit|client)|"
             r"i(?:'|’)?m looking for|i am looking for (?:a )?(?:job|work)|i(?:'|’)?ve been|i have been|i can work|i offer|"
             r"available for (?:work|hire)|your next va|dm if you(?:'|’)?re hiring|dm if you are hiring)\b|ищу работу")

# first match wins
CATEGORIES = [
    ("Chatter (paid chatting)", r"chatter|chatting|chatteur|чаттер|sexting|live chat operator|chat operator|message fans"),
    ("Model / streamer / webcam", r"webcam|streamer|content creator needed|looking for (?:female )?models?\b|модел[ьи]\b|стрим"),
    ("Recruiter / team manager", r"recruiter|team (?:lead|manager|leader)|manager(?: wanted| needed)?\b.{0,30}team|hr manager|va manager"),
    ("Reddit VA / account farming", r"reddit|karma"),
    ("Threads / Instagram / X / TikTok VA", r"threads?\b|instagram|\binsta\b|\big\b|twitter|\bx va\b|tik ?tok|reels|facebook va|social media"),
    ("Traffic / marketing", r"traffic|marketer|marketing|promot|affiliate|\bleads?\b|dating app|tinder|bumble"),
    ("Video / design / content", r"video|editor|editing|designer|design|thumbnail|clips?\b|ugc"),
    ("Developer / tech", r"developer|programmer|engineer|python|\bbot\b.{0,20}(?:build|develop)|website"),
    ("Sales / support / calls", r"sales|closer|call(?:er|s| center)|customer (?:support|service)|telemarket|appointment setter"),
    ("General VA / admin / data", r"virtual assistant|\bva\b|assistant|data entry|admin|typing|listing"),
]
CATEGORIES = [(n, _r(p)) for n, p in CATEGORIES]

GEAR = {
    "laptop_or_pc": r"laptop|\bpc\b|computer|desktop|ноутбук|компьютер|ordinateur",
    "macbook": r"mac ?book|\bimac\b|mac ?os",
    "iphone": r"iphone|\bios\b",
    "jailbreak": r"jail[- ]?br(?:eak|oken)\w*|\bjb\b",
    "android_ok": r"android|any (?:smart)?phone|smartphone",
    "phone": r"\bphones?\b|smartphone|téléphone|телефон",
}
GEAR = {k: _r(v) for k, v in GEAR.items()}


def category(text):
    for name, pattern in CATEGORIES:
        if pattern.search(text):
            return name
    return "Other / unclear"


def is_job(text):
    return bool(HIRING.search(text)) and not SELF_AD.search(text)


_DAY_HOURS = [
    _r(r"(\d{1,2})(?:\s?[-–to]{1,3}\s?(\d{1,2}))?\s?\+?\s?(?:hours?|hrs?|h)\s?(?:/|per|a|each|par)\s?(?:day|jour|d\b)"),
    _r(r"(\d{1,2})(?:\s?[-–/]\s?(\d{1,2}))?[- ]?(?:hours?|hrs?|h)\s(?:daily|shifts?)"),
    _r(r"shifts?\s?(?:duration|length|:|of)?\s?:?\s?(\d{1,2})(?:\s?[-–/]\s?(\d{1,2}))?\s?(?:hours?|hrs?|h\b)"),
    _r(r"(?:work(?:ing)?|daily)\s(?:hours?|time)?\s?:?\s?(\d{1,2})(?:\s?[-–]\s?(\d{1,2}))?\s?(?:hours?|hrs?|h\b)"),
]


def hours_per_day(text):
    """Smallest advertised hours per day, or None."""
    found = []
    for p in _DAY_HOURS:
        for m in p.finditer(text):
            h = int(m.group(1))
            if 1 <= h <= 16:
                found.append(h)
    return min(found) if found else None


def days_per_week(text):
    m = re.search(r"([4-7])(?:\s?[-–]\s?[5-7])?\s?(?:days?|d)\s?(?:/|per|a)\s?week|([4-7])\s?(?:j|jours)\s?/\s?(?:7|semaine)", text, I)
    if m:
        return int(m.group(1) or m.group(2))
    return 7 if re.search(r"7\s?(?:j|d)?\s?/\s?7|every ?day", text, I) else None


def flags(text):
    f = {k: bool(p.search(text)) for k, p in GEAR.items()}
    f["flexible_or_part_time"] = bool(re.search(r"flexible|part[- ]?time|your own (?:schedule|hours|pace)|whenever you|temps partiel", text, I))
    f["full_time"] = bool(re.search(r"full[- ]?time|temps plein", text, I))
    f["no_experience_ok"] = bool(re.search(r"no (?:prior |previous )?experience|newbies?|beginners?|we(?:'|’)?ll train|training (?:is )?(?:provided|included)|sans expérience|débutants|без опыта", text, I))
    f["experience_asked"] = not f["no_experience_ok"] and bool(re.search(r"experienced|experience (?:required|needed|is a must)|\d\+? (?:years?|months?) (?:of )?experience|proof of work|expérience|опыт", text, I))
    f["country_limited"] = bool(re.search(r"(?:only|uniquement) (?:from|for|in)?\s?(?:the )?(?:philippines|filipin|nigeria|kenya|madagascar|india|pakistan|europe|usa?\b|latam)|(?:filipinos?|nigerians?|philippines|madagascar|africans?|indians?) (?:only|uniquement)|bénin ou madagascar|"
                                   r"\b(?:filipinos?|philippines?|ph|uk|usa?|serbians?|nigerians?)(?: applicants?)? only\b|\b(?:uk|us)[- ]based\b|"
                                   r"\b(?:hiring|experienced|for) (?:ph|filipino)\b|\bfilipino (?:chatters|vas?)\b|philippine only", text, I))
    f["paid_by_results"] = bool(re.search(r"per (?:conversation|lead|click|sub(?:scriber)?|fan|account|post|sale|video|clip|1k|1,?000)|commission|performance[- ]based|based on (?:your )?(?:results|performance)|rev(?:enue)? share|selon (?:les|tes) (?:clics|résultats)|\b\d+\s?%", text, I))
    f["non_english"] = bool(re.search(r"[а-яё]{4,}|\b(?:recrutement|nous|vous|comptes|buscamos|equipo|trabajo)\b", text, I))
    return f


_AMOUNT = r"(?:\$|€|£)\s?(\d[\d,.]*)\s?(k)?(?:\s?[-–to]{1,3}\s?(?:\$|€|£)?\s?\d[\d,.]*k?)?|(\d[\d,.]*)\s?(k)?\s?(?:\$|€|£|usd)"
_PERIOD = {"hour": r"(?:/|per|an?|each|par)\s?(?:hour|hr|h\b|heure)|hourly",
           "day": r"(?:/|per|a|each)\s?day|daily|per shift",
           "week": r"(?:/|per|a|each|par)\s?(?:week|wk|semaine)|weekly",
           "month": r"(?:/|per|a|each|par)\s?(?:month|mo\b|mois)|monthly|salary|fix(?:ed|e)?\b"}


def pay(text):
    """{'hour': x, 'day': x, 'week': x, 'month': x} for the LOWEST amount stated with each period."""
    out = {}
    for m in re.finditer(_AMOUNT, text, I):
        raw, k = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        try:
            value = float(raw.replace(",", "").rstrip("."))
        except ValueError:
            continue
        value *= 1000 if k else 1
        after = text[m.end(): m.end() + 18]
        period = next((n for n, p in _PERIOD.items() if re.match(r"\W{0,3}(?:" + p + ")", after, I)), None)
        if not period:  # "salary: $400", "weekly pay of $100"
            before = text[max(0, m.start() - 22): m.start()]
            period = next((n for n, p in _PERIOD.items() if re.search(r"(?:" + p + r")[^\d\n]{0,12}$", before, I)), None)
        if period and value > 0:
            out[period] = min(value, out.get(period, value))
    return out


def quoted_hourly(text):
    """Only a wage the ad states per hour; nothing worked out from weekly or monthly claims."""
    rate = pay(text).get("hour")
    return rate if rate is not None and rate <= 100 else None


def hourly(text):
    """Claimed dollars per hour, or None. Weekly/monthly pay needs stated hours; assumes 6 days if unsaid."""
    p, h = pay(text), hours_per_day(text)
    if "hour" in p and p["hour"] <= 100:
        return p["hour"]
    if not h:
        return None
    week = h * (days_per_week(text) or 6)
    for period, per_week in (("month", 1 / 4.33), ("week", 1), ("day", days_per_week(text) or 6)):
        if period in p and p[period] <= 20000:
            return round(p[period] * per_week / week, 2)
    return None

"""Screen one saved job posting against POLICY.md. Standard library only, no network."""
import re
import unicodedata

import engine

THRESHOLD = 5
SKIP_CODES = "LOCATION CLEARANCE_HELD INTERNSHIP SENIORITY NOT_TARGET SPONSORSHIP_REFUSED AUTHORIZATION DEAD".split()

# ---- Places. The country code settles "Toronto, CA" (Canada) against "San Diego, CA".
US_PLACES = (
    r"usa?|u\.s\.(?:a\.)?|united states|north america|americas|worldwide|anywhere|global|d\.c\.|alabama|alaska|arizona|"
    r"arkansas|california|colorado|connecticut|delaware|florida|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|"
    r"louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|oregon|ohio|"
    r"new (?:hampshire|jersey|mexico|york)|(?:north|south) (?:carolina|dakota)|oklahoma|pennsylvania|rhode island|tennessee|"
    r"texas|utah|vermont|virginia|washington|wisconsin|wyoming|georgia|nyc|sf|bay area|san (?:francisco|diego|jose)|"
    r"los angeles|palo alto|menlo park|mountain view|seattle|bellevue|portland|chicago|boston|austin|dallas|houston|"
    r"denver|boulder|atlanta|miami|philadelphia|pittsburgh|detroit|minneapolis|nashville|charlotte|raleigh|phoenix|baltimore")
STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC "
             "ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
COUNTRIES = dict(item.split("=") for item in (
    "GB=united kingdom|uk|great britain|england|scotland|wales|northern ireland|london|manchester|edinburgh|cambridge;"
    "CA=canada|toronto|vancouver|montreal|ottawa|calgary|ontario|british columbia|quebec;IE=ireland|dublin;FR=france|paris;"
    "ES=spain|madrid|barcelona;DE=germany|berlin|munich|hamburg|frankfurt;PT=portugal|lisbon;NL=netherlands|amsterdam;"
    "BE=belgium|brussels|belux|benelux;CH=switzerland|zurich|geneva;AT=austria|vienna;IT=italy|milan|rome;LU=luxembourg;"
    "SE=sweden|stockholm;NO=norway|oslo;DK=denmark|copenhagen;FI=finland|helsinki;PL=poland|warsaw|krakow;GR=greece|athens;"
    "CZ=czech republic|czechia|prague;RO=romania|bucharest;HU=hungary|budapest;UA=ukraine|kyiv;LT=lithuania;EE=estonia;"
    "RS=serbia;BG=bulgaria;TR=turkey|istanbul;IL=israel|tel aviv;EG=egypt|cairo;AE=united arab emirates|uae|dubai|abu dhabi;"
    "SA=saudi arabia|riyadh;QA=qatar;IN=india|bangalore|bengaluru|hyderabad|mumbai|pune|delhi|gurgaon|gurugram|chennai|noida;"
    "PK=pakistan;SG=singapore;HK=hong kong;TW=taiwan|taipei;CN=china|beijing|shanghai|shenzhen;JP=japan|tokyo|osaka;"
    "KR=korea|seoul;AU=australia|sydney|melbourne|canberra|brisbane;NZ=new zealand|auckland;VN=vietnam;ID=indonesia|jakarta;"
    "MY=malaysia|kuala lumpur;PH=philippines|manila;TH=thailand|bangkok;MX=mexico;CR=costa rica;GE=tbilisi;PE=peru|lima;"
    "BR=brazil|brasil|sao paulo|rio de janeiro;AR=argentina|buenos aires;CO=colombia|bogota;CL=chile|santiago;UY=uruguay;"
    "ZA=south africa|cape town|johannesburg;NG=nigeria|lagos;KE=kenya|nairobi;MA=morocco|casablanca;"
    "**=emea|apac|latam|europe|european union|eu|asia|africa|latin america|south america|middle east").split(";"))
OUTSIDE_US = r"(?:outside(?: of)?|non|except|excluding)[ -](?:the )?(?:us|u\.s\.|usa|united states)\b"
FILLER = r"\b(?:remote|hybrid|on-?site|in-?office|office|flexible|multiple|various|locations?|n/a|tbd|none|null)\b"

def has(pattern, text):
    return re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.I)

def place_kind(text):
    """Return 'us', 'foreign', 'unknown', or '' when only words such as Remote are present."""
    if re.search(OUTSIDE_US, text, re.I):
        return "foreign"
    abroad = {code for code, names in COUNTRIES.items() if has(names, text)}
    codes = set(re.findall(r"(?<![A-Za-z])[A-Z]{2}(?![A-Za-z])", text))
    us_text = re.sub(r"san jose,? costa rica|tbilisi, georgia", "", text, flags=re.I)
    if has(US_PLACES, us_text) or (codes & STATES) - abroad:
        return "us"
    if abroad or codes & (set(COUNTRIES) | {"ON", "BC", "QC", "AB"}):
        return "foreign"
    return "unknown" if re.search("[A-Za-z]", text) else ""

def location_kind(location):
    text = unicodedata.normalize("NFKD", location).encode("ascii", "ignore").decode()
    kinds = {place_kind(part) for part in re.split(r"[;|/\n]| or ", re.sub(FILLER, "", text, flags=re.I))} - {""}
    return "us" if "us" in kinds else "foreign" if kinds == {"foreign"} else "unknown"

# ---- Split the posting into (field, section kind, heading, sentence).
HEADING = (r"^(what|who|why|how|about|our|the|your|you|you'll|core|key|minimum|basic|preferred|required|desired|additional|"
           r"requirements?|qualifications?|responsibilities|benefits|perks|salary|compensation|pay|nice|must|bonus|life at)\b")
PREFERRED = (r"\b(?:preferred|preferably|beneficial|a plus|nice[- ]to[- ]have|desirable|desired|bonus|ideally|"
             r"advantage|advantageous|helpful|optional|encouraged|welcome)\b")
SENTENCE_BREAK = (r"(?<=[.!?])(?<!\s[A-Z]\.)(?<!\.[A-Z]\.)(?<!e\.g\.)(?<!i\.e\.)\s+(?=[^a-z\s])|"
                  r"(?<=[A-Z]\.)\s+(?=(?:We|This|You|Candidates|Applicants|The|No|Must|If|Sponsorship|Visa)\b)")

def plain(text):
    return text.translate({0x2019: "'", 0x2018: "'", 0xA0: " ", 0x202F: " ", 0x2011: "-"})

def section_kind(heading):
    preferred = re.search(r"prefer|nice|bonus|\bplus\b|desir|ideal", heading, re.I)
    required = re.search(r"requir|qualification|must[- ]have|\bneed\b", heading, re.I)
    if re.search(r"\bnot\b|n't", heading, re.I) or (preferred and re.search("requir", heading, re.I)):
        return ""
    return "preferred" if preferred else "required" if required else ""

def split_posting(record):
    parts, heading = [("title", "", "", record.get("title") or "")], ""
    for line in (record.get("description_text") or "").splitlines():
        text = plain(line.strip())
        short = len(text) <= 60 and not re.search(r"^[-•*]|[.,;!?\d]$|clearance|sponsor|citizen|\d", text, re.I)
        if text.startswith("#") or (short and (text.endswith(":") or re.search(HEADING, text, re.I))):
            heading = text
        parts += [("description_text", section_kind(heading), heading, sentence)
                  for sentence in re.split(SENTENCE_BREAK, line.strip()) if sentence]
    return parts

# ---- Experience and target work.
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
NUMBER = r"(?:\d+(?:\.\d+)?|" + "|".join(WORDS) + ")"
YEARS = re.compile(rf"(?<![\w.$])({NUMBER})(?:\s*\(\d+\))?(?:\s*\+|[- ]plus| or more)?(?:\s*(?:-|–|—|to)\s*{NUMBER}\s*\+?)?"
                   r"[\s-]*(?:years?|yrs?|yoe)\b(?!'?[- ](?:degree|old|college|university|program|ago|contract|vest))", re.I)
COMPANY = (r"\bwe (?:have|bring)\b|\bwe've\b|\b(?:our|the) (?:team|company|founders?|leaders|engineers)\b.*\b(?:has|have|with|"
           r"brings?)\b|\bteam (?:of|with)\b|\bfounded\b|\bcombined\b|\bcollective\b|^with (?:over|more than)\b(?!.*\byou\b)")
NOT_MINIMUM_BEFORE = (r"(?<!not )(?<!no )\b(?:up to|within|last|past|next|first|less than|maximum(?: of)?)\s*$|no more than\s*$|"
                      r"(?:\bnot?\b|n't)(?! less| fewer)[^,;]{0,30}$|" + PREFERRED + r"[^,;]{0,25}$")
NOT_MINIMUM_AFTER = r"^[^,;]*\b(?:preferred|a plus|nice to have|desirable|desired|a bonus|not (?:required|necessary))\b"
FRONTEND = r"(?:front[- ]?end|full[- ]?stack)"

def minimum_years(section, sentence):
    """Return the smallest experience the sentence accepts, or 0 if it states no minimum."""
    text, lowest, end = plain(sentence), 0, 0
    if section == "preferred" or re.search(COMPANY, text, re.I) or (
            section != "required" and not re.search(r"experience|\byoe\b", text, re.I)):
        return 0
    for m in YEARS.finditer(text):
        before = text[:m.start()]
        if re.search(NOT_MINIMUM_BEFORE, before, re.I) or re.search(NOT_MINIMUM_AFTER, text[m.end():], re.I):
            continue
        years = WORDS.get(m[1].lower()) or float(m[1])
        if re.search(r"(?:more than|over|exceeding)\s*$", before, re.I):
            years += 0.5  # "more than 3 years" is above 3
        # "5 years, or 3 with a Master's" accepts 3; two separate demands need the larger.
        either = end and re.search(r"\bor\b", text[end:m.start()], re.I)
        lowest, end = (min if either else max)(lowest, years), m.end()
    return lowest

def names_target_work(section, sentence):
    """True when a mandatory experience sentence names frontend or full-stack work."""
    text = plain(sentence)
    negative = rf"\b(?:no|not|without)\b[^,;]*{FRONTEND}|{FRONTEND}[^,;]*\b(?:not (?:required|necessary)|a plus|preferred)\b"
    if section == "preferred" or not has(FRONTEND, text) or re.search(negative + "|" + COMPANY, text, re.I):
        return False
    demanded = section == "required" or re.search(r"\bmust\b|\brequire[sd]?\b", text, re.I) or YEARS.search(text)
    return bool(demanded and re.search(r"experience|\byears?\b|background|skills?\b|proficien|expertise", text, re.I))

# ---- Sponsorship and authorization.
NO = r"(?:\b(?:no(?! exceptions)|not|cannot|unable|never|without|nor|neither|unavailable)\b|n't\b)"
GAP = r"(?:(?!\bbut\b|\bhowever\b|;).){0,80}?"
OTHER_SPONSOR = (r"(?:executive|project|program|event|brand|corporate|clinical|business|government|sports?)[- ]sponsor\w*|"
                 r"sponsor\w* (?:events?|by|conferences?|research|deals?)|sponsor\w*[^.;]{0,30}clearances?|clearance sponsor\w*")
UNSURE = (r"\?\s*$|guarantee|may not|might|case[- ]by[- ]case|(?:all|every) (?:roles?|positions?|candidates?)|preferred|"
          r"\bwhether\b|if you do(?: not|n't)|not (?:a problem|an issue)")
VISA_SENSE = (r"sponsorship|sponsor(?:\W*$|\w* (?:candidates|applicants|individuals|you\b))|"
              r"sponsor.*(?:visa|immigration|h-?1b|work permit)|(?:visa|immigration|h-?1b|authori[sz]ed to work).*sponsor")
REFUSAL = (rf"{NO}{GAP}\bsponsor|\bsponsor\w*{GAP}{NO}|"
           rf"{NO}{GAP}\b(?:support|provide|offer|assist)\w*{GAP}\b(?:visas?|immigration|work permits?)\b")
OFFER = (r"\b(?:we|will|can|do|able to|happy to|open to|offers?|provides?|eligible for)\b.{0,50}\bsponsor|"
         r"sponsorship\W+(?:is |are )?(?:available|offered|provided|yes)|\bsponsors .{0,20}visas?\b")
WORK_RIGHT = r"(?:right to work|work (?:authori[sz]ation|permit|rights)|(?:authori[sz]ed|eligible|entitled|able) to work)"
STATUS = (r"(?:\b(?:u\.?s\.?|united states|american) (?:citizen(?:s|ship)?|persons?|nationals?)\b|\bcitizenship\b|"
          r"\bgreen card\b|\bpermanent residen(?:t|ts|ce|cy)\b|\b(?:permanent|unrestricted) work authori[sz]ation\b)")
STATUS_WAIVED = (rf"{NO}[^,;]{{0,40}}{STATUS}|{STATUS}[^,;]{{0,20}}\bnot (?:be )?(?:required|necessary|needed)|"
                 rf"\bor\b.*(?:{WORK_RIGHT}|work visa|valid visa|h-?1b)|(?:for|serv\w+) {STATUS}")

def sponsorship(section, sentence):
    text = re.sub(OTHER_SPONSOR, "", plain(sentence), flags=re.I)
    if re.search(UNSURE, text, re.I) or not re.search(VISA_SENSE + r"|\bvisa|immigration|work permit", text, re.I):
        return "unknown"
    if re.search(REFUSAL, text, re.I):
        return "refused"
    return "offered" if re.search(VISA_SENSE, text, re.I) and re.search(OFFER, text, re.I) else "unknown"

def needs_missing_authorization(section, sentence):
    """Citizen-type status, work rights abroad, or US work rights without sponsorship."""
    text = plain(sentence)
    equal_opportunity = r"regardless|discriminat|without regard|equal opportunity|protected|\?\s*$"
    if section == "preferred" or re.search(equal_opportunity + "|" + PREFERRED, text, re.I):
        return False
    if re.search(rf"{WORK_RIGHT}.*\bwithout\b.*sponsor", text, re.I):
        return True
    cue = r"\b(?:must|requires?|required|only|mandatory|need|limited to|restricted to)\b"
    if section != "required" and not re.search(cue, text, re.I):
        return False
    abroad = rf"{WORK_RIGHT}[^.;]{{0,30}}\b(?:in|within) (?:the )?(?:{'|'.join(COUNTRIES.values())})\b".replace("**", "")
    return bool(re.search(abroad, text, re.I) or re.search(STATUS, text, re.I) and not re.search(STATUS_WAIVED, text, re.I))

# ---- Clearance.
CLEARANCE = r"clearances?\b|\baccess to classified\b|\bts/sci\b|\btop secret\b|\b(?:security|sc|dv|nv1)[- ]cleared\b"
OTHER_CLEARANCE = r"\b(?:customs|medical|regulatory|inventory) clearance|clearance (?:sales?|rates?|items?)"
OBTAIN = r"\b(?:obtain|obtainable|get|gain|acquire|eligib\w+|willing\w*|ability to|sponsor)\b"
CLEARANCE_ORDER = ["existing required", "eligibility or willingness required", "beneficial only", "unclear"]
CLEARANCE_IS_A_PLUS = (r"(?:\b(?:active|us|u\.s\.|top|secret|security|ts/sci) )*\bclearance (?:is|would be) (?:\w+ )?" + PREFERRED)
CLEARANCE_WAIVED = (r"\b(?:not|n't|no)\b[^,]{0,30}\b(?:required?|necessary|needed|mandatory|need)\b|n't (?:require|need)|"
                    r"\bno\b[^,]{0,20}clearance")

def clearance(section, sentence):
    """Return the strictest status in the sentence, or None if it does not mention a clearance."""
    clauses = re.sub(OTHER_CLEARANCE, "", plain(sentence), flags=re.I).split(";")
    found = [clearance_clause(section, clause) for clause in clauses if re.search(CLEARANCE, clause, re.I)]
    return min(found, key=CLEARANCE_ORDER.index, default=None)

def clearance_clause(section, text):
    rest = re.sub(CLEARANCE_WAIVED, "", text, flags=re.I)
    must = re.search(r"\b(?:must|requires?|required|mandatory|needs?|needed)\b", rest, re.I)
    plus, obtain = re.search(CLEARANCE_IS_A_PLUS, text, re.I), re.search(OBTAIN, text, re.I)
    if plus and not obtain and not re.search(r"clearance|secret|\bsci\b", text[:plus.start()], re.I):
        return "beneficial only"  # any "must" belongs to something else in the sentence
    if not must and (rest != text or section == "preferred" or re.search(PREFERRED, text, re.I)):
        return "beneficial only"
    if not must and section != "required":
        return "unclear"
    # "Active clearance WITH eligibility for SCI" still needs the first one; "clearance OR ability" does not.
    before = text[:obtain.start()] if obtain else text
    alternative = rest != text or re.search(r"(?:\bor\b|/)(?:(?!clearance|\band\b).)*$", before, re.I)
    held = not obtain or (re.search(CLEARANCE, before, re.I) and not alternative)
    return CLEARANCE_ORDER[0 if held else 1]

# ---- Salary.
AMOUNT = r"\d[\d,]*(?:\.\d+)?(?:\s?k\b)?(?!\s*(?:m|b|mm|bn|million|billion)\b)(?![\d,.]*\d)"
CODE = r"(?:USD|CAD|AUD|GBP|EUR|SGD)"
UNIT = rf"(?:\s*{CODE}\b)?(?:\s*(?:/|per |an? )\s*(?:year|yr|annum|hour|hr|month)\b|\s+annually\b)?"
SYMBOL = rf"(?:(?:US|CA|AU?|C)?[$£€]|{CODE}\s)\s*"
RANGE = (rf"(?:{SYMBOL}{AMOUNT}{UNIT}\s*(?:-|–|—|to|and)\s*(?:{SYMBOL})?{AMOUNT}{UNIT}|"
         rf"{AMOUNT}\s*(?:-|–|—|to)\s*{AMOUNT}\s*{CODE}\b{UNIT})")
PAY = r"\b(?:salary|salaries|compensation|pay|base|wages?|ote|remuneration)\b"
NOT_PAY = (r"revenue|funding|raised|\bseries [a-f]\b|\barr\b|valuation|budget|quota|\bdeals?\b|\bgrants?\b|bonus|stipend|"
           r"reimburs|savings?")

def find_salary(parts):
    for pattern in (RANGE, SYMBOL + AMOUNT + UNIT):  # a range wins over a single figure
        for _, _, heading, sentence in parts[1:]:
            found = list(re.finditer(pattern, sentence, re.I))
            pay = re.search(PAY, sentence, re.I)
            if not found or (not pay and re.search(NOT_PAY, sentence, re.I)):
                continue
            unit = re.search(rf"(?:{CODE}|year|yr|annum|hour|hr|month|annually)$", found[0][0], re.I)
            if pay or re.search(PAY, heading, re.I) or (pattern == RANGE and (unit or len(sentence) < 60)):
                return {"stated": True, "quote": sentence, "text": sentence[found[0].start():found[-1].end()]}
    return {"stated": False, "quote": None, "text": "not stated"}

# ---- The policy table.
def strongest(parts, judge, order):
    """Judge every sentence; return (status, field, sentence) for the status earliest in order."""
    found = [(judge(section, text), field, text) for field, section, _, text in parts]
    return min((f for f in found if f[0] in order), key=lambda f: order.index(f[0]), default=(None, None, None))

def screen(record: dict, persona: dict) -> dict:
    title, location = record.get("title") or "", record.get("location") or ""
    limit, parts, reasons = persona.get("experience_years", 3), split_posting(record), []
    js3 = engine.score({"title": title, "description": record.get("description_text") or ""}, THRESHOLD)["score"]

    def add(applies, code, field, quote, note):
        if applies:
            reasons.append({"code": code, "result": "SKIP" if code in SKIP_CODES else "DEFER", "field": field,
                            "quote": str(quote) if quote not in (None, "") else None, "note": note})

    # An explicit refusal outranks an offer; a mandatory clearance outranks a softer mention.
    sponsor, sponsor_field, sponsor_quote = strongest(parts, sponsorship, ["refused", "offered"])
    cleared, cleared_field, cleared_quote = strongest(parts, clearance, CLEARANCE_ORDER)
    place = location_kind(location)
    intern = [f for f in ("title", "commitment") if has("interns?|internships?", record.get(f) or "")] or [None]
    years = strongest(parts[1:], lambda section, text: minimum_years(section, text) > limit, [True])
    if has("senior|sr|staff|principal|director|lead", title):
        years = (True, "title", title)
    named = has(FRONTEND, title) or strongest(parts[1:], names_target_work, [True])[0]
    off_target = "" if named else ("I cannot tell that this is frontend or full-stack work: searched the title and the "
                                   "stated experience requirements. ")
    off_target += f"JS3 score {js3} is below {THRESHOLD}." if js3 < THRESHOLD else ""
    lacks = strongest(parts, needs_missing_authorization, [True])
    not_found, absent = str(record.get("http_status")) in ("404", "410"), record.get("in_board_list") is False
    dead = not_found and absent and record.get("in_complete_list") is True
    sign = "http_status" if not_found else "in_board_list"

    add(place == "foreign", "LOCATION", "location", location, "Every stated location is outside the US.")
    add(cleared == CLEARANCE_ORDER[0], "CLEARANCE_HELD", cleared_field, cleared_quote, "An existing clearance is mandatory.")
    add(intern[0], "INTERNSHIP", intern[0], record.get(intern[0]), "Says intern or internship.")
    add(years[0], "SENIORITY", years[1], years[2], f"Senior title, or a stated minimum above {limit} years.")
    add(off_target, "NOT_TARGET", "title", title, off_target.strip())
    add(sponsor == "refused", "SPONSORSHIP_REFUSED", sponsor_field, sponsor_quote, "The posting refuses sponsorship.")
    add(lacks[0], "AUTHORIZATION", lacks[1], lacks[2], "Requires an authorization the persona lacks.")
    add(dead, "DEAD", "http_status", record.get("http_status"), "Not found, and absent from a complete list.")
    add(place == "unknown", "LOCATION_UNKNOWN", "location", location, "I cannot tell where it is: searched the location field.")
    add((not_found or absent) and not dead, "ONE_SIGNAL", sign, record.get(sign), "A sign it is gone, but not proof.")
    add(cleared == CLEARANCE_ORDER[1], "CLEARANCE_ELIGIBILITY", cleared_field, cleared_quote, "Eligibility is unverified.")
    results = [reason["result"] for reason in reasons]
    return {"decision": "SKIP" if "SKIP" in results else "DEFER" if results else "KEEP",
            "reasons": reasons, "js3_score": js3,
            "sponsorship": {"status": sponsor or "unknown", "quote": sponsor_quote},
            "clearance": {"status": cleared or "not mentioned", "quote": cleared_quote},
            "salary": find_salary(parts), "warnings": [] if sponsor else ["SPONSORSHIP UNVERIFIED"]}

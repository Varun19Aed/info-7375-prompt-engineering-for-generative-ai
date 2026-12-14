"""Small tests for screen.py, then one line per dev record. Run: python3 -B dev_test.py"""
import json
from pathlib import Path

from screen import screen

HERE = Path(__file__).resolve().parent
PERSONA = json.loads((HERE / "persona.json").read_text())
failures = []
count = 0


def run(text="", **fields):
    record = {"title": "Frontend Engineer", "location": "New York, NY", "commitment": "Full-time",
              "description_text": text, "http_status": None, "in_board_list": True, "in_complete_list": False}
    record.update(fields)
    result = screen(record, PERSONA)
    check_shape(record, result)
    return result


def expect(label, got, wanted):
    global count
    count += 1
    if got != wanted:
        failures.append(f"{label!r}: got {got!r}, wanted {wanted!r}")


def check_shape(record, result):
    """Quotes must be verbatim, reasons in table order, and the decision must follow from them."""
    order = ["LOCATION", "CLEARANCE_HELD", "INTERNSHIP", "SENIORITY", "NOT_TARGET", "SPONSORSHIP_REFUSED",
             "AUTHORIZATION", "DEAD", "LOCATION_UNKNOWN", "ONE_SIGNAL", "CLEARANCE_ELIGIBILITY"]
    positions = [order.index(r["code"]) for r in result["reasons"]]
    expect("table order", positions, sorted(set(positions)))
    for r in result["reasons"]:
        value = record[r["field"]]
        if r["quote"] is None:
            expect("absence note", "I cannot tell" in r["note"], True)
        else:
            expect("verbatim", r["quote"] in value if isinstance(value, str) else r["quote"] == str(value), True)
    everything = (record["title"] or "") + "\n" + (record["description_text"] or "")
    for key in ("sponsorship", "clearance", "salary"):
        expect("verbatim " + key, (result[key]["quote"] or "") in everything, True)
    if result["salary"]["stated"]:
        expect("salary text", result["salary"]["text"] in result["salary"]["quote"], True)
    results = [r["result"] for r in result["reasons"]]
    expect("decision", result["decision"], "SKIP" if "SKIP" in results else "DEFER" if "DEFER" in results else "KEEP")
    expect("warning", bool(result["warnings"]), result["sponsorship"]["status"] == "unknown")


def codes(result):
    return [r["code"] for r in result["reasons"]]


def table(function, cases):
    for value, wanted in cases:
        expect(value, function(value), wanted)


def in_required(line):
    return "## What We Require\n- " + line


# Locations: "" means no location rule fires.
table(lambda v: "".join(c for c in codes(run(location=v)) if c.startswith("LOCATION")), [
    ("San Diego, CA", ""), ("Toronto, CA", "LOCATION"), ("Berlin, DE", "LOCATION"), ("Wilmington, DE", ""),
    ("Bangalore, IN", "LOCATION"), ("Indianapolis, IN", ""), ("Cambridge, MA", ""), ("Cambridge, UK", "LOCATION"),
    ("Paris, TX", ""), ("London; New York", ""), ("London, San Francisco", ""), ("Remote, France; Remote, Netherlands", "LOCATION"),
    ("US-Remote, US-Chicago", ""), ("Remote (US)", ""), ("Washington, D.C.", ""), ("São Paulo", "LOCATION"),
    ("Atlanta, Georgia", ""), ("Tbilisi, Georgia", "LOCATION"), ("Albuquerque, New Mexico", ""), ("Mexico City", "LOCATION"),
    ("San Jose, Costa Rica", "LOCATION"), ("Remote, outside the US", "LOCATION"), ("N/A", "LOCATION_UNKNOWN"), ("", "LOCATION_UNKNOWN"),
    (None, "LOCATION_UNKNOWN"), ("Remote", "LOCATION_UNKNOWN"), ("Middleofnowhere", "LOCATION_UNKNOWN"),
    ("London; Middleofnowhere", "LOCATION_UNKNOWN"), ("Portland, OR", ""), ("Singapore or Remote", "LOCATION")])

# Title and commitment
table(lambda v: codes(run(title=v)), [
    ("Frontend Engineer, Internal Tools", []), ("Full Stack Engineer, International", []),
    ("Senior Frontend Engineer", ["SENIORITY", "NOT_TARGET"]), ("Lead Frontend Engineer", ["SENIORITY"]),
    ("Frontend Engineer, Leadership Tools", []), ("Frontend Engineer, New Grad", []),
    ("Frontend Intern", ["INTERNSHIP", "NOT_TARGET"]), ("Backend Engineer", ["NOT_TARGET"])])
expect("commitment", codes(run(commitment="Internship")), ["INTERNSHIP"])

# Experience minimum
table(lambda v: "SENIORITY" in codes(run(in_required(v))), [
    ("2-5 years of experience", False), ("4–6 years of experience", True), ("3+ years of experience", False),
    ("5+ years of experience", True), ("more than 3 years of experience", True), ("five years of experience", True),
    ("5 or more years building web apps", True), ("A 4-year degree and 2 years of experience", False),
    ("5+ years of experience, preferably in fintech", True), ("5+ years of experience preferred", False),
    ("BS and 5 years of experience, or MS and 3 years", False), ("2+ years of Java and 5+ years of JavaScript", True),
    ("Up to 5 years of experience", False), ("We do not require 5 years of experience", False),
    ("Not less than 5 years of experience", True), ("At least 4 yrs experience", True)])
table(lambda v: "SENIORITY" in codes(run(v)), [
    ("Our team has 20 years of experience in payments.", False), ("The company was founded 10 years ago.", False),
    ("With over 10 years of experience, Acme leads the market.", False),
    ("Stock vests over 4 years.", False), ("We are looking for someone with 6+ years of experience.", True),
    ("## Preferred Qualifications\n- 7 years of experience", False)])

# Target work named in a requirement. The text also supplies JS3 points.
TECH = "\nWe use React, TypeScript and JavaScript."
table(lambda v: "NOT_TARGET" in codes(run(v + TECH, title="Software Engineer")), [
    (in_required("2+ years of frontend experience"), False), (in_required("No frontend experience needed"), True),
    (in_required("Familiarity with front-end frameworks"), True), ("The team hires Frontend and Backend engineers.", True),
    ("## Nice to have\n- 2 years of full-stack experience", True), ("You react quickly to incidents.", True)])

# Sponsorship
table(lambda v: run(v)["sponsorship"]["status"], [
    ("We are unable to sponsor visas for this role.", "refused"), ("Visa sponsorship is not available.", "refused"),
    ("No visa sponsorship.", "refused"), ("We don’t offer sponsorship for this position.", "refused"),
    ("You must be authorized to work in the U.S. We will not sponsor applicants.", "refused"),
    ("We offer visa sponsorship.", "offered"), ("Visa sponsorship is available.", "offered"),
    ("We're not a big company, but we will sponsor visas.", "offered"),
    ("You will not need an executive sponsor.", "unknown"), ("We sponsor conferences and do not sell ads.", "unknown"),
    ("We cannot sponsor a security clearance.", "unknown"), ("Will you now or in future require visa sponsorship?", "unknown"),
    ("We cannot guarantee visa sponsorship.", "unknown"), ("", "unknown"),
    ("Sponsorship is available for this role, no exceptions.", "offered"), ("We do not sponsor.", "refused"),
    ("This role is eligible for visa sponsorship.", "offered"), ("This role is not eligible for visa sponsorship.", "refused"),
    ("Stripe sponsors visas.", "offered"), ("Candidates must not require sponsorship now or in the future.", "refused"),
    ("We cannot support work permits.", "refused"), ("No remote work. We provide great support.", "unknown"),
    ("We offer visa sponsorship. We cannot sponsor visas for this role.", "refused")])

# Authorization
table(lambda v: "AUTHORIZATION" in codes(run(v)), [
    ("Must be a U.S. citizen.", True), ("U.S. citizenship is required.", True), (in_required("US Citizen"), True),
    ("U.S. citizenship is not required.", False), ("Must be authorized to work in the United States.", False),
    ("Must be authorized to work in the US without sponsorship.", True), ("You must have the right to work in the UK.", True),
    ("We consider all applicants regardless of race, citizenship or any protected status as required by law.", False),
    ("Must be a US citizen, permanent resident, or hold a valid work visa.", False), ("US citizenship preferred.", False)])

# Clearance
EXISTING, ELIGIBLE, BONUS = "existing required", "eligibility or willingness required", "beneficial only"
table(lambda v: run(v)["clearance"]["status"], [
    (in_required("Active Security Clearance"), EXISTING), (in_required("Security clearance or the ability to obtain a clearance."), ELIGIBLE),
    (in_required("Active Top Secret Clearance with eligibility and willingness to obtain SCI."), EXISTING),
    (in_required("Active Secret or Top Secret clearance and ability to obtain SCI"), EXISTING),
    (in_required("Must hold, or be able to obtain, a Secret clearance"), ELIGIBLE),
    (in_required("Clearance is beneficial, but not necessary"), BONUS), ("An active clearance is preferred but not required.", BONUS),
    ("This role requires an active TS/SCI.", EXISTING), ("Must be able to obtain and maintain a Secret clearance.", ELIGIBLE),
    ("Active Secret clearance required; TS/SCI preferred.", EXISTING), ("No clearance required.", BONUS),
    ("Requirements\nActive Secret clearance", EXISTING), ("## What We Value\n- Active US Security clearance.", "unclear"),
    ("An active clearance is not required, but you must be willing to obtain one.", ELIGIBLE),
    ("Clearance not required to start but must be obtainable.", ELIGIBLE),
    ("Must have 2 years of experience, and a Secret clearance is a plus.", BONUS),
    ("Must hold a Secret clearance, and a Top Secret clearance is a plus.", EXISTING),
    ("You must meet eligibility requirements for access to classified information.", ELIGIBLE),
    ("## Nice to have\n- Active clearance", BONUS), ("We run customs clearance software.", "not mentioned"), ("", "not mentioned")])
expect("eligibility defers", run(in_required("Ability to obtain a clearance"))["decision"], "DEFER")

# Salary
table(lambda v: run(v)["salary"]["text"], [
    ("The salary range is estimated to be $135,000 - $200,000/year. Bonus too.", "$135,000 - $200,000/year"),
    ("The salary range is $135,000- $200,000/year.", "$135,000- $200,000/year"), ("$115,200—$194,400 USD", "$115,200—$194,400 USD"),
    ("Pay: $60 - $75 per hour", "$60 - $75 per hour"), ("Base salary: $120K–$150K", "$120K–$150K"),
    ("Compensation: £70,000 to £90,000", "£70,000 to £90,000"), ("The base salary is $150,000 per year.", "$150,000 per year"),
    ("We raised $50 million - $60 million in funding.", "not stated"), ("We raised $40M.", "not stated"),
    ("Accounts bring $100,000 - $200,000 in revenue.", "not stated"), ("", "not stated")])

# Signs that the posting is gone
table(lambda v: codes(run(http_status=v[0], in_board_list=v[1], in_complete_list=v[2])), [
    ((404, False, True), ["DEAD"]), ((404, False, False), ["ONE_SIGNAL"]), ((404, True, True), ["ONE_SIGNAL"]),
    ((404, None, None), ["ONE_SIGNAL"]), ((200, False, True), ["ONE_SIGNAL"]), ((None, False, False), ["ONE_SIGNAL"]),
    ((200, True, False), []), ((500, None, None), []), ((None, None, None), [])])

for path in sorted((HERE / "dev").glob("D*.json")):
    record = json.loads(path.read_text())
    result = screen(record, PERSONA)
    check_shape(record, result)
    print(path.stem, result["decision"], ",".join(codes(result)) or "-", "|", record["title"][:45], "|", record["location"], "|",
          result["clearance"]["status"], "|", result["sponsorship"]["status"], "|", result["salary"]["text"])

print(f"\n{count - len(failures)} of {count} checks passed")
print("\n".join(failures))
raise SystemExit(bool(failures))

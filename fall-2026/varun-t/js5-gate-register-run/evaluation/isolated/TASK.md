# Task: write screen.py

Work only with files in this folder. Do not read anything outside it, do not use the network. Implement POLICY.md exactly; do not add rules. Python 3.13, standard library, one file `screen.py` under about 230 lines, readable by a student, deterministic. Import `engine` (the unchanged JS3 filter; do not edit it; call `engine.score({"title":..., "description":...})`, threshold 5).

Interface:

    def screen(record: dict, persona: dict) -> dict

`record` has the fields seen in dev/D*.json. `description_text` is plain text: lines starting `## ` are the board's own section headings, `- ` are bullets, and some postings have headings as ordinary short lines. It may be empty. `http_status` is the detail-page status or null if not requested. `in_board_list` is true/false/null (null = list not fetched). `in_complete_list` is true only when the fetched list is known to be complete; an incomplete list can still say a posting is present, but absence from it proves nothing beyond one sign.

Return:

    {"decision": "KEEP"|"SKIP"|"DEFER",
     "reasons": [{"code", "result", "field", "quote", "note"}],   # every rule that fired; all of them, in table order
     "js3_score": int,
     "sponsorship": {"status": "offered"|"refused"|"unknown", "quote": str|null},
     "clearance": {"status": one of the five policy values, "quote": str|null},
     "salary": {"stated": bool, "quote": str|null, "text": the exact range as written, or "not stated"},
     "warnings": ["SPONSORSHIP UNVERIFIED"] or []}

Rules for evidence: every non-null `quote` must be a verbatim substring of the named string field (a whole line or sentence is best). For non-string fields, quote is str(value). If something is absent, quote is null and note says "I cannot tell" plus what was searched.

Salary: an earlier version discarded any sentence shared by many postings before looking for pay, and so missed real ranges. Do not discard shared text. Ranges look like "$135,000 - $200,000/year", "$135,000- $200,000/year", "$115,200—$194,400 USD". Funding rounds or revenue figures are not salaries.

Think about: negation, "beneficial, but not necessary", words like "sponsor" in non-visa senses (executive sponsor), "react" as a verb, equal-opportunity text mentioning citizenship, multi-location strings where one is in the US, US state abbreviations versus country codes, "N/A", a year count that is not an experience minimum, ranges such as "2-5 years" (the minimum is 2), and clearance wording in a non-"Require" section.

Also write `dev_test.py` with your own small tests, run them, run screen() over all dev records, and look for mistakes against the POLICY only. Finish with a short NOTES.md listing policy ambiguities you met and how you resolved each, and known weaknesses. Run python as `python3 -B file.py`.

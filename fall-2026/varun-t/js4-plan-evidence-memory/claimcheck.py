"""Summary claim checker (PLAN section 13; steps S11 and SR4).

Deliberately simpler than the verifier and written separately: it imports NOTHING from verifier.py,
worker.py or fetch.py (test T36 scans for that). It re-reads source bytes itself and passes a claim
only if every check below holds. Free text without a claim record fails.
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path

REQUIRED = ("claim_id", "posting_id", "dimension", "assertion", "locator", "quote", "run_kind")
KEYWORD = {  # assertion -> text the quote must contain (case-insensitive); None = no keyword rule
    "offered": "sponsor", "not_offered": "sponsor", "required": "work", "preferred": "work",
}
CANNOT_TELL = "cannot_tell"


def _n1(text, html_field):
    s = str(text)
    if html_field:
        s = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s)))
    s = unicodedata.normalize("NFC", s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def _amounts(text):
    """Own number parser: accepts $135,000 / 135000 / 135,000.00 alike."""
    out = []
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", text):
        try:
            f = float(m.group(0).replace(",", ""))
        except ValueError:
            continue
        out.append(int(f) if f == int(f) else f)
    return out


def _ranges(text):
    """Own parser for stated ranges: 'A - B', 'A to B' with optional $ and thousands commas. Returns [(low, high)]."""
    out = []
    for m in re.finditer(r"\$?\s?(\d[\d,]*(?:\.\d+)?)\s*(?:-|\u2013|\u2014|to)\s*\$?\s?(\d[\d,]*(?:\.\d+)?)", text):
        try:
            lo, hi = (float(m.group(i).replace(",", "")) for i in (1, 2))
        except ValueError:
            continue
        out.append((int(lo) if lo == int(lo) else lo, int(hi) if hi == int(hi) else hi))
    return out


def _sha(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


def _all_records(doc):
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for key in ("jobs", "records"):
            if isinstance(doc.get(key), list):
                return doc[key]
        return [doc]
    return []


def _walk(rec, pointer):
    cur = rec
    for part in pointer.lstrip("/").split("/") if pointer else []:
        part = part.replace("~1", "/").replace("~0", "~")
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def _is_html(pointer):
    return pointer.rstrip("/").split("/")[-1] in ("additional", "description", "descriptionBody", "opening", "content")


def check_claim(claim, roots, trusted=None):
    """Return {"claim_id", "result": PASS|FAIL, "problems": [...]}. roots = {"project": dir, "run": dir}.

    trusted: optional {source_file: sha256} the checker trusts (manifest / capture log). When given, the
    locator's own hash must also equal it.
    """
    problems = []
    cid = claim.get("claim_id") if isinstance(claim, dict) else None
    if not isinstance(claim, dict) or any(k not in claim for k in REQUIRED):
        return {"claim_id": cid, "result": "FAIL", "problems": ["claim record is missing required fields (free text is not a claim)"]}
    if claim["assertion"] == CANNOT_TELL:
        ok = claim["locator"] is None and claim["quote"] is None
        return {"claim_id": cid, "result": "PASS" if ok else "FAIL", "problems": [] if ok else ["a cannot_tell claim must carry no locator or quote"]}
    loc, quote = claim["locator"], claim["quote"]
    if not isinstance(loc, dict) or not quote:
        return {"claim_id": cid, "result": "FAIL", "problems": ["SUPPORTED or CONTRADICTED claims need a locator and a quote"]}
    try:
        kind = loc["source_kind"]
        # the claim's posting id must be the posting whose record it cites (binding to the posting ID); fixtures are exempt
        if kind != "synthetic" and str(claim["posting_id"]).split(":", 1)[-1] != str(loc["record_id"]):
            return {"claim_id": cid, "result": "FAIL", "problems": ["claim is about posting %s but cites record %s" % (claim["posting_id"], loc["record_id"])]}
        base = Path(roots["project"] if kind in ("snapshot", "synthetic") else roots["run"]).resolve()
        path = (base / loc["source_file"]).resolve()
        if base not in path.parents:
            return {"claim_id": cid, "result": "FAIL", "problems": ["source file is outside its root"]}
        actual = _sha(path)
        if actual != loc["source_sha256"]:
            problems.append("source file hash differs from the hash in the claim")
        if trusted is not None and trusted.get(loc["source_file"]) not in (None, actual):
            problems.append("source file hash differs from the trusted manifest / capture log")
        records = [r for r in _all_records(json.loads(path.read_text(encoding="utf-8")))
                   if isinstance(r, dict) and str(r.get("id")) == str(loc["record_id"])]
        if len(records) != 1:
            return {"claim_id": cid, "result": "FAIL", "problems": problems + ["record id matched %d records, must be exactly 1" % len(records)]}
        value = _walk(records[0], loc["field_path"])
    except (KeyError, IndexError, ValueError, OSError, TypeError) as exc:
        return {"claim_id": cid, "result": "FAIL", "problems": problems + ["locator cannot be resolved: %s" % exc]}
    text = _n1(value, _is_html(loc["field_path"])) if isinstance(value, str) else str(value)
    q = _n1(quote, False)
    if not isinstance(value, str):
        if q != text:
            problems.append("quote differs from the scalar field value")
    elif q not in text:
        problems.append("quote does not occur in the cited field of the cited record")
    elif len(q) < 8 and q != text:
        problems.append("quote shorter than 8 characters and not the whole field")
    keyword = KEYWORD.get(claim["assertion"])
    if keyword and keyword not in q.lower():
        problems.append("quote lacks the keyword %r that the assertion needs" % keyword)
    if claim["dimension"] == "remote" and claim.get("extra_kind") != "description_text" and claim["assertion"] in ("remote", "hybrid", "onsite"):
        if claim["locator"]["field_path"] == "/workplaceType" and q != claim["assertion"]:
            problems.append("assertion differs from the structured workplaceType value")
    if claim["assertion"] == "live_at_fetch" and q != "200":
        problems.append("live_at_fetch needs HTTP status 200 in the quote")
    if claim["assertion"] == "not_found_at_fetch" and q not in ("404", "410"):
        problems.append("not_found_at_fetch needs HTTP status 404 or 410 in the quote")
    nums = claim.get("numbers")
    if nums:
        # the claimed low AND high must be a range the quote states, as a pair; numbers that merely appear elsewhere do not count
        pair = (nums.get("low"), nums.get("high"))
        in_quote, in_field = _ranges(q), _ranges(text)
        if pair not in in_quote:
            problems.append("claimed low=%s high=%s is not a range stated in the quote (quote says %s)" % (pair[0], pair[1], in_quote or "no range"))
        elif pair not in in_field:
            problems.append("claimed low=%s high=%s is not a range stated in the cited field" % pair)
    return {"claim_id": cid, "result": "FAIL" if problems else "PASS", "problems": problems}


def check_claims(claims, roots, trusted=None):
    return [check_claim(c, roots, trusted) for c in claims]

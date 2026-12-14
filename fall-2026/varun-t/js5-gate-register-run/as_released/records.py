"""Turn saved or fetched job-board records into posting records (APPROVAL.md section 2).

Fields beyond the policy's list: commitment (the internship rule needs it), in_complete_list (the DEAD
rule needs it) and source. All are inside the hash.
"""
import html
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

RUN = "evidence/run-20261203T235335569519Z/raw"
SNAPSHOT = {"GitLab": "data/raw/00.json", "Stripe": "data/raw/01.json", "Palantir": "data/raw/02.json"}


def html_text(s):
    """HTML to plain lines: headings become '## ', list items become '- '."""
    s = html.unescape(s or "")
    s = re.sub(r"(?i)<h[1-6][^>]*>", "\n## ", s)
    s = re.sub(r"(?i)<li[^>]*>", "\n- ", s)
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|h\d|ul|ol|li)>", "\n", s)
    return tidy(html.unescape(re.sub(r"<[^>]+>", "", s)))


def tidy(s):
    s = re.sub(r"[ \t]+", " ", (s or "").replace("\xa0", " "))
    return "\n".join(x.strip() for x in s.splitlines() if x.strip())


def make(company, raw, http_status=None, in_list=None, complete=None, fetched_at=None, source=""):
    """One posting record from one raw job-board record."""
    cat, loc = raw.get("categories") or {}, raw.get("location")
    if company == "Palantir":
        parts = ["## Description", tidy(raw.get("descriptionPlain"))]
        for x in raw.get("lists") or []:
            parts += ["## " + html_text(x.get("text")).lstrip("# "), html_text(x.get("content"))]
        parts += ["## Additional", tidy(raw.get("additionalPlain"))]
        text = "\n".join(p for p in parts if p)
    else:
        text = html_text(raw.get("content"))
    return {
        "posting_id": str(raw["id"]), "company": company,
        "title": (raw.get("title") or raw.get("text") or "").strip(),
        "location": (loc or {}).get("name") if isinstance(loc, dict) else cat.get("location"),
        "workplace_type": raw.get("workplaceType"), "commitment": cat.get("commitment"),
        "url": raw.get("absolute_url") or raw.get("hostedUrl"), "description_text": text,
        "http_status": http_status, "in_board_list": in_list, "in_complete_list": complete,
        "fetched_at": fetched_at, "source": source,
    }


def _rows(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    return doc if isinstance(doc, list) else doc["jobs"]


def from_js4(js4, posting_id):
    """Best saved record: detail capture, then the 2026-12-03 list, then the 2026-11-10 snapshot."""
    js4 = Path(js4)
    for company, snap in SNAPSHOT.items():
        board = js4 / RUN / company.lower()
        lst = board / "list.capture"
        listed = {str(r["id"]): r for r in _rows(lst)} if lst.exists() else None
        raw, src = None, None
        if listed and posting_id in listed:
            raw, src = listed[posting_id], lst
        if raw is None or company == "GitLab":
            hit = next((r for r in _rows(js4 / snap) if str(r["id"]) == posting_id), None)
            if hit is not None and raw is None:
                raw, src = hit, js4 / snap
        meta_path, status, at = board / (posting_id + ".meta.json"), None, None
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            status, at = meta["status"], meta["fetched_at"]
            if status == 200:
                src = board / (posting_id + ".capture")
                raw = json.loads(src.read_text(encoding="utf-8"))
        if raw is None:
            continue
        in_list = None if listed is None else posting_id in listed
        # JS4: a Palantir list never proves completeness; the GitLab list matched the board's own total.
        complete = None if listed is None else company == "GitLab"
        return make(company, raw, status, in_list, complete, at, "JS4 " + str(src.relative_to(js4)))
    raise KeyError(posting_id)


if __name__ == "__main__":  # python3 -B records.py <js4-folder>  -> evaluation/records/Pxx.json
    here = Path(__file__).resolve().parent
    for line in (here / "evaluation/posting_ids.txt").read_text().splitlines():
        ref, pid = line.split()
        rec = from_js4(Path(sys.argv[1]).expanduser(), pid)
        out = here / "evaluation/records" / (ref + ".json")
        out.write_text(json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print("records written")

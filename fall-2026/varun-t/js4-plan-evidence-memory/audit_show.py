"""Blind audit viewer: prints the RAW evidence for one posting so the owner can form their own judgement.

Offline and read-only. It shows NO verifier verdicts. Usage:
    python3 -B audit_show.py <run_dir> <gitlab|palantir> <posting_id>
Posting text is untrusted: control characters are escaped before printing.
"""
import sys

sys.dont_write_bytecode = True

import json
import re
from pathlib import Path

from common import SNAPSHOT_FILE, load_json, n1, read_lines, records_in, rid, text_fields, sentences

TOPICS = {  # broad keyword searches (a superset of the verifier's patterns, so the viewer does not steer you)
    "remote / location policy": r"remote|hybrid|on[- ]?site|in[- ]person|in[- ]office|work from|relocat",
    "work authorization": r"authori[sz]|right to work|eligib|citizen|clearance|work permit|legally",
    "sponsorship": r"sponsor|visa|immigration",
    "pay": r"\$|salary|compensation|pay range|per year|annual|hourly",
}


def esc(text, limit=400):
    s = "".join(c if (c == "\n" or 32 <= ord(c)) and ord(c) != 127 else "\\x%02x" % ord(c) for c in str(text))
    return s if len(s) <= limit else s[:limit] + "...[+%d chars]" % (len(s) - limit)


def main(argv):
    if len(argv) != 4 or argv[2] not in ("gitlab", "palantir"):
        print(__doc__)
        return 2
    run, worker, ident = Path(argv[1]), argv[2], argv[3]
    root = Path(__file__).resolve().parent
    cap = run / "raw" / worker / ("%s.capture" % ident)
    meta = run / "raw" / worker / ("%s.meta.json" % ident)
    print("== posting %s (%s)" % (ident, worker))
    if meta.exists():
        m = load_json(meta)
        print("HTTP: status=%s reason=%s fetched_at=%s bytes=%s attempts=%s" % (m["status"], m["reason"], m["fetched_at"], m["bytes"], m["attempts"]))
        print("      response file: %s  meta file: %s" % (cap if cap.exists() else "(no body saved)", meta))
    snap_ids = set(load_json(run / "snapshot_ids.json")[worker])
    list_file = run / "raw" / worker / "list.capture"
    live_ids = {rid(r) for r in records_in(json.loads(list_file.read_text()))} if list_file.exists() else set()
    lc = load_json(run / ("listcheck.%s.json" % worker))
    print("in the preserved snapshot (%s): %s" % (SNAPSHOT_FILE[worker], ident in snap_ids))
    print("in the live list captured in this run (%s): %s   [list COMPLETE=%s; reasons=%s]" % (list_file, ident in live_ids, lc["complete"], lc["reasons"]))
    rec = None
    if cap.exists():
        rec = json.loads(cap.read_text())
        print("\n-- structured fields (live response)")
        keys = ("id", "title", "location", "first_published", "updated_at") if worker == "gitlab" else ("id", "text", "categories", "workplaceType", "country", "createdAt")
        for k in keys:
            print("  %-16s %s" % (k, esc(json.dumps(rec.get(k), ensure_ascii=False))))
    else:
        snap = next((r for r in records_in(load_json(root / SNAPSHOT_FILE[worker])) if rid(r) == ident), None)
        print("\n-- no live body was saved for this id; the preserved snapshot record shows:")
        if snap:
            for k in (("id", "title", "location", "first_published") if worker == "gitlab" else ("id", "text", "categories", "workplaceType", "createdAt")):
                print("  %-16s %s" % (k, esc(json.dumps(snap.get(k), ensure_ascii=False))))
    for label, rec_, where in (("live response", rec, cap),):
        if rec_ is None:
            continue
        fields = text_fields(rec_, worker)
        print("\n-- free-text fields in the %s: %s" % (label, ", ".join(p for p, _ in fields) or "none"))
        for topic, pattern in TOPICS.items():
            hits = [(p, s) for p, t in fields for s in sentences(t) if re.search(pattern, s, re.I)]
            print("\n-- sentences matching the broad keyword search for: %s  (%d)" % (topic, len(hits)))
            for p, s in hits[:12]:
                print("   [%s] %s" % (p, esc(s)))
            if len(hits) > 12:
                print("   ... %d more" % (len(hits) - 12))
    print("\n(no verifier verdicts are shown by this tool; judge first, then compare with reports/audit-package-claims-*.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Build the human evaluation worksheet from saved JS4 evidence (offline, read-only on JS4).

Usage:  python3 -B evaluation/build_worksheet.py <path-to-js4-project>

One extraction rule for every posting: identity fields, what the saved network records say,
and section text copied verbatim. It prints no score, verdict, label or selection reason.
It never writes human_labels.csv once that file exists.
"""
import csv, hashlib, html, json, re, sys
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
RUN = "evidence/run-20261203T235335569519Z"
IDS = {
    "gitlab": ["8698330002", "8911684002", "8922249002"],
    "palantir": ["2da4be12-bc7a-4950-87db-e9d68d955ff7", "71ed917e-850a-484b-9454-fa66bdf24540",
                 "c44510a1-9537-4c52-ae81-51546979fe47", "29630180-0f10-4826-801f-12e226d3c7f1",
                 "3b4ae28e-c4f2-4654-83b4-64366bfe72fa", "2458ba08-de79-4e8f-b553-060f9568727e",
                 "53fb4c05-f949-4146-a046-5c063c36a628", "15844944-fb69-4b57-9531-e988650b20c6",
                 "774cf5c9-bf6a-4d77-bf60-d50ef1beb1a0", "d2a87a1d-63f4-4dcd-b0d0-f6be91fed4d3"],
    "stripe": ["8301936"],
}
SNAP = {"gitlab": "data/raw/00.json", "stripe": "data/raw/01.json", "palantir": "data/raw/02.json"}


def text(s):
    s = html.unescape(s or "")
    s = re.sub(r"(?i)<li[^>]*>", "\n- ", s)
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|h\d|ul|ol|li)>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", s)).strip()


def jobs(doc):
    return doc if isinstance(doc, list) else doc["jobs"]


AUTH = re.compile(r"authori[sz]ed to work|work authori[sz]ation|right to work|eligible to work|sponsor|\bvisas?\b|citizen|permanent resident|clearance", re.I)


def quote(s):
    return "\n".join("> " + x.strip() for x in s.splitlines() if x.strip())


def collect(js4, board, pid):
    """Return facts and the best saved record: detail capture, then list capture, then snapshot."""
    snap_path, lst = js4 / SNAP[board], js4 / RUN / "raw" / board / "list.capture"
    snap = next((r for r in jobs(json.loads(snap_path.read_text())) if str(r["id"]) == pid), None)
    facts, rec, src = [], snap, snap_path
    facts.append(("In the 2026-11-10 snapshot", "yes" if snap else "no"))
    if lst.exists():
        listed = jobs(json.loads(lst.read_text()))
        row = next((r for r in listed if str(r["id"]) == pid), None)
        facts.append(("In the board list fetched 2026-12-03", "%s (list held %d postings)" % ("yes" if row else "no", len(listed))))
        if row:
            rec, src = row, lst
    else:
        facts.append(("In the board list fetched 2026-12-03", "this board was not fetched"))
    meta = js4 / RUN / "raw" / board / (pid + ".meta.json")
    if meta.exists():
        m = json.loads(meta.read_text())
        facts.append(("Detail page request", "HTTP %s at %s" % (m["status"], m["fetched_at"])))
        if m["status"] == 200:
            src = meta.with_name(pid + ".capture")
            rec = json.loads(src.read_text())
    else:
        facts.append(("Detail page request", "not made"))
    return facts, rec, src


def main(js4):
    items = [(b, i) for b, ids in IDS.items() for i in ids]
    items.sort(key=lambda x: hashlib.sha256(x[1].encode()).hexdigest())  # neutral, reproducible order
    doc, rows = [(OUT / "worksheet_header.md").read_text().rstrip()], []
    for n, (board, pid) in enumerate(items, 1):
        ref = "P%02d" % n
        facts, r, src = collect(js4, board, pid)
        cat, loc = r.get("categories") or {}, r.get("location")
        title = (r.get("title") or r.get("text")).strip()
        created = r.get("first_published") or (datetime.fromtimestamp(r["createdAt"] / 1000, timezone.utc).date().isoformat() if r.get("createdAt") else "not stated")
        head = [("Company", board.capitalize().replace("Gitlab", "GitLab")), ("Title", title),
                ("Location field", (loc or {}).get("name") if isinstance(loc, dict) else cat.get("location")),
                ("Workplace type field", r.get("workplaceType") or "field absent"),
                ("Commitment field", cat.get("commitment") or "field absent"),
                ("Published/created", created)] + facts
        sections = []
        if board == "palantir":
            sections.append(("Description", text(r.get("descriptionPlain"))))
            sections += [(text(x["text"]), text(x["content"])) for x in r.get("lists") or []]
            sections.append(("Additional", text(r.get("additionalPlain"))))
            shown = sections[1:-1] or sections[:1]
        else:
            full = text(r.get("content"))
            sections.append(("Description", full))
            m = re.search(r"(?s)What you.ll do.*?(?=About the team)", full)
            shown = [("What you'll do / What you'll bring", m.group(0))] if m else []
        money = [l.strip() for _, s in sections for l in s.splitlines() if re.search(r"\$\s?\d", l)]
        auth = [x for _, s in sections for l in s.splitlines() for x in re.split(r"(?<=[.!?])\s+", l) if AUTH.search(x)]
        rel = src.relative_to(js4)
        sha = hashlib.sha256(src.read_bytes()).hexdigest()
        table = "\n".join(["| Field | Saved value |", "|---|---|"] + ["| %s | %s |" % (k, v) for k, v in head])
        prov = "Source: JS4 `%s`, record `%s`, file SHA-256 `%s`" % (rel, pid, sha)
        body = "\n\n".join("%s\n%s" % (h.upper(), s) for h, s in sections if s) or "No description text exists in the saved record."
        (OUT / "evidence" / (ref + ".txt")).write_text("%s  %s\n%s\n\n%s\n\n%s\n" % (ref, title, prov, "\n".join("%s: %s" % kv for kv in head), body))
        doc += ["\n---\n\n## %s\n\n%s\n" % (ref, table)]
        doc += ["**%s** (verbatim)\n\n%s\n" % (h, quote(s)) for h, s in shown if s]
        if not any(s for _, s in sections):
            doc += ["No description text exists in the saved record.\n"]
        doc += ["**Lines containing a dollar amount** (verbatim)\n\n%s\n" % (quote("\n".join(money)) or "None found in the saved text.")]
        doc += ["**Sentences containing a work-authorization, sponsorship, citizenship or clearance term** (verbatim; same term list for every posting)\n\n%s\n" % (quote("\n".join(auth)) or "None found in the saved text.")]
        doc += ["Full saved text: [`evidence/%s.txt`](evidence/%s.txt). %s\n" % (ref, ref, prov)]
        rows.append([ref, pid] + [""] * 5)
    labels = OUT / "human_labels.csv"
    if labels.exists():  # shown only after all evidence; never edited here
        done = [x for x in csv.DictReader(labels.open()) if x["label"]]
        if done:
            keep = sum(x["label"] == "KEEP" for x in done)
            skip = sum(x["label"] == "SKIP" for x in done)
            doc += ["\n---\n\n" + (OUT / "labels_note.md").read_text().rstrip() + "\n\n| Posting | Owner's label |\n|---|---|"]
            doc += ["| %s | %s |" % (x["ref"], x["label"]) for x in done]
            doc += ["\n%d postings: %d KEEP, %d SKIP, %d DEFER. **Human** skip rate: %d/%d = %.2f%%. The agent's skip rate has not been measured." % (
                len(done), keep, skip, len(done) - keep - skip, skip, len(done), 100 * skip / len(done))]
    (OUT / "WORKSHEET.md").write_text("\n".join(doc) + "\n")
    if not labels.exists():
        with labels.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["ref", "posting_id", "label", "reason_in_my_words", "evidence_quote", "confidence", "minutes"])
            w.writerows(rows)
    print("wrote", len(rows), "postings")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser().resolve())

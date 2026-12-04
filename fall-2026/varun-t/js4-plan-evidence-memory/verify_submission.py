"""Offline submission verifier: commit history, approved hashes, inherited-file integrity, evidence integrity, document references,
and a scan for credentials, personal files, caches and lock files. Writes reports/final-verification.md. No network.

Usage: python3 -B verify_submission.py
Exit code 0 only if every hard check passes. Items marked INFO / EXCLUDE are for the owner's attention, not failures.
"""
import sys

sys.dont_write_bytecode = True

import glob
import json
import re
import subprocess
from pathlib import Path

from common import load_json, read_lines, sha256_file

ROOT = Path(__file__).resolve().parent
RUN = "evidence/run-20261203T235335569519Z"
EXPECTED_COMMITS = [("ad08d6e", "Preserve JS3 starting point for JS4"), ("e4cd0be", "Draft JS4 plan before review"), ("15af60f", "Record Claude critical review of JS4 plan v1.0"),
                    ("af63dc1", "Finalize reviewed JS4 plan and premortem before implementation"), ("8dd39ba", "Add owner-approved budgets.json for JS4 plan v1.1"),
                    ("03aa188", "Record owner approval for JS4 plan v1.1"), ("d777383", "Implement JS4 evidence verification, versioned memory and two-worker agent"),
                    ("8d000bb", "Record offline JS4 test evidence, failure-phase results and premortem outcomes"), ("1f7b677", "Record live JS4 run evidence, seeded replay and human audit package"),
                    ("b847fbe", "Add AI-assisted audit of the nine selected postings (not a human audit)")]
APPROVED = {"PLAN.md": "5ed6a867c781ff1689ab64a328bf7553856ed29f", "budgets.json": "28d0a01c1596cc1a4b1710bbc11d9c29d3d92f4b", "reviews/approval.md": "664f68d1838254b1a3a95223153c51fe38e42b4f"}
INHERITED = ["engine.py", "FILTER.md", "test_engine.py", ".gitignore", "data"]
EXCLUDED_ON_PURPOSE = {"reviews/human-audit.md"}  # named in the checklist precisely so that it is NOT submitted; it is untracked
EXTERNAL_HASHES = {"541c81d"}  # the JS2 commit named in FILTER.md; it lives in the owner's JS2 repository, not in this one
DOCS = ["README.md", "SOURCES.md", "FRICTIONAL.md", "SIGNOFF.md", "SUBMISSION_CHECKLIST.md", "README_JS4.md"]
JUNK = re.compile(r"(__pycache__|\.pyc$|\.DS_Store|(^|/)\.env|\.lock$|\.log$|\.tmp|\.swp$|\.claude|(^|/)private/|\.pem$|\.key$|id_rsa|\.zip$)", re.I)
PERSONAL_NAME = re.compile(r"(resume|(^|[/_.-])cv([/_.-]|$)|transcript|curriculum)", re.I)
SECRETS = {"private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "AWS access key": r"AKIA[0-9A-Z]{16}", "OpenAI-style key": r"sk-[A-Za-z0-9]{20,}", "GitHub token": r"gh[pousr]_[A-Za-z0-9]{30,}",
           "Slack token": r"xox[baprs]-[A-Za-z0-9-]{10,}", "bearer token": r"Bearer\s+[A-Za-z0-9._-]{20,}", "key/password assignment": r"(?i)\b(?:api[_-]?key|secret|passwd|password|access[_-]?token)\b\s*[:=]\s*['\"]?[A-Za-z0-9/+_-]{8,}"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def git(*a):
    r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def main():
    checks, infos = [], []
    ok = lambda name, cond, note="": checks.append((name, bool(cond), note))
    # 1 history
    rc, log = git("log", "--format=%h %s")
    have = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in log.splitlines()}
    for h, subj in EXPECTED_COMMITS:
        ok("commit %s present with the expected message" % h, have.get(h) == subj, "" if have.get(h) == subj else "found %r" % have.get(h))
    order = [l.split(" ", 1)[0] for l in log.splitlines()][::-1]
    ok("the ten expected commits appear in the expected order", [h for h in order if h in dict(EXPECTED_COMMITS)] == [h for h, _ in EXPECTED_COMMITS])
    ok("premortem commit af63dc1 is an ancestor of HEAD", git("merge-base", "--is-ancestor", "af63dc1", "HEAD")[0] == 0)
    rc, br = git("branch", "-a", "--format=%(refname)")
    ok("history has exactly one branch (master) and no remotes, tags, stashes or notes", br.split() == ["refs/heads/master"] and git("remote")[1] == "" and git("tag")[1] == "" and git("stash", "list")[1] == "" and git("notes", "list")[1] == "")
    idents = sorted(set(git("log", "--all", "--format=%an <%ae> | %cn <%ce>")[1].splitlines()))
    domains = sorted({m for i in idents for m in re.findall(r"@([A-Za-z0-9.-]+)>", i)})
    infos.append("Git history carries %d distinct author/committer identity line(s) with e-mail domain(s) %s: the owner's own git identity, including a **personal e-mail address**, is embedded in every commit. It is kept (rewriting would change every commit hash that the documents cite); the owner decides whether that is acceptable to submit." % (len(idents), ", ".join(domains) or "none"))
    # 2 approved hashes
    for f, blob in APPROVED.items():
        ok("%s blob in HEAD equals the approved/recorded hash" % f, git("rev-parse", "HEAD:" + f)[1] == blob, git("rev-parse", "HEAD:" + f)[1][:12])
        ok("%s working file equals the HEAD blob" % f, git("hash-object", f)[1] == blob)
    ap = (ROOT / "reviews/approval.md").read_text()
    ok("approval.md records the PLAN.md and budgets.json blob hashes that are still current", APPROVED["PLAN.md"] in ap and APPROVED["budgets.json"] in ap and "Plan version: 1.1" in ap)
    ok("PLAN.md unchanged since the premortem commit af63dc1", git("diff", "--quiet", "af63dc1", "HEAD", "--", "PLAN.md")[0] == 0)
    ok("premortem result fields in PLAN.md are still blank", ap is not None and (ROOT / "PLAN.md").read_text().count("`____`") >= 6)
    # 3 inherited files
    for f in INHERITED:
        ok("inherited %s unchanged since ad08d6e" % f, git("diff", "--quiet", "ad08d6e", "HEAD", "--", f)[0] == 0)
    ok("inherited files have no uncommitted changes", git("status", "--porcelain", "--", *INHERITED)[1] == "")
    # 4 evidence integrity
    ok("evidence directory unchanged since the live-evidence commit 1f7b677", git("diff", "--quiet", "1f7b677", "HEAD", "--", "evidence")[0] == 0)
    bad = []
    for w in ("gitlab", "palantir"):
        for l in read_lines(ROOT / RUN / "raw" / w / "captures.jsonl"):
            for f, h in ((l.get("capture_file"), l.get("capture_sha256")), (l["meta_file"], l["meta_sha256"])):
                if f and sha256_file(ROOT / RUN / f) != h:
                    bad.append(f)
    ok("every captured response and meta file matches its recorded SHA-256", not bad, "%d mismatches" % len(bad))
    ok("notes.json matches the hash recorded at survival-check time", sha256_file(ROOT / RUN / "notes.json") == load_json(ROOT / RUN / "survival.json")["notes_sha256"])
    ok("run marker is COMPLETE", load_json(ROOT / RUN / "COMPLETE")["status"] == "COMPLETE")
    ok("human audit template is unchanged since its commit and still blank", git("diff", "--quiet", "1f7b677", "HEAD", "--", "reviews/human-audit-template.md")[0] == 0 and (ROOT / "reviews/human-audit-template.md").read_text().count("`____`") >= 150)
    ok("AI-assisted audit judgements file unchanged since the audit commit b847fbe", sha256_file(ROOT / "reviews/ai-assisted-audit-judgements.json") == "4ac6a15983b36c923660f7aa8f703b715164ca1a166b190602086a45cf81b921")
    # 5 document references
    tracked = set(git("ls-files")[1].splitlines())
    POSTING_IDS = {i for ids in load_json(ROOT / RUN / "snapshot_ids.json").values() for i in ids}  # a quoted 8-hex token may be a posting-id prefix, not a commit
    unresolved, commits, checked = [], [], 0
    for d in DOCS:
        if not (ROOT / d).exists():
            unresolved.append((d, "(document missing)"))
            continue
        text = re.sub(r"```.*?```", "", (ROOT / d).read_text(), flags=re.S)  # command blocks are not references
        for tok in sorted(set(re.findall(r"`([^`\n]+)`", text))):
            if re.fullmatch(r"[0-9a-f]{7,40}", tok) and not tok.isdigit():
                checked += 1
                if tok not in EXTERNAL_HASHES and not any(i.startswith(tok) for i in POSTING_IDS) and git("cat-file", "-t", tok)[0] != 0:
                    commits.append((d, tok))
                continue
            if re.search(r"[<>*{}()=\s:$|,\"']|\.\.\.", tok) and "*" not in tok:
                continue
            if tok.startswith(("http", "-", "python", "git ", "JS4_")) or "/" not in tok and not re.search(r"\.(md|py|json|jsonl|txt|capture)$", tok):
                continue
            if tok.endswith(("<id>", "<seed>")) or tok in EXCLUDED_ON_PURPOSE:
                continue
            checked += 1
            if tok.startswith("raw/"):
                cands = [RUN + "/" + tok]  # relative to the run directory
            elif "/" not in tok:
                cands = [pre + tok for pre in ("", RUN + "/", "data/raw/", "reports/", "reviews/", "tests/")]  # a bare file name
            else:
                cands = [tok]
            found = False
            for c in cands:
                if "*" in c:
                    found = found or bool([g for g in glob.glob(str(ROOT / c)) if str(Path(g).relative_to(ROOT)) in tracked])
                else:
                    found = found or c in tracked or any(t.startswith(c.rstrip("/") + "/") for t in tracked)
            if not found:
                unresolved.append((d, tok))
    ok("every path and glob mentioned in the final documents exists and is tracked (%d tokens checked)" % checked, not unresolved, "; ".join("%s: %s" % u for u in unresolved[:12]))
    ok("every commit/blob hash quoted in the final documents exists", not commits, "; ".join("%s: %s" % u for u in commits[:8]))
    # 6 required final files and test outputs
    for f in ["README.md", "SOURCES.md", "FRICTIONAL.md", "SIGNOFF.md", "SUBMISSION_CHECKLIST.md", "PLAN.md", "budgets.json", "reviews/ai-assisted-audit.md", "reviews/human-audit-template.md"]:
        ok("%s exists and is tracked or about to be committed" % f, (ROOT / f).exists())
    for f, needle in (("reports/final-test-output-js4-failure-phase.txt", "OK"), ("reports/final-test-output-js3-inherited.txt", "OK")):
        p = ROOT / f
        txt = p.read_text() if p.exists() else ""
        ok("%s exists and ends in OK" % f, bool(re.search(r"^OK\s*$", txt, re.M)) and "# exit code: 0" in txt)
    # 7 file inventory and sensitive scan over everything that would be submitted (tracked + untracked-not-ignored)
    rc, un = git("ls-files", "--others", "--exclude-standard")
    untracked = [u for u in un.splitlines() if u]
    junk = [f for f in tracked if JUNK.search(f)]
    ok("no cache, lock, log, environment, key or zip file is tracked", not junk, "; ".join(junk[:6]))
    personal = [f for f in tracked if PERSONAL_NAME.search(f)]
    ok("no tracked file name suggests a resume, CV or private transcript", not personal, "; ".join(personal[:6]))
    hits = {k: [] for k in SECRETS}
    emails, abs_paths, owner_mail = {}, [], []
    for f in sorted(tracked):
        p = ROOT / f
        if f == "reports/final-verification.md" or not p.is_file() or p.stat().st_size > 20_000_000:
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for k, rx in SECRETS.items():
            if re.search(rx, t):
                hits[k].append(f)
        found = {e for e in EMAIL.findall(t) if not e.startswith("pw@") and not re.search(r"(evil\.example|example\.invalid|\.invalid$|@example\.(com|org|net)$)", e)}  # reserved example domains are not real addresses
        if found:
            emails[f] = sorted(found)
        if "/Users/" in t:
            abs_paths.append(f)
        if re.search(r"[A-Za-z0-9._%+-]+@northeastern\.edu", t, re.I):
            owner_mail.append(f)
    for k, fs in hits.items():
        ok("no %s in any tracked file" % k, not fs, "; ".join(fs[:5]))
    ok("the owner's email address does not appear in any tracked file", not owner_mail, "; ".join(owner_mail[:5]))
    third = {f: m for f, m in emails.items() if f.startswith(("evidence/", "data/", "reports/audit-package", "reports/provenance"))}
    other = {f: m for f, m in emails.items() if f not in third}
    ok("no e-mail address appears outside third-party posting text (evidence/, data/)", not other, "; ".join("%s: %s" % (f, m[:2]) for f, m in list(other.items())[:6]))
    infos.append("E-mail-like strings exist inside third-party posting text (evidence/, data/ and reports that quote it) in %d files (addresses are not reproduced here); they are the postings' own public contact text, not the owner's." % len(third))
    infos.append("Absolute local paths (`/Users/...`, which include the local user name) appear in %d tracked files, e.g. %s. They are harmless to run but disclose a local path." % (len(abs_paths), ", ".join(abs_paths[:6])))
    infos.append("The owner's own name appears in `reviews/approval.md` (the owner wrote it) and git author metadata shows the owner's git identity.")
    exclude = [u for u in untracked]
    infos.append("EXCLUDE from any ZIP (untracked, not part of the committed submission): " + (", ".join("`%s`" % u for u in exclude) or "none"))
    sizes = sum((ROOT / f).stat().st_size for f in tracked if (ROOT / f).is_file())
    infos.append("Tracked files: %d, total %.1f MB (evidence/ %.1f MB). The repository's own `.git` is %.1f MB and **must be included in a ZIP**, otherwise 3 tests fail and 1 passes vacuously." % (
        len(tracked), sizes / 1e6, sum((ROOT / f).stat().st_size for f in tracked if f.startswith("evidence/") and (ROOT / f).is_file()) / 1e6, sum(p.stat().st_size for p in (ROOT / ".git").rglob("*") if p.is_file()) / 1e6))
    # report
    n_ok = sum(1 for _, c, _ in checks if c)
    L = ["# Final verification (offline)", "", "Generated by `verify_submission.py`. Every line is computed; none is typed by hand. No network was used.", "",
         "**%d of %d hard checks passed.**%s" % (n_ok, len(checks), "" if n_ok == len(checks) else " **Some failed: see the FAIL rows.**"), "", "| Check | Result | Note |", "|---|---|---|"]
    L += ["| %s | %s | %s |" % (n, "PASS" if c else "**FAIL**", note.replace("|", "/")) for n, c, note in checks]
    L += ["", "## Information for the owner (not pass/fail)", ""] + ["- " + i for i in infos]
    L += ["", "## What this does not verify", "- That the documents' *claims* are true (only that the files and hashes they cite exist); that the human audit was done; that the third-party text may be shared; that nothing sensitive exists in untracked or ignored files outside the repository."]
    (ROOT / "reports" / "final-verification.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:6]))
    for n, c, note in checks:
        if not c:
            print("FAIL:", n, note)
    return 0 if n_ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())

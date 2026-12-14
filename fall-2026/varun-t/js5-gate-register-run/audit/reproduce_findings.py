"""Tries to reproduce the code findings in REVIEW_OUTPUT.md. Offline. Temporary folders, invented approvals, project files only read.

  JS5_CODE=as_released python3 -B -W ignore audit/reproduce_findings.py    the version that released PROP-2
  python3 -B -W ignore audit/reproduce_findings.py                         the post-audit version
"""
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE / "tests")]
from fixtures import T0, World, agent, gate, rec  # sets an invented reviewer name
import cautions
from test_refetch import Fake, Resp, UUID, world

LATER = T0 + timedelta(hours=1)


def ready(**kw):
    w = World(**kw)
    w.propose()
    w.decide()
    return w


def codes(w, run="R1", did="DEC-1"):
    return [c for c, _ in gate.check(w.root, run, did, LATER, w.labels)] or ["would release"]


def say(n, text, got):
    print("F%s  %-92s %s" % (n, text, got))


# 1: the page the owner reads
w = ready()
page = w.run / "proposal.md"
page.write_text(page.read_text().replace("New York, NY", "Fully remote").replace("SPONSORSHIP UNVERIFIED", "SPONSORSHIP CONFIRMED"))
say(1, "proposal.md edited to say something false; gate says:", codes(w))
r = subprocess.run(["sh", str(HERE / "checks/independent_check.sh"), str(w.root), "R1", "DEC-1"], capture_output=True, text=True)
say(1, "same, shell check with a decision id says:", r.stdout.split()[-1])
r = subprocess.run(["sh", str(HERE / "checks/independent_check.sh"), str(w.root), "R1"], capture_output=True, text=True)
say(1, "same, shell check without a decision id says:", r.stdout.split()[-1])

# 2: right approval, wrong run
w = ready()
agent.screen_run(w.root, "R2", w.recs)
w.propose("PROP-2", run="R2")
say(2, "before the mistake, the approval on its own run:", codes(w))
say(2, "release typed with the wrong run:", w.release(run="R2")[1])
say(2, "then the approval on its own, unchanged run:", gate.check(w.root, "R1", "DEC-1", LATER, w.labels))

# 3: permanence
w = ready()
path, original = w.run / "proposal.json", (w.run / "proposal.json").read_bytes()
page, original_page = w.run / "proposal.md", (w.run / "proposal.md").read_bytes()
w.edit("runs/R1/proposal.json", lambda p: p.update(reason="changed"))
say("3a", "changed proposal, seen by check() only:", codes(w))
path.write_bytes(original)
page.write_bytes(original_page)
say("3a", "content restored afterwards:", codes(w))
w = ready()
keep = w.labels.read_bytes()
w.labels.write_bytes(keep + b"\n")
say("3b", "label file changed, release attempted:", w.release()[1])
w.labels.write_bytes(keep)
say("3b", "label file restored afterwards:", codes(w))
w = ready()
path, original = w.run / "proposal.json", (w.run / "proposal.json").read_bytes()
page, original_page = w.run / "proposal.md", (w.run / "proposal.md").read_bytes()
w.edit("runs/R1/proposal.json", lambda p: p.update(reason="changed"))
w.release()
path.write_bytes(original)
page.write_bytes(original_page)
say("3c", "DEC-1 after a void:", codes(w))
w.decide("DEC-9")
say("3c", "a new decision on the same proposal id:", codes(w, did="DEC-9"))
w = World()
w.propose()
w.decide(decision="REFUSE")
w.decide("DEC-9")
say("3d", "proposal refused in DEC-1, then approved in DEC-9:", codes(w, did="DEC-9"))

# 4: revocation
for name in ("DEC-1.revoked", "DEC-1-revoked.json", "DEC-1.revoke", "REVOKED.md"):
    w = ready()
    (w.root / "decisions" / name).write_text("{}")
    say(4, "owner revokes with a file named decisions/%s:" % name, codes(w))

# 5: facts and evidence the gate does not compare
for key, value in [("company", "Invented Corp"), ("salary", "$999,000 - $999,999/year"), ("liveness", "Found at fetch time, 2031-05-05"), ("sponsorship", "offered")]:
    w = World()
    w.propose()
    w.edit("runs/R1/proposal.json", lambda p: next(x for x in p["postings"] if x["decision"] == "KEEP").update({key: value}))
    w.decide()
    out, fails = w.release()
    say(5, "approved proposal with a false %s:" % key, fails or "released; false value in the file: %s" % (value in out.read_text()))
w = World()
w.propose()
w.edit("runs/R1/proposal.json", lambda p: [x.update(decision="KEEP", requirements=cautions.requirements(w.recs[x["ref"]])) for x in p["postings"] if x["ref"] == "P02"])
w.decide()
out, fails = w.release()
say(5, "approved proposal with the Paris SKIP relabelled KEEP:", fails or "released; Paris in the file: %s" % ("Paris" in out.read_text()))
w = ready()
(w.run / "decisions_frozen.json").write_text("{}")
say(5, "evidence file replaced after approval; gate says:", codes(w))
r = subprocess.run(["sh", str(HERE / "checks/independent_check.sh"), str(w.root), "R1", "DEC-1"], capture_output=True, text=True)
say(5, "same, shell check says:", r.stdout.split()[-1])

# 9: request limit per command
w, t = world(5), Fake(lambda u: Resp(503))
for new in ("A", "B"):
    try:
        agent.refetch(w.root, "R1", new, t, sleeper=lambda s: None)
    except ValueError as exc:
        say(9, "second command:", exc)
say(9, "requests made by two refetch commands on the same shortlist:", len(t.urls))


# 14: failed re-fetch
def fail(url):
    raise TimeoutError


w, t = world(1), Fake(fail)
w2 = World({"P01": rec(UUID % 1), "P02": rec("SYN-2", location="Paris, France")})
notes, dec = agent.refetch(w2.root, "R1", "R2", t, sleeper=lambda s: None)
w2.propose(run="R2")
w2.decide(run="R2")
p = gate.load_strict(w2.root / "runs/R2/proposal.json")
say(14, "timed-out job: decision and liveness shown:", (dec["P01"]["decision"], next(x["liveness"] for x in p["postings"] if x["ref"] == "P01")))
say(14, "failure is shown on the proposal page:", "could not be confirmed at re-fetch (timeout)" in (w2.root / "runs/R2/proposal.md").read_text())
out, fails = w2.release(run="R2")
say(14, "failure is shown in the released file:", fails or ("timeout" in out.read_text() or "could not be confirmed" in out.read_text()))

# 6: the seeded changes on a throwaway proposal built from the PROP-2 records by the code under test (a regression check by Claude, not the formal demonstration)
import demo_controlled_failure as demo
from datetime import datetime, timezone
with tempfile.TemporaryDirectory() as tmp:
    home, now = Path(tmp).resolve(), datetime.now(timezone.utc).replace(microsecond=0)
    shutil.copytree(HERE / "runs/live-2", home / "runs/live-2", ignore=shutil.ignore_patterns("released", "proposal.*"))
    agent.propose(home, "live-2", "THROWAWAY", now)
    gate.REVIEWER = demo.SYNTHETIC_REVIEWER
    res = demo.run_demo(demo.synthetic_source(home, "live-2", home / "demo", now), home / "demo", "live-2", "SYNTHETIC-1", now)
    for stage in demo.STAGES:
        say(6, "throwaway proposal, synthetic approval, %s:" % stage, [c for c, _ in res[stage]["gate_refusals"]] or ["would release"])

# 10: the old approval on PROP-2, this time with its void marker
with tempfile.TemporaryDirectory() as tmp:
    c = Path(tmp).resolve() / "c"
    shutil.copytree(HERE / "demo/recovery_3_old_approval_on_PROP-2", c)
    shutil.rmtree(c / "voids", ignore_errors=True)
    shutil.copytree(HERE / "demo/stage1_record_changed/voids", c / "voids")
    say(10, "old approval on PROP-2 with the void marker carried over:", [x for x, _ in gate.check(c, "live-2", "SYNTHETIC-1", now)])

print("\nDid any of this affect the real PROP-2? (read only)")
run = HERE / "runs/live-2"
p = gate.load_strict(run / "proposal.json")
page = (run / "proposal.md").read_text()
say(1, "PROP-2 page is exactly what proposal.json renders to:", page == agent.render(p, gate.fingerprint(p)))
again = agent.build_proposal(HERE, "live-2", "PROP-2", gate.parse_time(p["created_at"]))
say(5, "PROP-2 rebuilt from its records says the same about all 14 postings:", again["postings"] == p["postings"] and again["counts"] == p["counts"])
say(5, "code and policy hashes are the ones PROP-2 was approved with:", again["scope"]["hashes"] == p["scope"]["hashes"])
say(5, "all evidence files match their hashes:", all(gate.sha256_file(run / f) == h for f, h in p["evidence"].items()))
say(9, "real requests made, both proposals together:", len((HERE / "runs/live-1/requests.jsonl").read_text().splitlines()))
say(14, "real re-fetch results:", [x["reason"] for x in gate.load_strict(HERE / "runs/live-1/refetch.json")["postings"]])

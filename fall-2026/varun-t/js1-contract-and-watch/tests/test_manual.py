"""Manual Claude judgments (fresh claude.ai conversations). All fixtures and replies here are SYNTHETIC test data."""
import csv
import json
import shutil
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from jobagent import config
from jobagent.errors import JobAgentError
from jobagent.evidence import make_mutation
from jobagent.experiments import sample_labels, write_labels_csv
from jobagent.fetcher import fetch_board
from jobagent.judge import Judge, load_prompt
from jobagent.manual import (
    ManualError,
    ManualJudge,
    ManualJudgmentMissing,
    export_item,
    finalize_labels,
    import_response,
    plan_experiment,
    plan_replay,
    plan_sampling,
    score_experiment,
    score_sampling,
    show,
    status,
)
from jobagent.models import parse_postings
from jobagent.pipeline import replay
from tests.support import FakeResponse, FakeSession, make_job, make_payload
from tests.test_judge_calls import FakeClient, FakeMessage

T0 = datetime(2026, 11, 2, 9, 0, 0, tzinfo=timezone.utc)
JOBS = [make_job(i, f"Frontend Engineer {i}" if i % 4 == 0 else f"Sales Role {i}", "React and TypeScript." if i % 4 == 0 else "Cold calls.") for i in range(1, 41)]
RATIONALE = "synthetic test selection"
_clock = {"n": 0}


def now():
    _clock["n"] += 1
    return T0 + timedelta(minutes=_clock["n"])


class Env:
    pass


@pytest.fixture
def env(tmp_path, monkeypatch, resume):
    e = Env()
    e.root, e.resume = tmp_path / "root", resume
    e.manual = e.root / "evidence" / "manual"
    monkeypatch.setattr(config, "ROOT", e.root)
    fr = fetch_board("gitlab", FakeSession(FakeResponse(200, make_payload(JOBS))), e.root / "evidence" / "raw", now=T0)
    e.evidence, e.meta = fr.path, fr.meta
    e.postings = {p.id: p for p in parse_postings(json.loads(fr.raw)).postings}
    return e


def reply_for(posting, verdict="relevant"):
    return json.dumps(
        {
            "posting_id": posting.id,
            "verdict": verdict,
            "resume_evidence": [{"field": "skills", "value": "React"}],
            "posting_evidence": [{"field": "title", "value": posting.title}],
            "justification": f"Resume skills lists React; posting title is {posting.title}.",
        }
    ).encode()


def do_import(env, export_id, reply, model="Claude (synthetic test label)", attest=True, **kw):
    return import_response(export_id, reply, model, attest, env.resume, env.manual, now=now(), **kw)


def sampling_plan(env, ids=("4", "8", "12", "16", "20"), n=4):
    return plan_sampling(env.evidence, list(ids), n, "baseline", RATIONALE, 1, env.resume, env.manual, now())


def export_all(env, plan):
    return [export_item(i["export_id"], env.resume, env.manual, now()) for i in plan["items"]]


# ---------------------------------------------------------------- packets / planning
def test_packet_is_byte_identical_to_the_api_request_text(env, tmp_path):
    plan = sampling_plan(env, ids=("4",))
    m = export_item(plan["items"][0]["export_id"], env.resume, env.manual, now())
    packet = Path(m["packet_path"]).read_bytes().decode()
    client = FakeClient([FakeMessage(reply_for(env.postings["4"]).decode())])
    Judge(client=client, model="m", call_dir=tmp_path / "calls", prompt=load_prompt("baseline"))(env.postings["4"], env.resume)
    assert packet == client.requests[0]["messages"][0]["content"]


def test_sampling_plan_is_five_postings_by_four_with_rationale_and_no_packets_yet(env):
    plan = sampling_plan(env)
    assert len(plan["items"]) == 20 and len({i["export_id"] for i in plan["items"]}) == 20
    for pid in ("4", "8", "12", "16", "20"):
        assert sorted(i["trial"] for i in plan["items"] if i["posting_id"] == pid) == [1, 2, 3, 4]
    assert plan["params"]["rationale"] == RATIONALE and plan["params"]["rule_verdicts"]["4"] == "relevant"
    assert not (env.manual / "packets").exists() or not list((env.manual / "packets").iterdir())  # exported on demand


def test_sampling_plan_refuses_bad_input(env):
    with pytest.raises(ManualError, match="at least 4"):
        sampling_plan(env, n=3)
    with pytest.raises(ManualError, match="rationale"):
        plan_sampling(env.evidence, ["4"], 4, "baseline", "  ", 1, env.resume, env.manual, now())
    with pytest.raises(ManualError, match="not in"):
        sampling_plan(env, ids=("999999",))
    with pytest.raises(ManualError, match="duplicate"):
        sampling_plan(env, ids=("4", "4"))


def test_packet_contains_no_rule_verdict_label_identity_or_export_id(env):
    plan = sampling_plan(env, ids=("4",))
    m = export_item(plan["items"][0]["export_id"], env.resume, env.manual, now())
    text = Path(m["packet_path"]).read_text()
    for leak in (env.resume.name, env.resume.email, env.resume.phone, plan["plan_id"], plan["items"][0]["export_id"], "deterministic", "rule_verdict", "human_label", "rationale", "evidence/raw"):
        assert leak not in text, leak
    assert "Frontend Engineer 4" in text and "React" in text


def test_export_is_read_only_and_idempotent(env):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    a = export_item(eid, env.resume, env.manual, now())
    assert not Path(a["packet_path"]).stat().st_mode & stat.S_IWUSR
    b = export_item(eid, env.resume, env.manual, now())
    assert a["exported_at"] == b["exported_at"] and a["request_text_sha256"] == b["request_text_sha256"]


def test_export_refuses_if_prompt_changed_since_plan(env, tmp_path, monkeypatch):
    pdir = tmp_path / "prompts"
    shutil.copytree(config.PROMPT_DIR, pdir)
    monkeypatch.setattr(config, "PROMPT_DIR", pdir)
    plan = sampling_plan(env, ids=("4",))
    (pdir / "baseline.txt").write_text((pdir / "baseline.txt").read_text() + "\nExtra instruction.\n")
    with pytest.raises(ManualError, match="prompt file changed"):
        export_item(plan["items"][0]["export_id"], env.resume, env.manual, now())


# ---------------------------------------------------------------- import
def test_import_records_everything_verbatim_with_manual_provenance(env):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    m = export_item(eid, env.resume, env.manual, now())
    reply = reply_for(env.postings["4"]) + b"\n\n"  # trailing whitespace must survive verbatim
    rec = do_import(env, eid, reply, conversation_label="chat 1")
    assert rec["posting_id"] == "4" and rec["prompt_name"] == "baseline" and rec["prompt_sha256"] == load_prompt("baseline").sha256
    assert rec["response_text"] == reply.decode() and len(rec["response_sha256"]) == 64
    assert rec["validation"] == {"ok": True, "errors": []} and rec["judgment"]["verdict"] == "relevant"
    assert rec["provenance"] == "manual_claude_ui" and rec["via_api"] is False
    assert rec["model_label"] == "Claude (synthetic test label)" and rec["model_label_self_reported"] is True
    assert rec["fresh_conversation_attested_by_user"] is True and rec["conversation_label"] == "chat 1"
    assert rec["exported_at"] == m["exported_at"] and rec["imported_at"] > rec["exported_at"]
    assert "not when Claude generated" in rec["timestamps_note"]
    assert (env.manual / "imports" / f"{eid}.import.json").exists()


@pytest.mark.parametrize(
    "reply,code",
    [
        (b"This is a good fit.", "invalid_json"),
        (b"```json\n{}\n```", "invalid_json"),
        (b'{"posting_id": "4"}', "schema"),
    ],
)
def test_invalid_replies_are_recorded_not_fixed(env, reply, code):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    export_item(eid, env.resume, env.manual, now())
    rec = do_import(env, eid, reply)
    assert rec["validation"]["ok"] is False and code in rec["validation"]["errors"][0]
    assert rec["judgment"] is None and rec["response_text"] == reply.decode()


def test_wrong_version_B_generic_justification_is_recorded_invalid(env):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    export_item(eid, env.resume, env.manual, now())
    bad = json.loads(reply_for(env.postings["4"]))
    bad["justification"] = "This is a good fit."
    rec = do_import(env, eid, json.dumps(bad).encode())
    assert not rec["validation"]["ok"] and any("justification_missing" in e for e in rec["validation"]["errors"])


def test_import_refusals(env):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    with pytest.raises(ManualError, match="not exported"):
        do_import(env, eid, b"{}")
    m = export_item(eid, env.resume, env.manual, now())
    good = reply_for(env.postings["4"])
    with pytest.raises(ManualError, match="attest"):
        do_import(env, eid, good, attest=False)
    with pytest.raises(ManualError, match="model label"):
        do_import(env, eid, good, model="  ")
    with pytest.raises(ManualError, match="empty"):
        do_import(env, eid, b"  \n")
    with pytest.raises(ManualError, match="UTF-8"):
        do_import(env, eid, b"\xff\xfe\x00")
    with pytest.raises(ManualError, match="unknown|not exported"):
        do_import(env, "sampling-19990101T000000000000Z-01", good)
    do_import(env, eid, good)
    with pytest.raises(ManualError, match="already imported"):
        do_import(env, eid, good + b" ")
    stored = json.loads((env.manual / "imports" / f"{eid}.import.json").read_text())
    assert stored["response_text"] == good.decode()  # the first import is untouched


def test_import_refuses_tampered_packet(env):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    m = export_item(eid, env.resume, env.manual, now())
    p = Path(m["packet_path"])
    p.chmod(0o644)
    p.write_text(p.read_text() + " tampered")
    with pytest.raises(ManualError, match="packet.*changed|sha256"):
        do_import(env, eid, reply_for(env.postings["4"]))


def test_manual_evidence_stays_out_of_api_call_logs(env, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CALL_DIR", tmp_path / "model_calls")
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    export_item(eid, env.resume, env.manual, now())
    do_import(env, eid, reply_for(env.postings["4"]))
    assert not (tmp_path / "model_calls").exists()
    assert not (env.root / "evidence" / "model_calls").exists()
    for f in (env.manual).rglob("*.json"):
        assert "model_calls" not in str(f)


def test_show_hides_verdict_for_experiment_items_only(env):
    plan = sampling_plan(env, ids=("4",))
    eid = plan["items"][0]["export_id"]
    export_item(eid, env.resume, env.manual, now())
    do_import(env, eid, reply_for(env.postings["4"]))
    s = show(eid, env.manual)
    assert s["validation"]["ok"] is True and s["verdict"] == "relevant" and s["via_api"] is False


def test_status_counts(env):
    plan = sampling_plan(env, ids=("4", "8"))
    ids = [i["export_id"] for i in plan["items"]]
    for eid in ids[:2]:
        export_item(eid, env.resume, env.manual, now())
    do_import(env, ids[0], reply_for(env.postings[plan["items"][0]["posting_id"]]))
    do_import(env, ids[1], b"nope")
    st = status(plan["plan_id"], env.manual)
    assert (st["total"], st["exported"], st["imported"], st["valid"], st["invalid"]) == (8, 2, 2, 1, 1)
    assert len(st["pending_export_ids"]) == 6


# ---------------------------------------------------------------- sampling scores
def fill_sampling(env, plan, bad_for=None, model="Claude (synthetic test label)"):
    for it in plan["items"]:
        export_item(it["export_id"], env.resume, env.manual, now())
        p = env.postings[it["posting_id"]]
        reply = b"garbage" if it["export_id"] == bad_for else reply_for(p, "relevant" if "Frontend" in p.title else "not_relevant")
        do_import(env, it["export_id"], reply, model=model)


def test_score_sampling_refuses_while_pending(env):
    plan = sampling_plan(env)
    with pytest.raises(ManualError, match="pending"):
        score_sampling(plan["plan_id"], env.manual)


def test_score_sampling_counts_4_per_posting_and_invalid_as_invalid(env):
    plan = sampling_plan(env)
    fill_sampling(env, plan, bad_for=plan["items"][0]["export_id"])
    res = score_sampling(plan["plan_id"], env.manual)
    assert res["provenance"] == "manual_claude_ui" and res["via_api"] is False
    assert sum(p["n_conversations"] for p in res["postings"].values()) == 20
    assert all(p["n_conversations"] == 4 for p in res["postings"].values())
    first = res["postings"][plan["items"][0]["posting_id"]]
    assert first["verdict_counts"].get("invalid") == 1 and first["valid"] == 3
    assert score_sampling(plan["plan_id"], env.manual) == res  # idempotent, not rewritten


def test_score_sampling_refuses_mixed_model_labels(env):
    plan = sampling_plan(env, ids=("4",))
    for k, it in enumerate(plan["items"]):
        export_item(it["export_id"], env.resume, env.manual, now())
        do_import(env, it["export_id"], reply_for(env.postings["4"]), model="Model A" if k else "Model B")
    with pytest.raises(ManualError, match="model label"):
        score_sampling(plan["plan_id"], env.manual)


# ---------------------------------------------------------------- labels lock + experiment gating
def make_labels(env, fill=True):
    rows = sample_labels(list(env.postings.values()), env.resume, seed=1)
    path = env.root / "labels" / "labels_v2.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_labels_csv(path, rows, {"file": f"evidence/raw/{env.evidence.name}", "sha256": env.meta["sha256"]})
    if fill:
        set_labels(path, lambda r: "relevant" if "Frontend" in r["title"] else "not_relevant")
    return path


def set_labels(path, fn):
    rows = list(csv.DictReader(path.open()))
    for r in rows:
        r["human_label"] = fn(r)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def test_finalize_refuses_unlabeled_or_unattested(env):
    path = make_labels(env, fill=False)
    with pytest.raises(JobAgentError, match="unlabeled"):
        finalize_labels(path, "R. Reviewer", True, env.manual, now())
    set_labels(path, lambda r: "not_relevant")
    with pytest.raises(ManualError, match="attest"):
        finalize_labels(path, "R. Reviewer", False, env.manual, now())
    with pytest.raises(ManualError, match="reviewer"):
        finalize_labels(path, " ", True, env.manual, now())


def test_finalize_writes_self_attested_lock_once(env):
    path = make_labels(env)
    lock = finalize_labels(path, "R. Reviewer", True, env.manual, now())
    assert lock["reviewer"] == "R. Reviewer" and len(lock["sha256"]) == 64 and "self-attested" in lock["provenance"]
    with pytest.raises(ManualError, match="already finalized"):
        finalize_labels(path, "R. Reviewer", True, env.manual, now())


def test_experiment_plan_requires_finalized_unchanged_labels(env):
    path = make_labels(env)
    with pytest.raises(ManualError, match="not finalized"):
        plan_experiment(path, "dev", env.resume, env.manual, now=now())
    finalize_labels(path, "R. Reviewer", True, env.manual, now())
    set_labels(path, lambda r: "not_relevant")  # edit after finalization
    with pytest.raises(ManualError, match="not finalized|changed"):
        plan_experiment(path, "dev", env.resume, env.manual, now=now())


def dev_plan(env):
    path = make_labels(env)
    finalize_labels(path, "R. Reviewer", True, env.manual, now())
    return path, plan_experiment(path, "dev", env.resume, env.manual, now=now())


def test_dev_plan_is_10_postings_by_two_prompts_interleaved_and_not_duplicable(env):
    path, plan = dev_plan(env)
    assert len(plan["items"]) == 20 and plan["params"]["split"] == "dev"
    assert {i["arm"] for i in plan["items"]} == {"baseline", "revision"}
    assert len({i["posting_id"] for i in plan["items"]}) == 10
    assert [i["arm"] for i in plan["items"]] != sorted(i["arm"] for i in plan["items"])  # shuffled, not blocked by arm
    assert plan["params"]["prompt_sha256"]["baseline"] != plan["params"]["prompt_sha256"]["revision"]
    with pytest.raises(ManualError, match="already exists"):
        plan_experiment(path, "dev", env.resume, env.manual, now=now())


def complete_dev(env, plan, flip_revision=()):
    truth = {r["posting_id"]: r["human_label"] for r in csv.DictReader((env.root / plan["params"]["labels_path"]).open())}
    for it in plan["items"]:
        export_item(it["export_id"], env.resume, env.manual, now())
        p = env.postings[it["posting_id"]]
        verdict = truth[p.id]
        if it["arm"] == "revision" and p.id in flip_revision:
            verdict = "not_relevant" if verdict == "relevant" else "relevant"
        do_import(env, it["export_id"], reply_for(p, verdict))


def test_heldout_is_blocked_until_dev_is_complete_and_scored(env):
    path, plan = dev_plan(env)
    with pytest.raises(ManualError, match="confirm"):
        plan_experiment(path, "heldout", env.resume, env.manual, now=now())
    with pytest.raises(ManualError, match="development"):
        plan_experiment(path, "heldout", env.resume, env.manual, now=now(), confirm_heldout=True)
    complete_dev(env, plan)
    with pytest.raises(ManualError, match="development"):  # imported but not scored yet
        plan_experiment(path, "heldout", env.resume, env.manual, now=now(), confirm_heldout=True)
    score_experiment(plan["plan_id"], False, env.manual)
    held = plan_experiment(path, "heldout", env.resume, env.manual, now=now(), confirm_heldout=True)
    assert held["params"]["split"] == "heldout" and len(held["items"]) == 20


def test_heldout_refused_if_prompts_changed_after_dev(env, tmp_path, monkeypatch):
    pdir = tmp_path / "prompts"
    shutil.copytree(config.PROMPT_DIR, pdir)
    monkeypatch.setattr(config, "PROMPT_DIR", pdir)
    path, plan = dev_plan(env)
    complete_dev(env, plan)
    score_experiment(plan["plan_id"], False, env.manual)
    (pdir / "revision.txt").write_text((pdir / "revision.txt").read_text().replace("must be", "should be"))
    with pytest.raises(ManualError, match="development"):  # dev result was for different prompt hashes
        plan_experiment(path, "heldout", env.resume, env.manual, now=now(), confirm_heldout=True)


def test_score_experiment_scores_both_arms_and_paired_counts(env):
    path, plan = dev_plan(env)
    flip = {i["posting_id"] for i in plan["items"]}
    flip = set(sorted(flip, key=int)[:2])
    complete_dev(env, plan, flip_revision=flip)
    res = score_experiment(plan["plan_id"], False, env.manual)
    assert res["provenance"] == "manual_claude_ui" and res["via_api"] is False and res["split"] == "dev"
    assert res["arms"]["baseline"]["scores"]["accuracy_all"] == 1.0
    assert res["arms"]["revision"]["scores"]["correct"] == 8
    assert res["paired"]["baseline_only_correct"] == 2 and res["paired"]["both_correct"] == 8
    assert res["labels_sha256"] and res["prompt_sha256"].keys() == {"baseline", "revision"}
    assert score_experiment(plan["plan_id"], False, env.manual) == res


def test_score_experiment_refuses_pending_and_mixed_models_and_changed_labels(env):
    path, plan = dev_plan(env)
    with pytest.raises(ManualError, match="pending"):
        score_experiment(plan["plan_id"], False, env.manual)
    for k, it in enumerate(plan["items"]):
        export_item(it["export_id"], env.resume, env.manual, now())
        do_import(env, it["export_id"], reply_for(env.postings[it["posting_id"]]), model="A" if k else "B")
    with pytest.raises(ManualError, match="model label"):
        score_experiment(plan["plan_id"], False, env.manual)


def test_heldout_scoring_requires_explicit_confirmation(env):
    path, plan = dev_plan(env)
    complete_dev(env, plan)
    score_experiment(plan["plan_id"], False, env.manual)
    held = plan_experiment(path, "heldout", env.resume, env.manual, now=now(), confirm_heldout=True)
    complete_dev(env, held)
    with pytest.raises(ManualError, match="confirm"):
        score_experiment(held["plan_id"], False, env.manual)
    assert score_experiment(held["plan_id"], True, env.manual)["split"] == "heldout"


# ---------------------------------------------------------------- replay with manual judgments
def replay_setup(env, tmp_path, drop=3):
    mutated = make_mutation(env.evidence, tmp_path / "c", drop=drop, seed=5, now=T0)
    dropped = set(map(str, json.loads(mutated.with_name(mutated.stem + ".meta.json").read_text())["dropped_ids"]))
    plan = plan_replay(mutated, env.evidence, env.resume, "baseline", env.manual, now())
    return mutated, dropped, plan


def test_replay_plan_covers_exactly_the_new_ids(env, tmp_path):
    mutated, dropped, plan = replay_setup(env, tmp_path)
    assert {i["posting_id"] for i in plan["items"]} == dropped and len(plan["items"]) == 3


def test_manual_judge_refuses_missing_and_never_fabricates(env, tmp_path):
    mutated, dropped, plan = replay_setup(env, tmp_path)
    with pytest.raises(ManualJudgmentMissing, match="no imported manual judgment"):
        ManualJudge([plan["plan_id"]], env.manual)(env.postings[sorted(dropped)[0]], env.resume)
    live = tmp_path / "state.json"
    live.write_text("{}")
    with pytest.raises(ManualJudgmentMissing):
        replay(mutated, env.evidence, tmp_path / "rp", env.resume, ManualJudge([plan["plan_id"]], env.manual), "gitlab", now=T0, live_state=live)
    assert live.read_text() == "{}"


def test_replay_with_manual_judgments_marks_provenance_and_is_not_api(env, tmp_path):
    mutated, dropped, plan = replay_setup(env, tmp_path)
    for it in plan["items"]:
        export_item(it["export_id"], env.resume, env.manual, now())
        do_import(env, it["export_id"], reply_for(env.postings[it["posting_id"]], "relevant"))
    res = replay(mutated, env.evidence, tmp_path / "rp", env.resume, ManualJudge([plan["plan_id"]], env.manual), "gitlab", now=T0, banner_note="MANUAL CLAUDE JUDGMENTS (fresh claude.ai conversations, self-attested; NOT API calls)")
    new = res["step2"]["new_postings"]
    assert {r["posting_id"] for r in new} == dropped
    for r in new:
        m = r["model_judgment"]
        assert m["source"] == "manual_claude_ui" and m["via_api"] is False and m["model_label_self_reported"] is True
        assert m["verdict"] == "relevant" and m["call_id"].startswith("replay-") and "manual" in m["call_log"]
    assert "NOT API calls" in res["banner"]


def test_manual_judge_reports_invalid_import_as_invalid_not_ok(env, tmp_path):
    mutated, dropped, plan = replay_setup(env, tmp_path, drop=1)
    it = plan["items"][0]
    export_item(it["export_id"], env.resume, env.manual, now())
    do_import(env, it["export_id"], b"This is a good fit.")
    out = ManualJudge([plan["plan_id"]], env.manual)(env.postings[it["posting_id"]], env.resume)
    assert out.ok is False and out.judgment is None and out.errors
    with pytest.raises(JobAgentError, match="invalid model response"):
        replay(mutated, env.evidence, tmp_path / "rp", env.resume, ManualJudge([plan["plan_id"]], env.manual), "gitlab", now=T0)


# ---------------------------------------------------------------- label sample with an extra stratum
def test_label_sample_extra_stratum_is_split_evenly_and_blank(resume):
    from tests.test_labels_and_experiments import postings

    ps = postings(60)
    extra = ["1", "2", "3", "4", "6", "7"]  # titles are 'Sales Role n' (not rule-relevant)
    rows = sample_labels(ps, resume, seed=9, min_rule_relevant=4, extra_ids=extra, min_extra=4)
    assert len(rows) == 20 and all(r["human_label"] == "" for r in rows)
    for split in ("dev", "heldout"):
        sub = [r for r in rows if r["split"] == split]
        assert sum(r["posting_id"] in extra for r in sub) >= 2
        assert sum("Frontend" in r["title"] for r in sub) >= 2
    with pytest.raises(JobAgentError):
        sample_labels(ps, resume, seed=9, extra_ids=["1"], min_extra=4)


def test_show_hides_verdict_for_experiment_items(env):
    path, plan = dev_plan(env)
    it = plan["items"][0]
    export_item(it["export_id"], env.resume, env.manual, now())
    do_import(env, it["export_id"], reply_for(env.postings[it["posting_id"]]))
    s = show(it["export_id"], env.manual)
    assert s["validation"]["ok"] is True and s["verdict"] is None and "hidden" in s["verdict_note"]


# ---------------------------------------------------------------- CLI round trip
def test_cli_plan_export_import_show_round_trip(env, tmp_path, capsys, monkeypatch):
    from jobagent import cli

    base = ["--manual-dir", str(env.manual)]
    assert cli.main(base + ["manual-plan", "sampling", "--evidence", str(env.evidence), "--ids", "4,8", "--rationale", "cli test"]) == 0
    out = capsys.readouterr().out
    first = next(ln.strip() for ln in out.splitlines() if ln.strip().startswith("sampling-"))
    assert "none exported yet" in out and f"manual-export --export-id {first}" in out
    assert cli.main(base + ["manual-export", "--export-id", first]) == 0
    packet = next(ln for ln in capsys.readouterr().out.splitlines() if ln.startswith(first)).split(": ", 1)[1]
    assert Path(packet).is_file()
    # a reply must be valid for the real data resume; skills there include React
    pid = json.loads((env.manual / "plans" / (first.rsplit("-", 1)[0] + ".json")).read_text())["items"][0]["posting_id"]
    reply = tmp_path / "reply.txt"
    reply.write_bytes(reply_for(env.postings[pid]))
    args = base + ["manual-import", "--export-id", first, "--response-file", str(reply), "--model-label", "Claude (synthetic)"]
    assert cli.main(args) == 1  # no attestation -> refused
    assert "attest" in capsys.readouterr().err
    assert cli.main(args + ["--fresh-conversation"]) == 0
    assert "validation PASSED" in capsys.readouterr().out
    assert cli.main(base + ["manual-show", "--export-id", first]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["via_api"] is False and shown["validation"]["ok"] is True


def test_cli_replay_manual_judgments_flag_conflicts_and_requires_plan(env, tmp_path, capsys):
    from jobagent import cli

    mutated = make_mutation(env.evidence, tmp_path / "c", drop=1, seed=5, now=T0)
    common = ["replay", "--earlier", str(mutated), "--later", str(env.evidence)]
    assert cli.main(common + ["--manual-judgments", "--offline-record-only"]) == 1
    assert "not both" in capsys.readouterr().err
    assert cli.main(common + ["--manual-judgments"]) == 1
    assert "--manual-plan" in capsys.readouterr().err

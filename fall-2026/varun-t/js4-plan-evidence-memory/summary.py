"""Draft summary (step S10 / SR3): structured claims, safe rendering, no extrapolation (PLAN 7.4, 12, 13.1).

The summary is a list of claim records; the Markdown is generated FROM them. Untrusted posting text is only ever
shown as a JSON-escaped string inside a fence longer than any run of backticks it contains.
"""
import sys

sys.dont_write_bytecode = True

import json
import re

SEEDED_BANNER = ("SEEDED REPLAY - FABRICATED INPUTS. Nothing below describes the real job boards. "
                 "elapsed_real_days: 0. It tests how the pipeline reacts to changed inputs only.")


class ExtrapolationRefused(Exception):
    pass


def claims_from_verdicts(verdicts, run_kind):
    """One claim per verdict. INSUFFICIENT becomes 'I cannot tell' with no locator or quote."""
    claims = []
    for i, v in enumerate(verdicts, start=1):
        base = {"claim_id": "c%04d" % i, "posting_id": v["posting_id"], "company": v["company"], "dimension": v["dimension"],
                "run_kind": run_kind, "label": v["label"], "claim": v["claim"], "synthetic": bool(v.get("synthetic")),
                "extra": v.get("extra") or {}}
        if v["label"] == "INSUFFICIENT":
            base.update(assertion="cannot_tell", numbers=None, locator=None, quote=None, reason=v["reason"])
        else:
            obs = v["observed"]
            if v["dimension"] == "pay":
                obs = "states_range"
            base.update(assertion=obs, numbers=v.get("numbers"), locator=v["locator"], quote=v["quote"], reason=v["reason"])
        claims.append(base)
    return claims


def fence_for(text):
    longest = max([len(m) for m in re.findall(r"`+", text)] or [0])
    return "`" * max(3, longest + 1)


def render_quote(text):
    """Untrusted text: JSON-escaped, HTML-escaped angle brackets, in a fence longer than any backtick run."""
    safe = json.dumps(str(text), ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e")
    fence = fence_for(safe)
    return "%s\nUNTRUSTED POSTING TEXT: %s\n%s" % (fence, safe, fence)


def render_claim(claim):
    head = "- **%s** %s / %s: %s" % (claim["claim_id"], claim["posting_id"], claim["dimension"], claim["label"])
    if claim["assertion"] == "cannot_tell":
        return head + " - I cannot tell. (reason: %s)" % claim.get("reason")
    loc = claim["locator"]
    lines = [head + " - %s" % claim["assertion"],
             "  source `%s` record `%s` field `%s`" % (loc["source_file"], loc["record_id"], loc["field_path"]),
             render_quote(claim["quote"])]
    return "\n".join(lines)


def render_summary(claims, run_kind, sample_note):
    out = ["# Summary of examined postings", ""]
    if run_kind != "real":
        out += [SEEDED_BANNER, ""]
    out += [sample_note, ""]
    out += [render_claim(c) for c in claims]
    return "\n".join(out) + "\n"


def count_sentence(kind, n_examined, count, what):
    """Counts only about what was examined, always with the sample size. Extrapolation is refused."""
    if kind not in ("count_of_examined",):
        raise ExtrapolationRefused("only counts of examined postings are allowed, not %r" % kind)
    return "%d of the %d examined postings: %s." % (count, n_examined, what)


def aggregate_claim(kind, **_):
    """Any attempt to turn a sample into a statement about the whole board is refused (PLAN 7.4)."""
    raise ExtrapolationRefused("refused: %s would extrapolate from a limited sample" % kind)

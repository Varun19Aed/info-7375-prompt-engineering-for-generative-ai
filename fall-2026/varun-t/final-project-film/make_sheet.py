#!/usr/bin/env python3
"""make_sheet.py — beat_sheet.json for the INFO 7375 final project pitch film.

API Contract Detective: a PROPOSED Python workflow (not built, not tested) that compares
React code against an OpenAPI spec and reports response-field mismatches with the
documented contract. Built with the brutalist.art show-tell skill, with the student
overrides recorded in CONFLICTS.md (no instructor persona, handle, outro or credit;
Kokoro am_michael; no Your Turn beat). All on-screen examples are synthetic and every
body beat is tagged CONSTRUCTED — PROPOSED.

Re-running this file rewrites beat_sheet.json from scratch and DROPS the measured
audio durations; re-run finish_audio.py afterwards.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = "api-contract-detective-pitch"
TITLE = "API Contract Detective"
VOICE = "am_michael"


def beat(bid, narration, cls, image, show):
    return {"beat_id": bid, "act": "show-tell", "lane": "manim", "proof_gate": "SHOW",
            "narration_text": narration, "estimated_duration_s": round(len(narration.split()) / 2.55, 1),
            "voice": VOICE, "engine": "kokoro",
            "shot": {"type": "GRAPHIC", "source": "own", "visual_intent": image, "show": show,
                     "manim": {"class": cls}, "motion_claim": image}}


def remotion(bid, act, narration, pattern, props, show, gate="SHOW", **extra):
    b = {"beat_id": bid, "act": act, "lane": "bookend", "proof_gate": gate,
         "narration_text": narration, "estimated_duration_s": round(len(narration.split()) / 2.55, 1),
         "voice": VOICE, "engine": "kokoro",
         "shot": {"type": "REMOTION", "source": "own", "show": show,
                  "remotion": {"pattern": pattern, "props": props}}}
    b.update(extra)
    return b


OPEN = [
    remotion("BIDEA", "the question",
             "Hi, I'm Varun, and this is my final project pitch for info seventy-three seventy-five. "
             "The easy question is whether AI can find bugs between a React app and its API. "
             "The better question is whether it can flag real contract mismatches without inventing any.",
             "BrutalistHesitantWriter",
             {"text": "Can AI find bugs between\nmy React app and its API?",
              "triggerWords": "find bugs", "replacementWords": "flag real contract mismatches",
              "fontSize": 76, "charMs": 30, "hesitateBetween": 6, "hesitateWithin": 1, "mistakeRate": 2,
              "jitter": 20, "seed": SLUG, "banner": ""},
             [{"at": 0.0, "event": "types the naive question"},
              {"at": 0.65, "event": "'find bugs' is replaced by 'flag real contract mismatches' on the spoken correction"}],
             lead_silence_s=0.8,
             motion_claim="The naive 'find bugs' question is corrected to the real one: flag real contract mismatches.",
             qc={"sparse_by_design": True, "sparse_reason": "Hesitant-writer bookend: the correction is the motion."}),
    remotion("BDEFS", "terms",
             "Three terms. An OpenAPI spec: the documented contract for what each endpoint returns. "
             "A response field: one named value in that reply. "
             "A false positive: a reported mismatch that isn't really there.",
             "ClaudeDefinitions",
             {"title": "Terms In This Film",
              "terms": [{"term": "OpenAPI spec", "meaning": "the documented contract for each endpoint's responses"},
                        {"term": "response field", "meaning": "one named value in that reply"},
                        {"term": "false positive", "meaning": "a reported mismatch that isn't really there"}],
              "folderLabel": "INFO 7375"},
             [{"at": 0.12, "event": "'OpenAPI spec' lands"}, {"at": 0.5, "event": "'response field' lands"},
              {"at": 0.75, "event": "'false positive' lands"}], gate="CARD",
             qc={"sparse_by_design": True, "sparse_reason": "TERMS card: three prerequisites, one line each."}),
]

B = [
    beat("B00",
         "API Contract Detective is a proposed Python workflow. It reads a React component and the OpenAPI spec "
         "it depends on, and reports response fields the code expects that the documented contract doesn't define.",
         "B00_TwoPages",
         "Two pages drop in, React on the left and the OpenAPI contract on the right; a cable draws between them.",
         [{"at": 0.1, "event": "pages drop in"}, {"at": 0.6, "event": "cable draws"}]),
    beat("B01",
         "Here's a constructed example. The component reads full name in camel case, but the spec defines it with "
         "an underscore. That's a mismatch with the documented contract. It isn't proof the backend is broken.",
         "B01_Gap",
         "The cable splits; the React page shows 'fullName', the spec page 'full_name'; a gap marker sits between.",
         [{"at": 0.2, "event": "field names appear"}, {"at": 0.6, "event": "cable splits, gap marked"}]),
    beat("B02",
         "Every finding must cite a file and line in React, and a location in the spec. Then plain code, with no AI, "
         "checks what it can. Verified means both cited spots really hold those fields. Rejected means a citation "
         "doesn't hold up. Unverified means the check couldn't decide.",
         "B02_Outcomes",
         "Three finding tags ride to three outcomes: a check (verified), a bin (rejected), a question shelf (unverified).",
         [{"at": 0.2, "event": "three findings"}, {"at": 0.55, "event": "verified"}, {"at": 0.75, "event": "rejected"},
          {"at": 0.9, "event": "unverified"}]),
    beat("B03",
         "Why care? When code and its documented contract drift apart, nothing has to crash. A page can just show "
         "a blank. And tracing fields by hand across files is tedious.",
         "B03_Drift",
         "The two pages drift apart and the cable goes slack; a blank slot appears on a small screen.",
         [{"at": 0.2, "event": "pages drift"}, {"at": 0.6, "event": "blank slot"}]),
    beat("B04",
         "The real alternatives each cover part of it. Manual review works, slowly. Types generated from the spec "
         "let TypeScript flag this, if the frontend adopts them. Contract testing with Pact catches it, if consumer "
         "and provider both run its tests. Spectral lints the spec, not the code that reads it.",
         "B04_Alternatives",
         "Three tool blocks arrive in a row, labelled generated types, Pact, Spectral; each gets a condition latch.",
         [{"at": 0.25, "event": "generated types"}, {"at": 0.5, "event": "Pact"}, {"at": 0.8, "event": "Spectral"}]),
    beat("B05",
         "My readers are frontend and full-stack developers, and a hiring manager reviewing the repo. In their first "
         "minute, they run one synthetic example and open the report: each suspected mismatch, its source "
         "locations, and its label.",
         "B05_FirstMinute",
         "A workstation (no person); a hero '1 min'; a report sheet's rows drop in after the run.",
         [{"at": 0.2, "event": "workstation"}, {"at": 0.6, "event": "report rows"}]),
    beat("B06",
         "The skills on show are prompt contracts, structured model output, source grounding, deterministic checks, "
         "and evaluation. The evidence will be synthetic test cases with expected findings, and a log of what it "
         "catches and what it gets wrong. Nothing is built or tested yet.",
         "B06_Bench",
         "A test bench with synthetic page pairs; an empty log page appears (no counts, no results).",
         [{"at": 0.3, "event": "bench + pairs"}, {"at": 0.7, "event": "empty log"}]),
    beat("B07",
         "In scope: response fields that React code reads, compared with OpenAPI response schemas. Not in scope: "
         "changing production code, or claiming to catch every API integration problem.",
         "B07_Scope",
         "A gate: the page pair passes in; a wrench crate stays outside.",
         [{"at": 0.25, "event": "pair passes the gate"}, {"at": 0.7, "event": "crate stays out"}]),
    beat("B08",
         "First milestone: one synthetic React example with one known mismatch, and a machine-readable report that "
         "names the field and both source locations, the same way every run. More examples come later.",
         "B08_Milestone",
         "One page pair produces a report sheet; a second run produces an identical sheet beside it.",
         [{"at": 0.25, "event": "one example"}, {"at": 0.6, "event": "report"}, {"at": 0.85, "event": "same again"}]),
    beat("B09",
         "The concrete risk is in my title: the model links the wrong variable to a response and reports a mismatch "
         "that isn't there. So the model only proposes. Checks confirm or reject what they can, anything they can't "
         "settle stays labeled unverified, and the test cases expose what's left.",
         "B09_Risk",
         "A cable hooks the wrong line; a dashed false finding is produced and sent to rejected or the unverified shelf.",
         [{"at": 0.2, "event": "wrong link"}, {"at": 0.6, "event": "proposes"}, {"at": 0.8, "event": "reject / unverified"}]),
    beat("B10",
         "Why this project? I already work with React, TypeScript, Express, and REST APIs. What's new for me is the "
         "AI side: grounding a model's claims in source, verifying them, and measuring when it's wrong. Whether AI "
         "beats simpler approaches here is still an open question.",
         "B10_Shelves",
         "Two shelves: 'have' fills with blocks; 'learning' receives a pin, a gate and a log.",
         [{"at": 0.2, "event": "have"}, {"at": 0.55, "event": "learning"}]),
]

SPARSE_REASON = ("show-tell style: one drawn object or scene on a cream stage per beat, minimal labels, the voice "
                 "carries the explanation. Only underfill and clustered are waived; edge-bleed, empty-frame and "
                 "contrast still apply.")
for b in B:
    b["qc"] = {"sparse_by_design": True, "sparse_reason": SPARSE_REASON}

END = beat("BOUT", "That's my pitch: API Contract Detective. Thanks for watching.", "BOUT_EndCard",
           "Student end card: the title, 'INFO 7375 · Varun T'. No handle, no mascot.",
           [{"at": 0.1, "event": "title"}, {"at": 0.4, "event": "course line"}])
END["act"] = "outro"
END["tail_silence_s"] = 1.0
END["qc"] = {"sparse_by_design": True, "sparse_reason": "End card: title and course line on a cream stage."}

BEATS = OPEN + B + [END]

sheet = {"metadata": {
    "slug": SLUG, "title": TITLE, "topic": "INFO 7375 · FINAL PROJECT PITCH", "skill": "show-tell",
    "style_preset": "show-tell", "channel": "student-info7375", "persona": "Varun T (student)",
    "voice": VOICE, "voice_kokoro": VOICE, "engine": "kokoro", "clock": "narration", "palette": "claude",
    "register": "Plain", "fps": 24, "aspect_ratio": "16:9", "width": 3840, "height": 2160,
    "caption_policy": "none",
    "bookend_exempt": ["cold-open", "bvdt", "bhtf"],
    "bookend_exempt_reason": ("Student course pitch: opens on the hesitant writer + terms card (show-tell spine); "
                              "no verdict card; Your Turn removed at the student's request; the instructor-branded "
                              "ClaudeTitleOutro is replaced by a student end card (see CONFLICTS.md)."),
    "audience": "INFO 7375 reviewers, frontend/full-stack developers, hiring managers",
    "source_doc": "PROJECT-BRIEF.md (this folder); official docs for openapi-typescript, openapi-fetch, Pact, Spectral",
    "status_note": "Proposal only: the analyzer has not been built or tested. All examples are synthetic.",
    "tags": ["INFO 7375", "OpenAPI", "React", "AI verification", "final project pitch"]},
    "beats": BEATS}

(HERE / "beat_sheet.json").write_text(json.dumps(sheet, indent=2, ensure_ascii=False) + "\n")
print(len(BEATS), "beats; est", round(sum(b["estimated_duration_s"] for b in BEATS)), "s")

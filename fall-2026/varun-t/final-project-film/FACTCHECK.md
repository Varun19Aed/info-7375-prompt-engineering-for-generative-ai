# FACTCHECK — API Contract Detective (pitch film)

Verdicts: **PASS** (checked against the cited source), **EXEMPT** (a statement about the
student's own proposal or plan; nothing to verify externally), **CORRECTED** (wording changed
after checking). External claims were checked against official documentation on 2026-10-13.

| # | Beat | Claim | Verdict | Source | Fix |
|---|---|---|---|---|---|
| 1 | BIDEA, B00 | API Contract Detective is a *proposed* Python workflow | EXEMPT | PROJECT-BRIEF.md §1 ("will be a Python-based AI-assisted workflow") | — |
| 2 | BDEFS | An OpenAPI spec documents what each endpoint returns | PASS | OpenAPI Specification, Responses Object — https://spec.openapis.org/oas/latest.html | Worded as "the documented contract", not as server behaviour |
| 3 | B01 | `fullName` vs `full_name` example | EXEMPT | Constructed/synthetic example, tagged CONSTRUCTED — PROPOSED on screen | — |
| 4 | B01 | A mismatch with the spec is not proof the backend is broken | EXEMPT | Scope statement (student instruction #2) | — |
| 5 | B02, B09 | Findings are labeled verified / rejected / unverified; deterministic checks handle only what they can | EXEMPT | Planned design; narration says "checks what it can" — no claim that every finding can be verified (student instruction #3) | CORRECTED from v1 plan, which implied every finding gets checked |
| 6 | B04 | Types generated from the spec let TypeScript flag field mismatches, if the frontend adopts them | PASS | openapi-typescript: "turns OpenAPI 3.0 & 3.1 schemas into TypeScript" — https://openapi-ts.dev/introduction ; openapi-fetch: "All parameters, request bodies, and responses are type-checked and 100% match your schema" — https://openapi-ts.dev/openapi-fetch/ | Condition "if the frontend adopts them" kept: the checking only applies to code that uses the generated types |
| 7 | B04 | Contract testing with Pact catches it, if consumer and provider both run its tests | PASS | Pact docs: "The contract is generated during the execution of the automated consumer tests"; the provider verifies its "actual behaviour conforms to its documented contract" — https://docs.pact.io/ | CORRECTED wording only (was "Pact tests the contract…"): Kokoro voiced a sentence-initial "Pact" so that transcription heard "React"/"Pack"; same claim |
| 8 | B04 | Spectral lints the spec, not the code that reads it | PASS | Spectral README: "A flexible JSON/YAML linter for creating automated style guides, with baked in support for OpenAPI (v3.1, v3.0, and v2.0), Arazzo v1.0, as well as AsyncAPI v2.x." — https://github.com/stoplightio/spectral (the Stoplight docs page did not render for the checker; the official repo README was used) | — |
| 9 | B04 | Manual review works, slowly | EXEMPT | PROJECT-BRIEF.md §2 lists manual source inspection as an alternative | — |
| 10 | B05 | Readers: frontend/full-stack developers and a hiring manager; first minute = run one synthetic example and open the report | EXEMPT | PROJECT-BRIEF.md §3 | — |
| 11 | B06 | Skills: prompt contracts, structured output, source grounding, deterministic checks, evaluation; evidence = synthetic test cases + expected findings + log | EXEMPT | PROJECT-BRIEF.md §4 | — |
| 12 | B06 | "Nothing is built or tested yet" | EXEMPT | PROJECT-BRIEF.md "Exists today" (concept and constructed examples only) | — |
| 13 | B07 | In: response fields React reads vs OpenAPI response schemas. Not in scope: changing production code; catching every integration problem | EXEMPT | PROJECT-BRIEF.md §5 | Spoken "Out of scope" was heard as "Our/Of scope"; reworded to "Not in scope" |
| 14 | B08 | First milestone: one synthetic example, one known mismatch, a machine-readable report naming the field and both source locations, reproducible | EXEMPT | PROJECT-BRIEF.md §5 "First"; student instruction #1 | CORRECTED from v1 plan (ten pairs) |
| 15 | B09 | Main risk: the model links the wrong variable to a response → false positive | EXEMPT | PROJECT-BRIEF.md §6 | — |
| 16 | B10 | Existing experience with React, TypeScript, Express, REST APIs | EXEMPT | PROJECT-BRIEF.md §7. Note: the brief says the supporting repository evidence is "to be verified"; the film claims the experience, not a verified repo | — |
| 17 | B10 | Whether AI beats simpler approaches is an open question | EXEMPT | PROJECT-BRIEF.md §2 ("remains to be tested") | — |

No figures, metrics, test results, users or model outputs appear anywhere in the film.

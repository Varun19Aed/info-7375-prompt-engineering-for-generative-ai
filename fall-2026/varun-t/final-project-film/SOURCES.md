# SOURCES — API Contract Detective (pitch film)

## Project content
- `PROJECT-BRIEF.md` (this folder) — the student's proposal. Every statement in the film about what
  the project is, who it is for, scope, first milestone, risk and motivation comes from it, revised by
  the student's plan-review instructions (one-example first milestone; findings described as
  mismatches with the *documented contract*; verified / rejected / unverified, with no promise that
  every finding can be checked).

## External claims (official documentation, read 2026-10-13)
| Claim in film | Source |
|---|---|
| Types generated from an OpenAPI spec | openapi-typescript — https://openapi-ts.dev/introduction |
| Generated types type-check responses against the schema | openapi-fetch — https://openapi-ts.dev/openapi-fetch/ |
| Pact consumer/provider contract testing | Pact documentation — https://docs.pact.io/ |
| Spectral lints JSON/YAML API descriptions (OpenAPI, AsyncAPI, Arazzo) | Spectral README — https://github.com/stoplightio/spectral |
| What an OpenAPI document describes (responses) | OpenAPI Specification — https://spec.openapis.org/oas/latest.html |

Verdicts and quotations: `FACTCHECK.md`.

## Synthetic material
All pages, field names (`fullName` / `full_name`), findings and reports in the film are constructed
illustrations, tagged `CONSTRUCTED — PROPOSED` on screen. No real repository, company code, user or
model output was used.

## Tools and assets (all free, local)
- brutalist.art toolkit, `show-tell` skill — `/Users/bapi/Desktop/assignment_two/brutalist.art`
  (git `519fcbb`; no source edited — `./setup --install`'s npm step only synced `runtime/remotion/package-lock.json`). Drawing kit `skills/make/show-tell/templates/iso_kit.py`; approved
  original props `tool-block`, `agent-workstation`, `experiment-bench`, `permission-gate` from
  `templates/iso_originals_25.py`; Remotion components `BrutalistHesitantWriter`, `ClaudeDefinitions`.
- Kokoro-82M via `kokoro-onnx`, voice `am_michael` (Apache-2.0 model; downloaded by `./setup --install`
  from the kokoro-onnx GitHub releases).
- Manim Community 0.20.1, Remotion (the toolkit's pinned version), FFmpeg 9.0.2.
- faster-whisper `base.en` / `small.en` — used only to transcribe the narration for a pronunciation
  check; not part of the film.
- Font: EB Garamond (installed by the toolkit's setup).

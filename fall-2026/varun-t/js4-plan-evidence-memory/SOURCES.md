# Sources, provenance, tools and attribution

Only sources that were actually used are listed. Where something is unknown, it says so and marks **OWNER INPUT NEEDED**.

## 1. External documentation (named by the owner)

| Source | How it was used | How it reached the project |
|---|---|---|
| Greenhouse Job Board API documentation: https://docs.greenhouse.io/job-board.html | Source of the Greenhouse list and detail endpoint shapes, the `meta.total` field, and the instruction not to use `content=true` for the lightweight list or any application endpoint. | **The documentation findings were supplied through ChatGPT assistance and relayed by the owner.** Claude did not fetch the page. The owner has **not** personally verified them. Recorded in [`reviews/endpoint-verification.md`](reviews/endpoint-verification.md). |
| Lever Postings API repository: https://github.com/Lever/postings-api | Source of the Lever list (`?mode=json`) and detail endpoint shapes, `skip`/`limit` paging, and the finding that one list response does not establish completeness. | Same: ChatGPT assistance, relayed by the owner, not fetched by Claude, not personally verified by the owner. |

Whether the ChatGPT summaries match those pages exactly was **not independently checked** by this project. The live responses (section 2) were consistent with the assumed shapes at one moment in time.

## 2. Live endpoints actually contacted (one run, 2026-12-03, about 23:53:35-23:53:58 UTC, 20 requests, all HTTP 200 or 404)

| Provider | URL pattern | Requests |
|---|---|---|
| Greenhouse (GitLab board) | `https://boards-api.greenhouse.io/v1/boards/gitlab/jobs` and `.../jobs/{id}` | 5 (1 list, 4 detail: one 200, three 404) |
| Lever (Palantir board) | `https://api.lever.co/v0/postings/palantir?mode=json` and `.../palantir/{id}` | 15 (1 list, 14 detail, all 200) |

Request-by-request records are in `evidence/run-20261203T235335569519Z/requests.*.jsonl` and `raw/*/captures.jsonl`. No `applyUrl`, `hostedUrl` or `absolute_url` was requested. No other host was contacted by the agent, and no other network request was made by any project code or by any command Claude ran in this repository.

## 3. Inherited data provenance (from JS2/JS3, not created here)

- `data/raw/00.json` (GitLab, Greenhouse public job board), `01.json` (Stripe, Greenhouse), `02.json` (Palantir, Lever public job board) and `data/js2_summary.json` were copied from the owner's JS3 project and preserved in commit `ad08d6e` ("Preserve JS3 starting point for JS4").
- `FILTER.md` (dated 2026-11-25) states they came from JS2 commit `541c81d`, recorded run `20261110T184250624583Z`, 1,332 postings (GitLab 252, Stripe 776, Palantir 304), with the configured Netflix endpoint failing. `data/js2_summary.json` records `exit_code 10, failed_boards 1, requests 4`.
- The JS2 endpoint configuration and the original download bytes are **not** in this repository, so the project can prove the files are unchanged since `ad08d6e` but **not** that they equal the original JS2 downloads. The snapshot's retrieval time is **inferred** from the run id; it is not independently verified.
- `engine.py`, `FILTER.md` and `test_engine.py` are the owner's JS3 work. The fictional persona (Alex Morgan) comes from `FILTER.md`.

## 4. Third-party content in this repository

`evidence/` and `data/raw/` contain full text of public job postings written by GitLab and Palantir (captured from their public job-board APIs), from about 16 KB per Palantir detail posting up to a 5.9 MB Palantir list. They are included **only as evidence** for the course assignment. **Their terms of use and copyright were not reviewed by this project**, and the text is not claimed as the authors' own. **OWNER INPUT NEEDED:** decide whether this evidence may be submitted or shared as is.

## 5. AI tools used

| Tool | What it did | Evidence of attribution |
|---|---|---|
| **Claude Code with Claude Sonnet 5.5** (`claude-sonnet-5-5`), Anthropic | Drafted `PLAN.md` v1.0 and v1.1; wrote the critical review; wrote all Python modules, tests, fixtures and reports; ran the offline tests, the live run and the seeded replay at the owner's instruction; produced the AI-assisted audit; wrote this documentation. | Commits Claude made at the owner's request carry `Co-Authored-By: Claude Sonnet 5.5` (`af63dc1`, `8dd39ba`, `d777383`, `8d000bb`, `1f7b677`, `b847fbe`, and the final documentation commit). Three commits were made by the owner (`e4cd0be` the draft plan, `15af60f` the review, `03aa188` the approval record) and have **no** trailer, although the first two contain AI-authored text. The plan, review and audit documents each state their AI authorship. All commits show the owner's git identity as author. |
| **ChatGPT** (OpenAI) | Supplied the documentation-level findings about the Greenhouse and Lever endpoints. | Stated in `reviews/endpoint-verification.md`, `reviews/approval.md` and here. The exact model and conversation are **not known to this project**. **OWNER INPUT NEEDED:** model name and any prompt/response you wish to cite. |

No other AI tool is known to have been used. **OWNER INPUT NEEDED:** confirm that no other AI tool contributed to the owner's own text (for example in `reviews/approval.md`) or to JS3.

## 6. Software

Python **3.13.5** and its **standard library only**. Modules used: `argparse, ast, atexit, collections, copy, dataclasses, datetime, fcntl, hashlib, html, http.client, io, json, multiprocessing, os, pathlib, random, re, shutil, signal, socket, ssl, stat, subprocess, sys, tempfile, time, unicodedata, unittest, urllib.parse, uuid`. No third-party package, no database, no network library other than `http.client` (used only in `fetch.py`). Version control: git. Operating system: macOS (Darwin 24.6.0).

## 7. Course and references

- Course: Northeastern University INFO 7375, Chapters 10-12 (the plan, the evidence, the memory). The assignment text used is what the owner wrote in the conversation; the official assignment document was not available to the AI.
- **OWNER INPUT NEEDED:** the textbook, lecture notes or papers (if any) to cite for the plan/evidence/memory ideas. None are cited here because none were named; the design is the AI's own, discussed with the owner.

## 8. Attribution of this project's own parts

- Owner decisions, statements and personal verification: [`reviews/owner-verifications.md`](reviews/owner-verifications.md), `reviews/approval.md`, `reviews/audit-seed.md` (seed 7375 chosen by the owner).
- AI work and deterministic scripts: see the "driver's seat" table in [`SIGNOFF.md`](SIGNOFF.md).

# Job-Search Agent 3
## The Filter, the Tool, and the Score

Course: INFO 7375
Student: Varun Tadimeti
Date: November 25, 2026

## Overview

This project implements a deterministic job relevance
filter, evidence-grounded shortlist, read-only tool
server and controlled scoring experiment.

The candidate persona is fictional.

## Toolchain

- Python 3
- Python standard library
- Git
- Node.js 22.22.3
- npm 10.9.8
- Claude Code
- MCP Filesystem server

## Dataset

Original JS2 snapshot: 20261110T184250624583Z
Original JS2 commit: 541c81d

Companies: GitLab, Stripe and Palantir.

Total postings: 1332
Kept: 78
Rejected: 1254
Missing descriptions: 1028

A fourth board failed during the original JS2 run.
It is not treated as a successful empty board.

## Reproduction

Run from the project root.

Baseline tests:

    python -m unittest -v test_engine

Initial dataset scoring and sample generation:

    python audit.py

The audit script refuses to overwrite existing labels.
Do not delete submitted labels merely to rerun it.

Shortlist:

    python shortlist.py

Held-out experiment:

    python experiment.py

Local tool protocol tests:

    python test_tool_server.py

External server setup:

    mkdir -p sandbox_fs
    printf 'Fictional job posting for MCP testing.\n' > sandbox_fs/sample.txt
    npm install --prefix sandbox_fs_runtime @modelcontextprotocol/server-filesystem

External server evaluation:

    python test_external_server.py

Claude registration:

    claude mcp add --transport stdio js3-job-tools -- "$(which python)" "$PWD/tool_server.py"

Claude connection verification:

    claude mcp list

## Observed results

Nine baseline tests passed.
Nine local protocol checks passed.
Four source files remained unchanged during tool tests.
Four evidence-grounded shortlist entries were generated.

The scoring experiment changed two posting scores
but no filtering decisions.

The external server demonstrated both directory
restrictions and write capabilities.

Claude connected successfully but model execution
was blocked by HTTP 429.

## Limitations

- Audit and held-out labels were AI-assisted.
- Independent human judgment is not established.
- 1028 postings lacked descriptions.
- All definite held-out labels were negative.
- No classification improvement was demonstrated.
- Successful Claude tool invocation was not verified.
- Tool tests are not comprehensive security tests.

The system does not apply for jobs, send messages,
access private resumes or establish employment eligibility.

See FILTER.md, reports/, SOURCES.md, FRICTIONAL.md
and SIGNOFF.md for supporting evidence.

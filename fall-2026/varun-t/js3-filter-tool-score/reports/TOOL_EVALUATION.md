# Tool Server Evaluation

Date: 2026-11-25

## Server 1: js3-job-tools

### Declared capabilities

- search_jobs: search local posting titles.
- get_posting: retrieve a posting and source evidence.
- explain_score: explain deterministic scoring.

### Observed behavior

Nine local protocol checks passed:

1. Initialization.
2. Tool discovery.
3. Job search.
4. Posting retrieval.
5. Score explanation.
6. Unknown posting rejection.
7. Invalid limit rejection.
8. Unauthorized tool rejection.
9. Path traversal input rejection.

The actual local client/server messages are
preserved in reports/tool_transcript.json.

Claude Code registered the server successfully
and reported its connection as Connected.

Connection status alone does not establish that
Claude invoked the tools.

### Client authorization boundaries

A compatible client is not entitled to:

- Read arbitrary filesystem paths.
- Modify source evidence.
- Apply for jobs.
- Send emails or messages.
- Access credentials or private resumes.
- Treat relevance scores as proof of eligibility.

### Trust decision

Conditionally trusted for local, read-only
job discovery and score explanations.

Not trusted for autonomous applications or
employment eligibility decisions.

The implementation supports the required message
shape but has not undergone comprehensive MCP
conformance or security testing.

## Server 2: @modelcontextprotocol/server-filesystem

### Declared capabilities

The server advertised 14 tools, including file
reading, writing, editing, moving, searching,
directory creation and directory inspection.

### Observed behavior

The server was installed using npm and tested
against a disposable directory containing
fictional data.

Observed results:

- Initialization succeeded.
- Tool discovery succeeded.
- Reading an allowed file succeeded.
- Reading outside the allowed directory was rejected.
- Writing a disposable file succeeded.

Actual client/server messages are preserved in
reports/external_tool_transcript.json.

### Authorization boundaries

Protocol compatibility does not authorize a client
to read personal files, credentials, private resumes,
or modify project evidence.

The server exposes write capabilities that exceed
the job agent's read-only contract.

### Trust decision

Not approved for integration into the job agent.

Conditionally acceptable for isolated filesystem
tasks with explicit directory and operation limits.

The observed directory restriction is not proof
of comprehensive security.

## Claude integration attempt

Claude Code successfully registered and connected
to js3-job-tools and discovered its three tools.

However, model execution failed with HTTP 429,
usage_limit_reached.

The local protocol transcript is genuine but is
not a Claude-generated tool interaction.

Successful Claude invocation remains unverified.

## Dataset integrity

SHA-256 hashes of four source files were compared
before and after the local protocol checks.

All four files remained unchanged.

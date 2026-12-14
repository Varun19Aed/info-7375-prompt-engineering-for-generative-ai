#!/bin/sh
# Runs one fresh-session Claude review of the committed project. See PROCEDURE.md.
set -e
cd "$(dirname "$0")/.."
git ls-files --error-unmatch audit/OWNER_PREDICTIONS.md >/dev/null 2>&1 || { echo "STOP: commit audit/OWNER_PREDICTIONS.md first."; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "STOP: commit or remove other changes first."; exit 1; }
[ ! -e audit/REVIEW_OUTPUT.md ] || { echo "STOP: a review already exists. The first one is kept."; exit 1; }
copy=$(mktemp -d)/js5-review; mkdir "$copy"
git archive HEAD | tar -x -C "$copy"
rm "$copy/audit/OWNER_PREDICTIONS.md"
commit=$(git rev-parse --short HEAD); began=$(date -u +%Y-%m-%dT%H:%M:%SZ)
[ "$1" = "--dry-run" ] && { echo "dry run: copy ready at $copy, commit $commit, predictions removed, no review started"; exit 0; }
echo "Review started. This can take 5 to 10 minutes."
(cd "$copy" && claude -p "$(cat audit/REVIEW_PROMPT.md)" --model claude-opus-5-5 --strict-mcp-config --disallowedTools "Edit,Write,NotebookEdit,WebFetch,WebSearch,Agent" \
  --allowedTools "Read,Grep,Glob,Bash(python3 -B -m unittest:*),Bash(sh checks/independent_check.sh:*),Bash(jq:*),Bash(shasum:*),Bash(ls:*)" < /dev/null) > "$copy.out"
{ echo "# Fresh-session review: reply, unedited"; echo
  echo "Claude Code, model claude-opus-5-5. Commit $commit. Started $began, saved $(date -u +%Y-%m-%dT%H:%M:%SZ). AI-assisted review, not independent human verification."; echo; echo "---"; echo
  cat "$copy.out"; } > audit/REVIEW_OUTPUT.md
echo "Saved audit/REVIEW_OUTPUT.md"

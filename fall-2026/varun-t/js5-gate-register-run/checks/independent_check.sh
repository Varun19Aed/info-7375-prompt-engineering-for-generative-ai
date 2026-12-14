#!/bin/sh
# Recomputes every fingerprint with jq and shasum. Shares no code with gate.py. Reads only.
# Usage: sh checks/independent_check.sh <root> <run_id> [decision_id]     (root is . or demo/<stage>)
# Without a decision id it compares with the fingerprint printed in proposal.md.
# Written by Claude; run by the owner. It checks content only, not who approved, expiry or reuse.
# It does not compare the TEXT of proposal.md with proposal.json (audit finding 1); agent.py check does.
# The version the owner ran in the controlled failure is kept in demo_code/checks/.
run="$1/runs/$2"; bad=0; n=0; e=0
sha() { jq -cSj . "$1" | shasum -a 256 | cut -d' ' -f1; }
for ref in $(jq -r '.postings[].ref' "$run/proposal.json" | sort); do
  n=$((n + 1))
  want=$(jq -r --arg r "$ref" '.postings[] | select(.ref == $r) | .record_sha256' "$run/proposal.json")
  if [ "$(sha "$run/postings/$ref.json")" != "$want" ]; then echo "MISMATCH posting $ref"; bad=1; fi
done
[ "$n" -gt 0 ] || { echo "no postings found"; bad=1; }
for f in $(jq -r '.evidence | keys[]' "$run/proposal.json"); do   # raw files: exact bytes, not canonical JSON
  e=$((e + 1))
  want=$(jq -r --arg f "$f" '.evidence[$f]' "$run/proposal.json")
  if [ "$(shasum -a 256 "$run/$f" | cut -d' ' -f1)" != "$want" ]; then echo "MISMATCH evidence $f"; bad=1; fi
done
now=$(sha "$run/proposal.json")
if [ -n "$3" ]; then want=$(jq -r .proposal_fingerprint "$1/decisions/$3.json"); label="approved fingerprint:"
else want=$(sed -n 's/^\*\*Fingerprint:\*\* `\(.*\)`.*/\1/p' "$run/proposal.md"); label="shown in proposal.md:"; fi
echo "postings checked:     $n"
echo "evidence files:       $e"
echo "proposal fingerprint: $now"
echo "$label $want"
if [ "$now" != "$want" ]; then echo "MISMATCH proposal"; bad=1; fi
if [ "$bad" = 0 ]; then echo "PASS"; else echo "FAIL"; fi
exit $bad

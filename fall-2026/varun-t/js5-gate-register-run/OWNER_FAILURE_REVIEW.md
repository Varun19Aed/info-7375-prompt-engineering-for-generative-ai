# Owner review of the controlled failure

The failure was deliberately triggered by changing P09's location from New York to Austin. This changed the posting fingerprint even though the original proposal fingerprint remained unchanged. Rebuilding the proposal then changed its fingerprint, making the previous synthetic approval invalid. I personally verified both mismatches using jq and shasum. This demonstrates why checking only the proposal fingerprint is insufficient. Both the underlying posting records and the proposal must be verified, and any modification requires fresh approval.

Varun Tadimeti, 2026-12-14T00:57:28Z

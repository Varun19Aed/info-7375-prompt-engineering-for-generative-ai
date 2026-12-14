# Controlled failure: prediction against result

Attempted 2026-12-14T00:52:48Z on copies, with a SYNTHETIC approval and a SEEDED change. The prediction was committed in `514996f`.

| Check | Stage | Predicted | Observed | Same |
|---|---|---|---|---|
| Posting hashes that differ | control | 0 | 0 | yes |
| Posting hashes that differ | stage1_record_changed | 1 | 1 | yes |
| Posting hashes that differ | stage2_proposal_rebuilt | 0 | 0 | yes |
| Proposal fingerprint matches the approval | control | yes | yes | yes |
| Proposal fingerprint matches the approval | stage1_record_changed | yes | yes | yes |
| Proposal fingerprint matches the approval | stage2_proposal_rebuilt | no | no | yes |
| Owner's independent check | control | PASS | PASS | yes |
| Owner's independent check | stage1_record_changed | FAIL | FAIL | yes |
| Owner's independent check | stage2_proposal_rebuilt | FAIL | FAIL | yes |
| Gate refusal codes | control | none | none | yes |
| Gate refusal codes | stage1_record_changed | RECORD_CHANGED | RECORD_CHANGED | yes |
| Gate refusal codes | stage2_proposal_rebuilt | FINGERPRINT_MISMATCH | FINGERPRINT_MISMATCH | yes |
| Shortlist file exists | control | no | no | yes |
| Shortlist file exists | stage1_record_changed | no | no | yes |
| Shortlist file exists | stage2_proposal_rebuilt | no | no | yes |
| Wrong gate (proposal id only) accepts | control | yes | yes | yes |
| Wrong gate (proposal id only) accepts | stage1_record_changed | yes | yes | yes |
| Wrong gate (proposal id only) accepts | stage2_proposal_rebuilt | yes | yes | yes |

Original run unchanged: yes

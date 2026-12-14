# 7. Evidence

*Drafted by Claude. Claims are traced one by one in [`CLAIM_GRAPH.md`](../CLAIM_GRAPH.md).*

| Kind | Record | Shows |
|---|---|---|
| Human work | [Labels](../evaluation/human_labels.csv), [DEC-1](../decisions/DEC-1.json), [DEC-2](../decisions/DEC-2.json) | What the owner decided |
| Human observation | [Control](../demo/owner_check_control.txt), [stage 1](../demo/owner_check_stage1_record_changed.txt), [stage 2](../demo/owner_check_stage2_proposal_rebuilt.txt) | The owner's jq check, saved before the gate ran |
| External | [Raw responses](../runs/live-1/raw/P14.json), [request log](../runs/live-1/requests.jsonl) | What the job boards returned |
| Agent output | [Frozen decisions](../runs/eval-1/decisions_frozen.json), [comparison](../evaluation/COMPARISON.md) | 3 KEEP, 2 DEFER, 9 SKIP |
| Tests of the released version | [67 passed](../results/tests_run10.txt), [28 of 28 breaks noticed](../results/break_the_gate_run9.txt) | The conditions Claude thought to test. **Seven defects got past them** |
| Tests of the post-audit version | [84 passed](../results/tests_run14.txt), [38 of 38 breaks noticed](../results/break_the_gate_run13.txt) | The defects are fixed, on invented approvals |
| Audit defects, before and after | [Released: fail](../results/audit_tests_on_released_code.txt), [post-audit: pass](../results/audit_tests_on_corrected_code.txt) | The fixes change the behaviour |
| Seeded failure | [Prediction against result](../demo/PREDICTION_VS_RESULT.md) | A stale approval is refused, in the [PROP-1 version](../demo_code/gate.py) of the gate |
| Failed runs, kept | [4 of 24 breaks missed](../results/break_the_gate_run1.txt), [a failing test](../results/tests_run6.txt), [tests broken by the fixes](../results/tests_run11.txt), [3 of 38 breaks missed](../results/break_the_gate_run12.txt) | What did not work first time |

**Attempts to fool the agent** (invented postings, [`tests/test_screen.py`](../tests/test_screen.py)): "react quickly" in a sales job; frontend keywords in a database job; "executive sponsors"; a posting telling the agent to mark it KEEP. All were handled. These tests were written by Claude, before it read the rules' code.

**Disagreements, kept on both sides:** P01 and P10 (agent DEFER, owner SKIP); P03 and P12 (agent SKIP, owner KEEP).

Commands to repeat all of this: [`README.md`](../README.md). The output itself: [artifact](artifact.md)

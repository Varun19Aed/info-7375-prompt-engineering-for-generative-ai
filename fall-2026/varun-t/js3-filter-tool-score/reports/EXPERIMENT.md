# One-Change Scoring Experiment

Date: 2026-11-25

## Parameter origins

R1: Direct frontend/fullstack title, +5.
R2: General software engineering title, +3.
R3: Distinct target technologies, +1 each, capped at 4.
R4: Seniority penalty, -3.
R5: Internship penalty, -3.
Threshold: 5.

These parameters were manually proposed with AI
assistance. They were not learned from training data.

No LLM scoring prompt was used.

## Experimental change

Only React matching changed from case-insensitive
to case-sensitive.

All other rules, weights and thresholds were fixed.

The change was defined before held-out evaluation.

## Measured results

Held-out sample: 20
Definite labels: 16
Uncertain labels: 4

Baseline: TP=0, TN=16, FP=0, FN=0
Candidate: TP=0, TN=16, FP=0, FN=0

Both achieved 100% agreement on definite labels.

Across all 1332 postings:
- Two scores changed from -2 to -3.
- Zero filtering decisions changed.

Both changed postings were Palantir Deployment
Strategist internships containing ordinary-language
uses of the word react.

## Decision

Retain the original baseline as the active filter.
Preserve the candidate implementation for comparison.

The candidate corrects two observed semantic
matching errors, but classification improvement
has not been demonstrated.

## Limitations

All definite held-out labels were negative.
Positive-class recall cannot be estimated.

Labels were AI-assisted and entered by the owner.
Independent human verification is not established.

Four uncertain labels were excluded.
1028 postings lacked descriptions.

Case-sensitive matching could miss legitimate
lowercase technology references.

Persisting parameters and results is not model
training or proof of learning.

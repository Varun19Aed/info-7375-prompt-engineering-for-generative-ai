# Reject Audit

Baseline: FILTER.md version 1.0
Snapshot: JS2 run 20261110T184250624583Z

## Population

Total postings: 1332
Kept: 78
Rejected: 1254
Missing descriptions: 1028

## Sampling

Random seed: 7375
Random rejected sample: 30
Borderline sample: 6
Kept sample: 6
Separate held-out sample: 20

## Results

Random rejects: 29 irrelevant, 1 uncertain.
Borderline: 4 relevant, 2 uncertain.
Kept: 4 relevant, 2 uncertain.

Zero disagreements among 37 definite labels.
Five uncertain labels were excluded.

The labels were suggested by ChatGPT and entered by
the project owner. Independent human verification
has not yet been established.

Zero observed disagreements does not establish
zero population errors. Even with 30 independent
definite observations, zero errors would only imply
an approximate 95% upper error bound of 10% using
the rule of three. Here, uncertainty and AI assistance
further limit that interpretation.

## Observed false friend

Company: Palantir
Title: Deployment Strategist, Internship
ID: Palantir:774cf5c9-bf6a-4d77-bf60-d50ef1beb1a0

Evidence: "react quickly to new stimuli"

The baseline treats the ordinary verb react as
the React JavaScript library.

A second internship posting contains the same
false friend.

This establishes a technology matching error,
not necessarily a final classification error.

## Proposed change

Make React matching case-sensitive.

Keep every other weight, threshold, technology,
and scoring rule unchanged.

Risk: legitimate lowercase references to React
may be missed.

The change will be evaluated on held-out labels
before deciding whether to adopt it.

No improvement is claimed before measurement.

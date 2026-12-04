# Seeded replay results - seed 7375, on real run 20261203T235335569519Z

> **SEEDED REPLAY - FABRICATED INPUTS. Nothing below describes the real job boards. elapsed_real_days: 0. It tests how the pipeline reacts to changed inputs only.**

- run_kind: `seeded_replay`; elapsed_real_days: **0**; network requests: **0**; seed: 7375; directory `evidence/seeded-7375`.
- The replay copied the real run's evidence into `evidence/seeded-7375/inputs/` and changed only the **copy**. Real-run evidence hash unchanged: see the integrity table in `live-run-results-20261203T235335569519Z.md`, and the replay's own check below.
- **None of the mutations below happened on a live job board.** They are labelled fabrications that test how the pipeline reacts to changed inputs.

## Mutations (all `fabricated: true`)

| Operation | Worker | Id | Fabricated |
|---|---|---|---|
| fabricated_404_and_fabricated_complete_list | palantir | 29630180-0f10-4826-801f-12e226d3c7f1 | True |
| fabricated_new_posting | gitlab | 9000000350 | True |
| fabricated_new_posting | palantir | 72af3da8-69bc-4f80-8b4c-77471cb97f4c | True |
| fabricated_location_change | palantir | 4abf26b4-795c-420a-bf22-1ab98db268b4 | True |

## Posting differences between the real run and the mutated copy (18, all fabricated)

| Posting | Dimension / claim | Real run | Mutated copy |
|---|---|---|---|
| GitLab:9000000350 | liveness / live_at_fetch | None  | SUPPORTED live_at_fetch |
| GitLab:9000000350 | location / Remote, FABRICATED | None  | SUPPORTED Remote, FABRICATED |
| GitLab:9000000350 | new / new_to_snapshot | None  | SUPPORTED new_to_snapshot |
| GitLab:9000000350 | new / published_after_snapshot | None  | SUPPORTED published_after_inferred_snaps |
| GitLab:9000000350 | pay / states_range | None  | INSUFFICIENT  |
| GitLab:9000000350 | remote / remote | None  | SUPPORTED remote |
| GitLab:9000000350 | sponsorship / None | None  | INSUFFICIENT  |
| GitLab:9000000350 | work_authorization / None | None  | INSUFFICIENT  |
| Palantir:29630180-0f10 | liveness / live_at_fetch | SUPPORTED live_at_fetch | CONTRADICTED not_found_at_fetch |
| Palantir:4abf26b4-795c | location / New York, NY | SUPPORTED New York, NY | CONTRADICTED FABRICATED, Elsewhere |
| Palantir:72af3da8-69bc | liveness / live_at_fetch | None  | SUPPORTED live_at_fetch |
| Palantir:72af3da8-69bc | location / FABRICATED | None  | SUPPORTED FABRICATED |
| Palantir:72af3da8-69bc | new / new_to_snapshot | None  | SUPPORTED new_to_snapshot |
| Palantir:72af3da8-69bc | new / published_after_snapshot | None  | SUPPORTED published_after_inferred_snaps |
| Palantir:72af3da8-69bc | pay / states_range | None  | INSUFFICIENT  |
| Palantir:72af3da8-69bc | remote / remote | None  | SUPPORTED remote |
| Palantir:72af3da8-69bc | sponsorship / None | None  | INSUFFICIENT  |
| Palantir:72af3da8-69bc | work_authorization / None | None  | INSUFFICIENT  |

## Fresh is not true

- The newest entry in the seeded notes (version 21, written_at `seeded-tick-000021`) falsely says `Palantir:29630180-0f10-4826-801f-12e226d3c7f1` is `live_at_fetch`.
- The (fabricated) raw evidence says HTTP 404; the verifier, which does not read notes, answered **CONTRADICTED not_found_at_fetch**. The freshest claim lost to the evidence.

## Checks on the replay

- Seeded claim check: 160 claims, 0 FAIL (the claims are checked against the mutated copy's own bytes).
- Seeded notes: run_kind `seeded_replay`, version 21, separate file and lock from the real notes.
- Real notes file unchanged by the replay: True.
- Real evidence files modified after the run marker: 0.

Keep apart: real observations (`live-run-results-*`), seeded fabrications (this file) and synthetic fixtures (`tests/fixtures/synthetic/`, used only in tests).

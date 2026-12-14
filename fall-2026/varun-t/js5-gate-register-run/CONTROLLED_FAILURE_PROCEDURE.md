# Controlled failure: procedure, written before it is run

Written by Claude on 2026-12-13. The prediction is [`CONTROLLED_FAILURE_PREDICTION.md`](CONTROLLED_FAILURE_PREDICTION.md), committed in `514996f` and unchanged.

## Departures from the prediction, stated in advance

| Prediction file | What will happen instead | Why |
|---|---|---|
| The owner's real approval is used | A **synthetic** approval, `SYNTHETIC-1`, naming "SYNTHETIC TEST REVIEWER (not a person)" | The owner deferred PROP-1, so no real approval exists |
| The gate accepts the owner only | The demonstration process accepts the synthetic name **in memory only**. `gate.py` is not edited, and run normally it refuses this name | Otherwise `WRONG_REVIEWER` would hide the failure being tested |
| Recovery follows a stale approval | Recovery will be a new proposal, PROP-2, which also answers the owner's deferral | One new proposal serves both |

The predicted results do not change. The seeded change is P09's location, "New York, NY" to "Austin, TX": the first shortlisted posting and a different US city, as predicted.

## Where it runs (added 2026-12-13, after the owner deferred PROP-1 and before the demonstration)

The owner's deferral led to changes in `gate.py` and `agent.py`. Any such change ends PROP-1 (condition A7), so running the demonstration here would add an `OUT_OF_SCOPE` refusal that has nothing to do with the seeded change. It will run in a separate copy of the repository at commit `79eb9e9`, chosen by the owner. Its gate, agent and PROP-1 are the versions PROP-1 was built with. (An earlier draft of this line said `cb4976f`, which differs only by containing the owner's `DEC-1.json`.) The resulting `demo/` folder is then copied back here as evidence.

PROP-2 is the recovery proposal. The owner should decide it **after** the demonstration, so that the decision is a real review of the recovery.

## Steps

1. `prepare` copies the run three times into `demo/`, writes the synthetic approval and seeds the change. It attempts nothing.
2. The owner runs the jq and shasum check on each copy and saves the output.
3. `attempt` refuses to start until those outputs exist. It then tries the release on the two changed copies, and writes `demo/observed.json` and `demo/PREDICTION_VS_RESULT.md`. It runs once; the first result is kept.
4. The owner reads the difference and records the cause and a decision. Claude does not write this.

The same machinery passed on invented postings first (`tests/test_gate.py`, tests 40 and 41). It has not been run on PROP-1.

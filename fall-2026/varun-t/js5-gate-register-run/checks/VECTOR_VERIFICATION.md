# Hash test vector: independent check

**What this checks:** that `jq` and `shasum` follow the canonical rule in [`../APPROVAL.md`](../APPROVAL.md), section 2, on one invented record. **It does not check the gate**, which does not exist yet, or any real posting.

The owner, Varun Tadimeti, ran both checks on 2026-12-13 in a separate terminal with jq 1.7.1 and reported the results. ChatGPT helped build the commands. Claude did not observe the runs.

| Vector | Expected | Reported by the owner | Result |
|---|---|---|---|
| 1. Original (`Nowhere`) | `925d585f21e8b9d8d5835acd94ae20473c34aa6db33110b2094e90c413657741` | `925d585f21e8b9d8d5835acd94ae20473c34aa6db33110b2094e90c413657741` | Match |
| 2. Mutated (`Elsewhere`) | `f6600ccd9abb663a34f704123837b09f3822640fbc36f7941a92f7a1d69949cf` | `f6600ccd9abb663a34f704123837b09f3822640fbc36f7941a92f7a1d69949cf` | Match, and different from vector 1 |

## 1. Commands

Vector 1, as the owner reported it:

```bash
printf '%s' '{"title":"Café — “React” engineer","id":"EXAMPLE-1","n":2,"items":[{"location":"Nowhere","id":"b"},{"id":"a","location":null}]}' | jq -cSj . | shasum -a 256
```

Vector 2 uses the same record with `Elsewhere` in place of `Nowhere`. The owner did not paste the exact command used.

If `checks/owner_vector_output.txt` exists, it holds the output the owner saved from running both.

## 2. Earlier failed attempt

The owner mentioned an earlier `jq` invocation that failed. Its command and error message were not supplied, so they are not reproduced or guessed here.

## 3. Limits

Claude wrote the rule and ChatGPT wrote the command, so the owner's contribution is running it and comparing the result. It is recomputation with a different tool, not a test the owner wrote unaided.

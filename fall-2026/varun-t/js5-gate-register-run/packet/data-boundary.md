# 2. Data boundary

*Drafted by Claude. The full inventory, with storage, retention and deletion, is in [`REGISTER.md`](../REGISTER.md), sections 1 and 8.*

| Data | Class | Enters as |
|---|---|---|
| Postings saved 2026-11-10 and 2026-12-03 | Public | [14 records](../evaluation/records/P01.json) |
| Three postings re-fetched 2026-12-13 | Public | [Raw responses](../runs/live-1/raw/P09.json) |
| Persona | Synthetic | [`persona.json`](../persona.json) |
| Changed postings and test approval | Synthetic, labelled | [`demo/`](../demo/stage1_record_changed/SEEDED_MUTATION.txt) |
| Owner's name, labels, decisions, reviews | **Personal**, published by the owner's choice | [`decisions/`](../decisions/DEC-1.json) |
| Real résumé, contacts, transcripts, credentials | **Personal, excluded** | Nowhere |

**Retention:** until grades are final, plus 30 days. Deleting one synthetic record worked [in this folder](../results/deletion_test.txt); copies on GitHub, Canvas and AI services are outside our control.

**Third-party text:** public does not mean free to republish. The employers' terms were not reviewed.

This limits what the agent can touch: [action-surface map](action-surface-map.md)

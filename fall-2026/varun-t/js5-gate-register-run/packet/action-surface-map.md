# 3. Action-surface map

*Drafted by Claude from the code. "Can" is what the code is able to do. "May" is what the owner allows.*

| Action | Can | May | Control |
|---|---|---|---|
| Read saved postings | Yes | Yes | [Data boundary](data-boundary.md) |
| Fetch from two job boards | Yes, with a flag | Only with the owner's go-ahead, at most 5 requests in total. The released version counted per command; the post-audit version counts them all | [Allow-list and budget](../reused/budgets.json); [3 were made](../runs/live-1/requests.jsonl) |
| Write proposals and logs in `runs/` | Yes | Yes | Files are never overwritten |
| Release one local shortlist | Yes | Only with a valid approval | [Gates](gates.md) |
| Create an approval | No function for it in `gate.py` or `agent.py` | **Never** | But anyone who can write to this folder could forge one |
| Apply, email, message, log in | No function for it | **Never** | [Register, section 3](../REGISTER.md) |

**Hard to undo:** a released file can be deleted, but not un-read. Pushing to GitHub is done by the owner, outside the agent.

**One seam to know about:** `demo_controlled_failure.py` does write an approval, for the demonstration. It is labelled synthetic, names "not a person", and the normal gate refuses that name.

Order of work: [plan](plan.md)

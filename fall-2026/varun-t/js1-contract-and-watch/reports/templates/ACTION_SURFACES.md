# Action surfaces (TEMPLATE: review column is unchecked until a human does it)

What the code can touch. The "How to check" commands let you verify each row yourself.

| Surface | What the code does | Boundary | How to check | Reviewed |
|---|---|---|---|---|
| HTTPS GET to the job board | `jobagent/fetcher.py` GETs one Greenhouse JSON endpoint | Host allow-list in `config.ALLOWED_HOSTS`; redirects followed manually, each hop checked | `grep -n "ALLOWED_HOSTS\|allow_redirects" jobagent/*.py` | [ ] |
| HTTPS POST to Anthropic | `jobagent/judge.py` sends one single-message request per call via the official SDK | Only skills, target_roles, years_experience, posting id/title/description are sent; never name, email, phone | `grep -n "model_view\|messages.create" jobagent/*.py` | [ ] |
| Local file writes | Evidence under `evidence/`, `state.json`, labels CSV, replay dirs | Exclusive-create, read-only evidence files; state written atomically | `grep -n "write_immutable\|os.replace\|\"x\"" jobagent/*.py` | [ ] |
| Credentials | SDK reads `ANTHROPIC_API_KEY` (or an `ant auth` profile) | Never written to logs; missing credentials raise `CredentialsError` | `grep -rn "API_KEY" jobagent` | [ ] |
| Applying, messaging, login, external modification | Not implemented | CONTRACT.md section 3 | `grep -rniE "requests\.(post\|put\|delete\|patch)\|smtp\|login\|apply" jobagent` should show nothing that performs these actions | [ ] |
| Real resume | Loader rejects non-`@example.com` email and non-555 phone | `Resume` validators; `.gitignore` for `data/resume.real*.json` | `python -m pytest tests/test_privacy_and_prompts.py -q` | [ ] |

TODO(human): add any surface I missed. Reviewer name/date: TODO(human)

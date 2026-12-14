"""Raw re-fetched responses against JS4's captures of 2026-12-03, field by field. Run from the project folder, beside the JS4 folder."""
import json
from pathlib import Path

J = Path('../js4-plan-evidence-memory/evidence/run-20261203T235335569519Z/raw')
for ref, b, i in [('P07', 'palantir', '71ed917e-850a-484b-9454-fa66bdf24540'), ('P09', 'palantir', '2da4be12-bc7a-4950-87db-e9d68d955ff7'), ('P14', 'gitlab', '8922249002')]:
    a = json.loads((J / b / (i + '.capture')).read_bytes())
    n = json.loads(Path('runs/live-1/raw/%s.json' % ref).read_bytes())
    diff = [k for k in sorted(set(a) | set(n)) if a.get(k) != n.get(k)]
    print(ref, 'id match', str(n['id']) == i, '| top-level fields', len(n), '| fields that differ from 2026-12-03:', diff or 'none')
    for k in diff:
        print('   ', k, str(a.get(k))[:200], '->', str(n.get(k))[:200])
    print('   fields:', ', '.join(sorted(n)))
    txt = json.dumps(n, ensure_ascii=False).lower()
    print('   word counts:', {w: txt.count(w) for w in ('sponsor', 'visa', 'citizen', 'clearance', 'authoriz', 'h-1b', 'h1b')}, '| dates:',
          {k: n[k] for k in n if k in ('updated_at', 'first_published', 'createdAt', 'application_deadline')})

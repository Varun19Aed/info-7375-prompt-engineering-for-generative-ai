"""Compares the released file with the approved proposal and the raw responses. Does not import gate.py. Run from the project folder."""
import hashlib
import json

t = open('runs/live-2/released/shortlist.md').read()
p = json.load(open('runs/live-2/proposal.json'))
log = next(x for x in map(json.loads, open('gate_log.jsonl')) if x['event'] == 'RELEASED')
print('SHA-256 equals the gate log:', hashlib.sha256(t.encode()).hexdigest() == log['sha256'], log['sha256'])
keep = [x for x in p['postings'] if x['decision'] == 'KEEP']
other = [x for x in p['postings'] if x['decision'] != 'KEEP']
miss = []
for x in keep:
    b = t[t.index('- **' + x['title']):].split('\n\n')[0]
    for c in x['cautions']:
        if '[%s]' % c['tag'] not in b.splitlines()[0] or c['text'] not in b or (c['quote'] or '').lstrip('- ') not in b:
            miss.append((x['ref'], c['tag']))
    miss += [(x['ref'], r) for r in x['requirements'] if r[2:] not in b]
    miss += [(x['ref'], k) for k in ('url', 'salary', 'location', 'liveness') if x[k] not in b]
    raw = json.load(open('runs/live-2/raw/%s.json' % x['ref']))
    print(x['ref'], '|', ' / '.join(c['tag'] for c in x['cautions']), '| requirements:', len(x['requirements']), '| raw title matches:',
          (raw.get('title') or raw.get('text')).strip() == x['title'])
miss += [('limitation', l) for l in p['limitations'] if l not in t]
print('limitations shown:', sum(l in t for l in p['limitations']), 'of', len(p['limitations']))
print('missing from released file:', miss or 'nothing')
print('skipped or deferred jobs that appear:', [x['ref'] for x in other if x['url'] in t] or 'none')

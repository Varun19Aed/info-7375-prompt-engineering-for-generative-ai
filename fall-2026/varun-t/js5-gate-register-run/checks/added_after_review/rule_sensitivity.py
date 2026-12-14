"""What if any frontend wording in a Require section counted? In memory only. Run from the project folder."""
import glob
import json
import sys

sys.path[:0] = ['.', 'reused']
import screen

P = json.load(open('persona.json'))
base = json.load(open('runs/eval-1/decisions_frozen.json'))
print("What if any frontend wording in a Require section counted as naming the target work? (in memory only; rules unchanged)")
for f in sorted(glob.glob('evaluation/records/*.json')):
    assert screen.screen(json.load(open(f)), P) == base[f[-8:-5]]
print("First: the unchanged rules reproduce all 14 frozen decisions exactly.")
real = screen.names_target_work
screen.names_target_work = lambda s, t: bool(real(s, t) or (s == "required" and screen.has(screen.FRONTEND, screen.plain(t))))
for f in sorted(glob.glob('evaluation/records/*.json')):
    ref = f[-8:-5]
    d = screen.screen(json.load(open(f)), P)
    if d != base[ref]:
        print(ref, base[ref]['decision'], '->', d['decision'], [x['code'] for x in d['reasons']], '| clearance:', d['clearance']['status'])

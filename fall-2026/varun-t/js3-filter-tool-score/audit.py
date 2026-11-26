import csv,json,random
from pathlib import Path
from engine import load,score
out=Path('reports');out.mkdir(exist_ok=True)
rows=[dict(p,**score(p)) for p in load()]
(out/'scored.json').write_text(json.dumps(rows,indent=2))
rng=random.Random(7375)
reject=[p for p in rows if not p['keep']]; kept=[p for p in rows if p['keep']]
a=rng.sample(reject,30); used={p['id'] for p in a}
b=sorted([p for p in rows if p['id'] not in used],key=lambda p:(abs(p['score']-4.5),p['id']))[:6];used.update(p['id'] for p in b)
c=rng.sample([p for p in kept if p['id'] not in used],min(6,len([p for p in kept if p['id'] not in used])));used.update(p['id'] for p in c)
h=rng.sample([p for p in rows if p['id'] not in used],20)
for name,groups in [('audit',[('random_reject',a),('borderline',b),('kept',c)]),('heldout',[('heldout',h)])]:
    path=out/(name+'.csv')
    if path.exists(): raise SystemExit(f'{path} exists; refusing to overwrite labels')
    with path.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['group','id','title','location','description','human_relevant','reason'])
        for group,ps in groups:
            for p in ps:w.writerow([group,p['id'],p['title'],p['location'],p['description'],'',''])
print('Total:',len(rows),'Kept:',len(kept),'Rejected:',len(reject),'Missing descriptions:',sum(not p['description'] for p in rows))
print('Audit:',len(a),len(b),len(c),'Heldout:',len(h))

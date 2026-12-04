import json,re,html
from pathlib import Path
ROOT=Path(__file__).resolve().parent
TECH={'React':r'react','Angular':r'angular','TypeScript':r'typescript','JavaScript':r'javascript','Node.js':r'node\.js'}
def match(pattern,text):
    return bool(re.search(r'(?<!\w)(?:'+pattern+r')(?!\w)',text,re.I))
def clean(text):
    return html.unescape(re.sub(r'<[^>]+>',' ',html.unescape(text or '')))
def load():
    out=[]
    for i,company in enumerate(['GitLab','Stripe','Palantir']):
        raw=json.loads((ROOT/'data/raw'/f'{i:02}.json').read_text())
        for p in raw if isinstance(raw,list) else raw['jobs']:
            loc=p.get('location') or p.get('categories',{}).get('location','')
            if isinstance(loc,dict): loc=loc.get('name','')
            if i==2:
                desc='\n'.join([p.get('descriptionPlain') or clean(p.get('description')), *[clean(x.get('text'))+' '+clean(x.get('content')) for x in p.get('lists',[])],p.get('additionalPlain') or clean(p.get('additional'))])
            else: desc=clean(p.get('content'))
            out.append(dict(id=company+':'+str(p['id']),company=company,title=p.get('title') or p.get('text',''),location=loc,url=p.get('absolute_url') or p.get('hostedUrl',''),description=desc.strip(),source=f'data/raw/{i:02}.json'))
    return out
def score(p,threshold=5):
    t=p['title']; d=p['description']; reasons={}
    if match(r'front[- ]?end|full[- ]?stack',t): reasons['R1']=5
    elif match(r'software engineer|software developer|software development engineer',t): reasons['R2']=3
    hits=[k for k,v in TECH.items() if match(v,d)]
    reasons['R3']=min(4,len(hits))
    if match(r'senior|staff|principal|director',t): reasons['R4']=-3
    if match(r'intern|internship',t): reasons['R5']=-3
    s=sum(reasons.values())
    return dict(score=s,keep=s>=threshold,reasons=reasons,technologies=hits)

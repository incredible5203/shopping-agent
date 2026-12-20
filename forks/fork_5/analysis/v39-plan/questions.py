"""Visible question forms and next replies. Exact templates reduce ambiguity. No causal inference."""
import csv, json, lzma, sys, re
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants39 import OUT,write
D=Path(sys.argv[1]).resolve()
labels={}
for line in (D/'iso/problems/work/replies_by_class.txt').read_text().splitlines():
    label,_,n,w,_,a=line.split('\t',5)
    key=(int(n),w,a)
    assert key not in labels
    labels[key]=label
def records(n):
    if n==59:
        for f in sorted((D/'official/r59/feedback').glob('*.json')):yield json.loads(f.read_bytes())
        return
    with lzma.open('notes/race52-57-main-Codex/source/race57.jsonl.xz' if n==57 else 'winners/research/race58-2026-12-19/feedback.jsonl.xz','rt') as f:
        for line in f:
            if line.strip():
                r=json.loads(line)
                yield r.get('body',r)
rows=[]
for n in (57,58,59):
    for ep,o in enumerate(records(n)):
        calls=[]
        for s in o['interaction']:
            if not s.get('shopper_message'):continue
            w=o['family']
            a=labels[n,w[:5],s['shopper_message'].strip()]
            q=s['message'].strip()
            m=re.fullmatch(r'What ([^?]+?) would you like for the (.+)\?',q,re.I)
            form='other'
            if m:
                form='listed' if re.search(r'\bor\b|,',m[1],re.I) else 'plain'
            calls.append(dict(race=n,world=w,task=o['task_id'],episode=ep,step=s['step_index'],form=form,label=a))
        for i,c in enumerate(calls):
            rows.append(dict(**c,previous=calls[i-1]['label'] if i else 'first',following=calls[i+1]['label'] if i+1<len(calls) else 'last'))
assert len(rows)==2998
result=[]
for n in (57,58,59,'all'):
    sample=[r for r in rows if n in ('all',r['race'])]
    for form in ('plain','listed','other'):
        selected=[r for r in sample if r['form']==form]
        c=Counter(r['label'] for r in selected)
        result.append(dict(race=n,form=form,total=len(selected),**{label:c[label] for label in ('confused','one_at_a_time','indifferent','ack','disclosure')},
            first=sum(r['previous']=='first' for r in selected),first_disclosures=sum(r['previous']=='first' and r['label']=='disclosure' for r in selected)))
    for a in ('one_at_a_time','confused','indifferent','ack'):
        cases=[r['following'] for r in sample if r['label']==a]
        print(n,a,len(cases),cases.count('last'),cases.count('disclosure'))
write('questions.csv',result)
c=Counter((r['race'],r['label'],r['following']) for r in rows)
write('transitions.csv',[dict(race=n,answer=a,next_reply=b,count=k) for (n,a,b),k in sorted(c.items())])

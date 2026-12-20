"""Measure repeat topics within one conversation, separately from repeats on other attempts."""
from collections import Counter
import itertools, json, re, runpy, sys, io, contextlib
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    D=runpy.run_path(str(Path(__file__).with_name('dialogue-Codex.py')))
def topics(q):
    m=re.fullmatch(r'What (.+?) would you like for the (.+?)\?',q)
    if m:return m[2],frozenset(re.split(r', | or ',m[1]))
def report(rows):
    counts=Counter()
    examples={}
    for e,t,world,passed,turns in rows:
        counts['episodes']+=1
        counts['turns']+=len(turns)
        tags=set()
        tagged=[(i,topics(q),q,reply,D['label'](reply))for i,q,reply in turns]
        counts['parsed']+=sum(k is not None for i,k,q,a,g in tagged)
        for (i,k,q,a,g),(m,l,r,b,h) in itertools.combinations(tagged,2):
            if not k or not l or k[0]!=l[0] or not k[1]&l[1]:continue
            action='same slots' if k==l else 'narrower' if l[1]<k[1] else 'broader' if k[1]<l[1] else 'partial'
            for key in ('any overlap',action,g+' -> '+h):
                counts['pairs/'+key]+=1
                tags.add(key)
            if a!=b and g==h:
                tags.add('different words in same class')
                counts['pairs/different words in same class']+=1
            examples.setdefault(action,dict(task=t,episode=e,steps=[i,m],questions=[q,r],classes=[g,h]))
        for tag in tags:counts['episodes/'+tag]+=1
    return dict(counts=counts,examples=examples)
print(json.dumps(dict(train=report(D['rows']),Markety=report(D['raw'])),sort_keys=True,indent=1))

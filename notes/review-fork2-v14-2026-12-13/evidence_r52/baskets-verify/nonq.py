import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import re
D,R,by,T,info=load()
lim={t:max(len(r['msgs']) for r in g) for t,g in by.items()}
Q=re.compile(r"\b(what|which)\b.*\b(would you like|do you want|prefer|should)\b|\bany (preference|particular)\b|\bdo you have a preference\b",re.I)
for ag in ('train','sasu_v8','Curlew2'):
    print('=====',ag)
    for r in R:
        if r['agent']!=ag: continue
        w=[s for s,k,c,a in r['seq'] if k=='w']
        for s,m,rep,nt in r['msgs']:
            if not Q.search(m) or (w and s>w[-1]):
                print(f"  {r['task']} {r['family'][:6]} {r['val']} sh{T[r['task']]['shape']} pass={int(r['passed'])} field={T[r['task']]['npass']}/46 lim={lim[r['task']]} sent={len(r['msgs'])} step{s} carts@{w[:4]} | {m[:150]} -> {rep[:70]}")

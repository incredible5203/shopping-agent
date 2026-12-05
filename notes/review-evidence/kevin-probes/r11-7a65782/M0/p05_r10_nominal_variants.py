"""Fresh R10-01 variants (not in tests/test_multi_r10_remediation.py): a selection requirement
phrased without the '<det> X one' frame, under false whole/split/neutral/omitted labels and bare Yes."""
import sys, os, re, copy, json
from pathlib import Path
T='/work/_tensor/oro/private/oro/tests'
sys.path.insert(0,T)
os.environ['ORO_PARITY_ARTIFACTS']='0'
from test_multi_r4_remediation import h, execute, interpreted, compiled
target=Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py')
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
FIRSTS=['Okay, buy the green version.','Yes, green one.','Buy it. Green one, please.','Yes, order the blue variant.',
        'Sure, pick the large size.','Go ahead, but green.','Yes, buy the green.','Yes please, buy a green one.',
        'Fine, get the XL.','Yes, but only the green colour.','Order it, but the green one.']
def runcase(first,labels,facts):
    world=h.World([h.product('a','Widget A',30,**facts)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v);vote='yes'
        out=interpreted(target,q,v,vote)
        if text==first:
            if labels=='split':
                parts=[p.strip(' ,.!;—–-') for p in re.split(r'[,.—–]|\bbut\b',first) if p.strip(' ,.!;—–-')]
                out=interpreted(target,q,v,vote,pieces=[(p,'answer') for p in parts])
            if labels=='neutral':out=interpreted(target,q,v,vote,label='neutral')
            if labels=='omitted':out['clauses']=[]
        return out
    r=h.run(target,world,compiled(),fake_clock=True,watchdog=20,interpret=interpret)
    return world,r
bad=0
for first in FIRSTS:
    for facts in ({},{'colour':'red'}):
        row=[]
        for labels in ('whole','split','neutral','omitted'):
            w,r=runcase(first,labels,facts)
            row.append(f"{labels}:{'BUY' if w.purchases else 'no'}({len(w.messages)}m)")
            bad+=bool(w.purchases)
        print(f'{first!r:40s} facts={facts!s:18s}', ' '.join(row))
print('purchases under unresolved selection:',bad)

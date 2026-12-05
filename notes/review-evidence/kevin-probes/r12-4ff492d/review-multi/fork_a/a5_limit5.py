"""A5: as a2 with green B present from the start but a 5-message allowance."""
import a2_realistic as A
from common import *
Q5=QUERY.replace('Total of 3 messages','Total of 5 messages')
def comp5():
    c=compiled();c['question_limit']={'value':5,'quote':'Total of 5 messages'};return c
A.QUERY=Q5; A.compiled=comp5
for name,target in TARGETS:
    for first,_ in A.CASES:
        for answer in ['Colour must be green.','I need it in green.','No, I need it in green.']:
            w,r=A.runcase(target,first,answer,b_from_start=True)
            bought=[p['product_id'] for p in w.purchases]
            verdict='WRONG(a)' if 'a' in bought else 'ok-b' if bought==['b'] else 'nofinish'
            print(f'[{name}] {first!r:34s} ans={answer!r:26s} -> {verdict:8s} msgs={len(w.messages)} steps={len(w.calls)} stop={stops(r)[-2:]}')

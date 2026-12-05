import a2_realistic as A
from common import *
Q5=QUERY.replace('Total of 3 messages','Total of 5 messages')
def comp5():
    c=compiled();c['question_limit']={'value':5,'quote':'Total of 5 messages'};return c
A.QUERY=Q5; A.compiled=comp5
for name,target in TARGETS:
    w,r=A.runcase(target,'Green, get that one.','Colour must be green.',b_from_start=True)
    print(name,w.purchases,stops(r)[-2:])
    for q,a in zip(w.messages,w.replies): print('  Q:',q[:250]); print('  A:',a)
    print('  calls',[c['name']+str(c['args'])[:40] for c in w.calls])

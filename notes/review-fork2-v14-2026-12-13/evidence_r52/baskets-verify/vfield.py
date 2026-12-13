import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
prm=[r for r in R if r['cat']=='process_requirement_missed' and T[r['task']]['npass']>0]
miss=[r for r in prm if held[r['task']]-r['heard']]
allacc=[r for r in miss if r['final'] and set(r['final'])<=T[r['task']]['acc'] and len(r['final'])>=T[r['task']]['shape']]
noheld=[r for r in prm if not held[r['task']]]
print('field PRM failures on passable tasks',len(prm),'| with an unheard held pair',len(miss),'| of which final cart all accepted (and >= shape lines)',len(allacc),'| PRM on tasks with no held pair',len(noheld))
print('all failure cats on passable tasks',collections.Counter(r['cat'] for r in R if not r['passed'] and T[r['task']]['npass']>0))
# passes: do passing runs always hear all held pairs?
ps=[r for r in R if r['passed']]
print('passing runs',len(ps),'missing a held pair',sum(1 for r in ps if held[r['task']]-r['heard']))

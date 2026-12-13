import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
for ag in ('train','sasu_v8','Curlew2'):
    rr=[r for r in R if r['agent']==ag and r['family'].startswith('w-8e8a')]
    three=[r for r in rr if len(r['final'])==3 and r['term']=='placed_order']
    s3=[r for r in rr if T[r['task']]['shape']==3]
    print(ag,'w-8e8a 3-line final carts placed',len(three),'passed',sum(r['passed'] for r in three),
          '| shape-3 tasks runs',len(s3),'passed',sum(r['passed'] for r in s3),'tasks',sorted({r['task'] for r in s3}),
          '| 3-line carts on shape-3 tasks',sum(1 for r in s3 if len(r['final'])==3),'passed',sum(r['passed'] for r in s3 if len(r['final'])==3))
    print('    3-line carts by task:',collections.Counter((r['task'],T[r['task']]['shape'],r['passed']) for r in three))

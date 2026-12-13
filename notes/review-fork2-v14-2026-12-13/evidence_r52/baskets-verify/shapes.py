import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
from math import comb
D,R,by,T,info=load()
print('tasks',len(T),'shape dist',collections.Counter(v['shape'] for v in T.values()))
ties=[(t,v['sizes']) for t,v in T.items() if v['sizes'] and len([k for k,c in v['sizes'].items() if c==max(v['sizes'].values())])>1]
print('shape ties',len(ties),ties[:10])
print('tasks passed by declining',sum(1 for v in T.values() if v['ndecl_pass']), 'tasks with 0 field passes',sum(1 for v in T.values() if v['npass']==0))
for a in ['train','sasu_v8','Curlew2']:
    rr=[r for r in R if r['agent']==a]
    sev=[r for r in rr if T[r['task']]['shape']>=2]; one=[r for r in rr if T[r['task']]['shape']==1]; z=[r for r in rr if T[r['task']]['shape']==0]
    print(a,'several',len(sev),sum(r['passed'] for r in sev),'one',len(one),sum(r['passed'] for r in one),'shape0',len(z),sum(r['passed'] for r in z))
    for f in sorted(set(r['family'] for r in rr)):
        s=[r for r in sev if r['family']==f]; o=[r for r in one if r['family']==f]
        print('   ',f[:6],'several',sum(r['passed'] for r in s),'/',len(s),' one',sum(r['passed'] for r in o),'/',len(o))

import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
for t in sorted(T):
    if T[t]['shape']<2 or not T[t]['family'].startswith('w-8e8a') or not held[t]: continue
    row=[t]
    for ag in ('train','sasu_v8'):
        rr=[r for r in by[t] if r['agent']==ag]
        row.append((ag,sum(len(held[t]&r['heard']) for r in rr),'/',len(held[t])*len(rr),'pass',sum(r['passed'] for r in rr)))
    print(*row)

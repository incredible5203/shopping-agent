import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
ok=lambda r:[m for m in r['msgs'] if not m[2].startswith('ERROR')]
lim={t:max(len(ok(r)) for r in g) for t,g in by.items()}
for ag in ('train','sasu_v8'):
    print('=====',ag)
    for r in R:
        if r['agent']!=ag or len(ok(r))>=lim[r['task']]: continue
        t=T[r['task']]
        miss=sorted(held[r['task']]-r['heard'])
        sv=[x['passed'] for x in by[r['task']] if x['agent']==('sasu_v8' if ag=='train' else 'train')]
        print(f" {r['task']} {r['family'][:6]} {r['val']} sh{t['shape']} field {t['npass']}/46 pass={int(r['passed'])} {r['term']} sent {len(ok(r))}/{lim[r['task']]} steps {r['steps']} other-agent passes {sum(sv)}/2 unheard-held {miss}")
        for x in r['rep']: print(f"     {x['step']} {x['msg'][:100]} -> [{x['cls']}] {x['rep'][:60]}")

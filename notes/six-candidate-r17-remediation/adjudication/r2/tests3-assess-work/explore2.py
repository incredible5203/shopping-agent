import json, gzip, sys
exec(open('explore1.py').read().split("c = json.load")[0])
def s(x):
    w = x['world']; return f"steps={x['env_steps']:>2} inf={x['inference_calls']:>2} orders={[(o['lines'][0]['id'],o['charged'],o['step']) for o in w['orders']]} dec={[d['step'] for d in w['declines']]} fin={x['finished']} msgs={len(w['messages'])} replies={len(w['replies'])} dlg={len(x['dialogue'])}"
for o in range(76):
    a, b = eps['control'][o], eps['current'][o]
    cs = case(o)
    same = compare.views(a) == compare.views(b)
    if o >= 38:
        if not same: print('CONTROL-SLOT DIFF', o)
        continue
    print(o, {k:v for k,v in cs.items() if k!='role'})
    print('   control', s(a), a['candidate']['identity'])
    print('   current', s(b), b['candidate']['identity'])

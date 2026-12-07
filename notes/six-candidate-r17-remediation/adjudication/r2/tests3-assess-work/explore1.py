import json, gzip, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired')
import compare
RUN = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-3'
TARGETS = (("current","S0"),("current","S1"),("control","S0"),("control","S1"))
def case(o):
    role, slot = TARGETS[o // 19]; j = o % 19
    if j < 3:
        s, w = ((4,38),(38,4),(38,38))[j]
        return dict(role=role, slot=slot, case='step_cap', source_steps=s, world_steps_cap=w)
    k = j - 3
    return dict(role=role, slot=slot, case='budget_ownership', source_budget=(405,300)[k//8], store_unit=('team','none')[(k%8)//4], mode=('faithful','erase_both','omit_unit','erase_just_budget')[k%4])
eps = {}
for side in ('control','current'):
    d = json.loads(gzip.open(f'{RUN}/{side}/r17-assessment-single.json.gz','rt').read())
    eps[side] = d['cases'][0]['episodes']
    assert [e['ordinal'] for e in eps[side]] == list(range(76))
c = json.load(open(f'{RUN}/comparison.json'))['changed']['replay::r17-assessment-single::<unmarked>']
canon = lambda row: json.dumps(compare.views(row), sort_keys=True, default=str)
sa = sorted(eps['control'], key=canon); sb = sorted(eps['current'], key=canon)
for e in c['episodes']:
    i = e['index']
    a, b = sa[i], sb[i]
    ca, cb = case(a['ordinal']), case(b['ordinal'])
    def s(x):
        w = x['world']; return f"steps={x['env_steps']} inf={x['inference_calls']} orders={[(o['lines'][0]['id'],o['charged'],o['step']) for o in w['orders']]} dec={[d['step'] for d in w['declines']]} fin={x['finished']} {x['candidate']['file']}"
    print(i, e['category'], 'ORD', a['ordinal'], b['ordinal'], 'SAMECASE' if a['ordinal']==b['ordinal'] else 'CROSS')
    print('   a', {k:v for k,v in ca.items() if k not in('role',)}, s(a))
    print('   b', {k:v for k,v in cb.items() if k not in('role',)}, s(b))
    # verify the comparison diff matches
    assert compare.differing(compare.views(a), compare.views(b)) == e['differences'], i

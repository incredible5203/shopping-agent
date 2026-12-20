"""Measure blocked actions, actual tools and decisions on the preserved mixed tasks."""
from collections import Counter
import json
def summarize(rows,field):
    counts=Counter()
    repeats=Counter()
    for r in rows:
        a=r[field]
        counts['visits']+=1
        counts['correct']+=r['grade']
        counts['orders']+=r['final']['decision']=='order'
        counts['wrong']+=r['final']['decision']=='order' and not r['grade']
        for k in ('steps','messages','model_calls','cost'):counts[k]+=r[k]
        dup=sum(x==y for x,y in zip(a,a[1:]))
        repeats.update(x[0]for x,y in zip(a,a[1:])if x==y)
        counts['consecutive']+=dup
        counts['with_repeat']+=bool(dup)
    counts['cost']=round(counts['cost'],6)
    return dict(counts,repeated_tools=dict(repeats))
def report(pack,stress):
    assert len(pack)==138 and len(stress)==74
    groups={name:summarize([r for r in pack if r['scenario']==name],'acts') for name in sorted({r['scenario'] for r in pack})}
    assert len(groups)==23 and all(i['visits']==6 for i in groups.values())
    counts=Counter()
    visits=Counter()
    for r in stress.values():
        counts.update(r['holds'])
        visits.update(r['holds'].keys())
    return dict(mixed=summarize(pack,'acts'),tasks=groups,stress=summarize(stress.values(),'actions'),
        holds=dict(counts),affected=dict(visits),repeated=sum(sum(r['holds'].values())>1 for r in stress.values()),
        wrong=sorted(k for k,r in stress.items()if r['final']['decision']=='order'and not r['grade']))
def check(v,q=None):
    records=v['V']['prior']
    pack,stress=[records[k]['v75']|records[k]['k']for k in ('pack','stress')]
    d=report(list(pack.values()),stress)
    if q is not None:
        assert d==report(*(json.loads((q/f'{k}-nrac.json').read_bytes())for k in ('pack','stress')))
    return d

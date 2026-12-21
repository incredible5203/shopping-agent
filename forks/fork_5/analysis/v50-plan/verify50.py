"""Pin frozen v49, replay ledgers and verify the proposed changes without installing them."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog50 import *
from routes47 import ex38
FREEZE="a71c44cc9e17c809d321b65f74c0ac0e4e8ff8e4"
BUILD="4ed6e1c6164cf9422353409a1ecc296f9faaf16f"
HASH="ec8637ae901ca8b9f2ca74d9c5bae5ed7283453ac9c3cd9034dc9314c2f6b527"
def baseline():
    assert __debug__ and Path.cwd()==rel.ROOT and rel.SHA==sha(BASE.encode())
    for name in rel.SOURCES:
        assert rel.git(FREEZE,F/name)==BASE.encode()
        if name!='agent_v49.py':assert rel.git(BUILD,F/name)==BASE.encode()
    rec=rel.read('../../agent_v49.json')
    assert rec['build_commit']==BUILD and rec['gates']['ok']
    assert rel.git(FREEZE,F/'agent_v49.json')==(F/'agent_v49.json').read_bytes()
    for path in R9.iterdir():
        if path.is_file():assert rel.git(BUILD,path)==path.read_bytes(),path
    for name in ('tests','panels'):
        assert rel.read('agent-'+name+'.json')['groups']==rel.read('dist-'+name+'.json')['groups']
    graph=packed('dependencies.json.xz')
    related=rows('related.csv')
    methods={r['method'] for r in related}
    assert len(graph['functions'])==1138 and len(graph['fields'])==535
    assert graph['control']==dict(build=BUILD,sha256=rel.SHA,bytes=rel.SIZE)
    assert (len(methods),len(related),len({r['stage'] for r in related}))==(266,752,42)
    assert methods<=graph['functions'].keys()
    assert {'CartGate.property_conflict','Loom.carry_out','Runtime.note_seen','Interview.hear_answer'}<=methods
    sizes=read('sizes.json')
    assert set(sizes)==set(ARMS)
    for a in ARMS:
        b=trial(a).encode()
        assert len(b)+89<900000 and sizes[a]==dict(bytes=len(b),sha256=sha(b))
    assert sizes[FINAL]==dict(bytes=899245,sha256=HASH)
    if '--full' in sys.argv:assert check()==sizes
    s=trial(FINAL)
    gate=rel.gate.b
    gate.use_line('fork_5')
    tree=ast.parse(s)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(s)+gate.explanatory_text(s)
    assert not gate.new_identity(tree)[0]
    mod=rel.ex.load(s)
    assert sorted({mod.LIGHT,mod.HEAVY,mod.SPARE})==rel.read('source.json')['models']
    assert mod._Limits().spend_hard==.048855
    return dict(control=rel.SHA,freeze=FREEZE,build=BUILD,selected=FINAL,sha256=HASH,bytes=len(s.encode()),
                related=len(related),definitions=1138,fields=535,methods=len(methods),areas=len({r['stage'] for r in related}))

def historical():
    orig=rel.read('agent-tests.json')['groups']
    ordinary=read('ordinary-'+FINAL+'.json')
    extra=read('additional-'+FINAL+'.json')
    for record in (ordinary,extra):
        assert record['base']==rel.SHA and record['source']==HASH
    assert set(extra['groups'])=={'compare','history'}
    assert ordinary['groups'].keys()==orig.keys()-extra['groups'].keys()
    assert len(ordinary['groups'])==241
    lines=[]
    for k,v in sorted(ordinary['groups'].items()):
        assert v==orig[k],k
        lines.append(dict(group=k,equal=v['equal'],normalized=bool(v.get('normalized')),control=digest(orig[k]),candidate=digest(v)))
    output('historical.csv',table(lines))
    d={**ordinary['groups'],**extra['groups']}
    assert len(d)==243
    output('inherited-'+FINAL+'.json',d)
    failures={k for k,v in d.items() if k not in ('compare','history') and not v['equal']}
    assert sorted(failures)==rel.read('../v49-plan/summary.json')['legacy']['strict_differences']
    assert d['history']['verified'] and d['history']['checks']==orig['history']['checks']
    assert d['evidence37']['assertion']==['XPSO','extra37','decimal/yes/0/4/one/revise']
    z=d['compare']
    assert z['sha256']==HASH and z['bytes']==899245 and z['control']==dict(bytes=rel.SIZE,sha256=rel.SHA,build=BUILD)
    assert sorted(z['changed'])==['Interview.hear_answer'] and not z['new_matches']
    assert z['reachable']==1138 and z['peers']==rel.read('audit.json')['peers']
    assert z['inventory']==sha(ex38.encode(sorted(r['sha256'] for r in rel.read('audit.json')['comparisons'])).encode())
    return dict(strict_differences=sorted(failures),matched=241-len(failures),
        normalized=sum(bool(v.get('normalized')) for v in d.values()),comparison=z)
def other():
    import panels49 as panels
    want=panels.expected()
    actual=packed('other-'+FINAL+'.json.xz')
    assert set(actual)=={k for k in want if not k.startswith(('basket/','study/'))}
    assert [k for k in actual if want[k]!=actual[k]]==['fresh']
    changes=[]
    for i,(before,after) in enumerate(zip(want['fresh'],actual['fresh'],strict=True)):
        if before==after:continue
        assert before['panel']==after['panel']=='answer' and before['fault']==after['fault']=='revised'
        assert before['grade']==0 and after['grade']==1 and before['score']==after['score']==0
        assert before['contacts']==after['contacts']==2 and before['answer2']==after['answer2']
        assert after['micro']<=48855 and after['steps']<=after['steps_allowed'] and before['calls']==after['calls']
        changes.append(dict(index=i,product=after['product'],text=after['answer2'],old=before['amount'],new=after['amount'],
            delta_steps=after['steps']-before['steps'],delta_micro=after['micro']-before['micro'],score=after['score']))
    assert len(changes)==8
    output('diagnostic.csv',table(changes))
    visits=panels.old.visits(packed('prior-EF.json.xz'))
    additions=dict(full=packed('old-EF.json.xz'),transfer=packed('hold-EF.json.xz'),visits=visits,**packed('answers.json.xz'),**packed('duties.json.xz'))
    actual.update({'study/'+k:v for k,v in additions.items()})
    basket=read('basket-'+FINAL+'.json')
    assert basket['sha256']==HASH and len(basket['groups'])==19
    assert panels.digests(want)==rel.read('agent-panels.json')['groups']
    current={**panels.digests(actual),**basket['groups']}
    assert current.keys()==want.keys() and len(current)==91
    rows=[]
    for k,v in sorted(want.items()):
        r=actual.get(k,v)
        assert current[k]==dict(records=len(v),sha256=digest(r))
        if isinstance(v,dict):
            assert v.keys()==r.keys()
            n=sum(v[key]!=r[key] for key in v)
        else:n=sum(x!=y for x,y in zip(v,r,strict=True))
        rows.append(dict(group=k,records=len(v),changed=n,control=digest(v),candidate=digest(r)))
    assert {r['group']:r['changed'] for r in rows if r['changed']}=={'fresh':8,'study/control':12,'study/full':32,'study/visits':4}
    assert sum(r['records'] for r in rows)==35730
    output('replay.csv',table(rows))
    return dict(groups=len(current),records=35730,changed=56,visits=108)
def reserve():
    raw=packed('reserve.json.xz')
    base=packed('base-B.json.xz')
    ef=packed('base-EF.json.xz')
    assert raw['B']==raw[FINAL]
    assert set(raw['B'])=={k for k,z in designs() if k.startswith('short/') and z[5]==10}
    rows=[]
    for k,records in sorted(raw['B'].items()):
        x=records['record']['record']
        assert x==base[k]==ef[k]
        old=x['result']
        for policy,d in sorted(records.items()):
            v=d['record']['result']
            assert v['end']=='order' and v['steps']<=10 and v['micro']<=48855
            first=next(e for e in d['events'] if 'ItemStash' in e.get('tools',[]))
            assert first['left']==8 and first['free']==2 and not first['process']
            assert first['allowed']==(policy!='record') and old['request'] in first['request']
            if policy=='six':
                assert any(e['asked'] and e['left']==6 and e['full']==3 for e in d['events'])
            rows.append(dict(case=k,policy=policy,question=old['request'],before=old['grade'],after=v['grade'],
                contacts=v['contacts'],disclosed=int(v['observed']),first=v['first'],second=v['second'],steps=v['steps']-old['steps'],
                calls=v['calls']-old['calls'],micro=v['micro']-old['micro'],end=v['end'],before_cart=first['left'],entered=int(first['allowed'])))
    totals=[]
    for p in ('record','six','immediate'):
        q=[s for s in rows if s['policy']==p]
        totals.append(dict(policy=p,n=len(q),lost=sum(r['before']>r['after'] for r in q),
            **{f:sum(s[f] for s in q) for f in ('before','after','disclosed','contacts','steps','calls','micro','entered')}))
    assert [(r['n'],r['after'],r['contacts'],r['lost'],r['disclosed']) for r in totals]==[(64,32,0,0,0),(64,32,0,0,0),(64,24,96,8,32)]
    assert [(r['entered'],r['steps'],r['calls'],r['micro']) for r in totals]==[(0,0,0,0),(64,64,128,357440),(64,104,264,387100)]
    output('reserve.csv',table(rows))
    return totals

def outcomes():
    return dict(shop=paths(),hearing=scope(),approval=authority(),reserve=reserve(),catalog=catalog())
if __name__=='__main__':
    data=baseline()
    print('control and source checked',flush=True)
    data['runs']=outcomes()
    data['others']=other()
    print('paired record checks complete',flush=True)
    data['legacy']=historical()
    data['inputs']={str(p.relative_to(F)):sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!='summary.json'}
    output('summary.json',data)
    print('Verified',FINAL,HASH,flush=True)

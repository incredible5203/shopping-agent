"""Pin frozen v48, replay ledgers and verify the proposed changes without installing them."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from residual49 import *
from location49 import ex38
FREEZE='318329d27cbc4f353a1044106d380a5173a467e3'
BUILD='32cefa235d9f368297254a8b8fabc6dd3d72aa05'
HASH='380469f8318a3c20593c95659a2346300ebdf0016061d822182d9d2a5d813873'
def baseline():
    assert __debug__ and Path.cwd()==rel.ROOT and rel.SHA==sha(BASE.encode())
    for name in rel.SOURCES:
        assert rel.git(FREEZE,F/name)==BASE.encode()
        if name!='agent_v48.py':assert rel.git(BUILD,F/name)==BASE.encode()
    rec=rel.read('../../agent_v48.json')
    assert rec['build_commit']==BUILD and rec['gates']['ok']
    assert rel.git(FREEZE,F/'agent_v48.json')==(F/'agent_v48.json').read_bytes()
    for path in RR.iterdir():
        if path.is_file():assert rel.git(BUILD,path)==path.read_bytes(),path
    for name in ('tests','panels'):
        assert rel.read('agent-'+name+'.json')['groups']==rel.read('dist-'+name+'.json')['groups']
    graph=packed('dependencies.json.xz')
    related=rows('related.csv')
    methods={r['method'] for r in related}
    assert len(graph['functions'])==1138 and len(graph['fields'])==535
    assert len(methods)>=259 and methods<=graph['functions'].keys()
    assert {'CartGate.property_conflict','Loom.carry_out','Runtime.note_seen','Interview.hear_answer'}<=methods
    sizes=read('sizes.json')
    assert set(sizes)==set(ARMS)
    for a in ARMS:
        b=trial(a).encode()
        assert len(b)+89<900000 and sizes[a]==dict(bytes=len(b),sha256=sha(b))
    assert sizes[FINAL]==dict(bytes=899114,sha256=HASH)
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

def historic_paths(original,candidate):
    raw=packed('locations.json.xz')
    assert set(raw)=={'paths36','paths37','paths38'}
    rows=[]
    for group,arms in sorted(raw.items()):
        for a,ref in [('B',original),(FINAL,candidate)]:
            assert ex38.digest(group,arms[a])==ref[group]['actual']
        assert arms['B'].keys()==arms[FINAL].keys()
        for case,left in sorted(arms['B'].items()):
            right=arms[FINAL][case]
            assert left.keys()==right.keys() and all(left[k]==right[k] for k in left if k!='events')
            assert left['events'].keys()==right['events'].keys()
            for fn,x in left['events'].items():
                y=right['events'][fn]
                assert x.keys()==y.keys() and all(x[k]==y[k] for k in x if k!='lines')
                assert len(x['lines'])==len(y['lines'])
                shift=[j-i for i,j in zip(x['lines'],y['lines'])]
                assert all(d==(4 if i>8385 else 0) for i,d in zip(x['lines'],shift))
                rows.append(dict(group=group,case=case,function=fn,calls=x['calls'],same=shift.count(0),plus_four=shift.count(4)))
    output('locations.csv',table(rows))
    return dict(paths=sum(len(v['B']) for v in raw.values()),same=sum(r['same'] for r in rows),shifted=sum(r['plus_four'] for r in rows))

def ordinary():
    orig=rel.read('agent-tests.json')['groups']
    rows=[]
    for a in ('ACS',FINAL):
        data=read('ordinary-'+a+'.json')
        assert data['base']==rel.SHA and data['source']==sha(trial(a).encode())
        d=data['groups']
        assert d.keys()==orig.keys()-{'compare','history'}
        for k,r in sorted(d.items()):
            v=orig[k]
            reason='identical'
            if r!=v:
                assert a==FINAL,k
                assert r['expected']==v['expected']
                if k in ('paths36','paths37','paths38'):
                    assert not r['equal'] and not v['equal']
                    reason='strict trace, line offsets checked individually'
                else:
                    assert r.get('normalized') and v.get('normalized') and r['equal'] and v['equal'],k
                    reason='existing normalized comparison'
            rows.append(dict(arm=a,group=k,strict=int(r['equal'] and not r.get('normalized')),equal=r['equal'],
                reason=reason,control=digest(v),candidate=digest(r)))
    output('historical.csv',table(rows))
    return d,historic_paths(orig,d)

def historical():
    ordinary_groups,paths=ordinary()
    extra=read('additional-'+FINAL+'.json')
    assert extra['base']==rel.SHA and extra['source']==HASH and set(extra['groups'])=={'compare','history'}
    d={**ordinary_groups,**extra['groups']}
    assert len(d)==243
    output('inherited-'+FINAL+'.json',d)
    failures={k for k,v in d.items() if k not in ('compare','history') and not v['equal']}
    assert sorted(failures)==rel.read('../v48-plan/summary.json')['legacy']['strict_differences']
    assert d['history']['verified'] and d['history']['checks']==rel.read('agent-tests.json')['groups']['history']['checks']
    assert d['evidence37']['assertion']==['XPSO','extra37','decimal/yes/0/4/one/revise']
    z=d['compare']
    assert z['sha256']==HASH and z['bytes']==899114 and z['control']==dict(bytes=rel.SIZE,sha256=rel.SHA,build=BUILD)
    assert sorted(z['changed'])==['Interview.hear_answer','Runtime.note_seen'] and not z['new_matches']
    assert z['reachable']==1138 and z['peers']==rel.read('audit.json')['peers']
    assert z['inventory']==sha(ex38.encode(sorted(r['sha256'] for r in rel.read('audit.json')['comparisons'])).encode())
    return dict(strict_differences=sorted(failures),matched=241-len(failures),
        normalized=sum(bool(v.get('normalized')) for v in d.values()),comparison=z,locations=paths)
def other():
    previous=old.packed('other-HKFYO.json.xz')
    assert len(previous)==65
    for a in ('ACS',FINAL):assert packed('other-'+a+'.json.xz')==previous,a
    basket=read('basket-'+FINAL+'.json')
    assert basket['sha256']==HASH and len(basket['groups'])==19
    current={**{k:dict(records=len(v),sha256=digest(v)) for k,v in previous.items()},**basket['groups']}
    assert current==rel.read('agent-panels.json')['groups']
    assert sum(v['records'] for v in current.values())==32354
    output('replay.csv',table([dict(group=k,**v) for k,v in sorted(current.items())]))
    data=packed('shop.json.xz')
    visits=read('visits.json')
    full=packed('full-'+FINAL+'.json.xz')
    assert visits.keys()=={'B',FINAL}
    for arm,orders in visits.items():
        assert sorted(orders)==['forward','mixed','repeat','reverse']
        forward=orders['forward']
        assert len(forward)==24 and len({r['case'] for r in forward})==24
        assert orders['reverse']==forward[::-1] and orders['mixed']==forward[::2]+forward[1::2]
        assert orders['repeat']==forward[4:8]*3+forward
        for r in forward:
            k=r['case']
            expected=full[k] if arm==FINAL else data[k.split('/')[0]]['B'][k]
            assert r['sha256']==digest(expected)
    return dict(groups=len(current),records=32354,visits=108)
def outcomes():
    return dict(**measure(),catalog=catalog(),probes=probes())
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

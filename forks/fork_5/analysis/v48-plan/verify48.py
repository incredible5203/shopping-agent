"""Verify the frozen v47 decision inputs, exact selected proposal and reproducible evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validation48 import *
from routes47 import ex38
FREEZE='b956fcb8cdb2f91796520b14177810a730618326'
BUILD='7b53539afa17daecaf54ba08ec3e60fc49edc027'
HASH='2ff58d73c934f8d4391d8bc96a541bd4249486d200e1b369b639e391fe94234a'
def output(name,value):
    raw=(json.dumps(value,indent=1,sort_keys=True)+'\n' if not isinstance(value,str) else value).encode()
    if '--record' in sys.argv:(HERE/name).write_bytes(raw)
    assert raw==(HERE/name).read_bytes(),name
def baseline():
    assert __debug__ and Path.cwd()==rel.ROOT and rel.SHA==sha(BASE.encode())
    for name in rel.SOURCES:
        assert rel.git(FREEZE,F/name)==BASE.encode()
        if name!='agent_v47.py':assert rel.git(BUILD,F/name)==BASE.encode()
    rec=rel.read('../../agent_v47.json')
    assert rec['build_commit']==BUILD and rec['gates']['ok']
    assert rel.git(FREEZE,F/'agent_v47.json')==(F/'agent_v47.json').read_bytes()
    for path in R.iterdir():
        if path.is_file():assert rel.git(BUILD,path)==path.read_bytes(),path
    for name in ('tests','panels'):
        assert rel.read('agent-'+name+'.json')['groups']==rel.read('dist-'+name+'.json')['groups']
    graph=packed('dependencies.json.xz')
    related=rows('related.csv')
    methods={r['method'] for r in related}
    assert len(graph['functions'])==1138 and len(graph['fields'])==535
    assert len(methods)>=255 and methods<=graph['functions'].keys()
    assert {'CartGate.property_conflict','Loom.carry_out','Runtime.note_seen'}<=methods
    sizes=read('sizes.json')
    assert set(sizes)==set(ARMS)
    for a in ARMS:
        b=trial(a).encode()
        assert len(b)+89<900000 and sizes[a]==dict(bytes=len(b),sha256=sha(b))
    assert sizes[FINAL]==dict(bytes=898560,sha256=HASH)
    if '--full' in sys.argv:assert check()==sizes
    s=trial(FINAL)
    gate=rel.gate.b
    gate.use_line('fork_5')
    tree=ast.parse(s)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(s)+gate.explanatory_text(s)
    assert not gate.new_identity(tree)[0]
    mod=driver.fresh(s)
    assert sorted({mod.LIGHT,mod.HEAVY,mod.SPARE})==rel.read('source.json')['models']
    assert mod._Limits().spend_hard==.048855
    return dict(control=rel.SHA,freeze=FREEZE,build=BUILD,selected=FINAL,sha256=HASH,bytes=len(s.encode()),
                related=len(related),definitions=1138,fields=535,methods=len(methods),areas=len({r['stage'] for r in related}))
def compare_ordinary(arm):
    data=read('ordinary-'+arm+'.json')
    assert data['base']==rel.SHA and data['source']==sha(trial(arm).encode())
    orig=rel.read('agent-tests.json')['groups']
    assert set(data['groups'])==set(orig)-{'history','compare'}
    differences=[k for k,v in data['groups'].items() if v!=orig[k]]
    if differences:
        assert arm=='HKF' and differences==['shops'],differences
        from ordering48 import reverse
        raw=ex38.normalize(ex38.expected('shops'))
        trial_result=data['groups']['shops']
        assert not trial_result['equal']
        assert trial_result['expected']==ex38.digest('shops',raw)
        assert trial_result['actual']==ex38.digest('shops',reverse(raw))
        assert trial_result['expected']['digest']==orig['shops']['digest']
        assert trial_result['actual']['digest']=='7072b45e8035e03a03105ad2c3ff1091b23e0fb501b5d3415752de12454eb1e9'
        assert trial_result['examples'].count('separate/wrong-qty')==4
    return data['groups']
def historical():
    compare_ordinary('HKF')
    runs=packed('ordering.json.xz')
    assert set(runs)=={'B','HKF',FINAL} and all(v==ex38.normalize(ex38.expected('shops')) for v in runs.values())
    data=read('additional-'+FINAL+'.json')
    assert data['base']==rel.SHA and data['source']==HASH
    d={**compare_ordinary(FINAL),**data['groups']}
    assert len(d)==243
    output('inherited-'+FINAL+'.json',d)
    failures={k for k,v in d.items() if k not in ('compare','history') and not v['equal']}
    assert sorted(failures)==rel.read('../v47-plan/summary.json')['legacy']['strict_differences']
    assert d['history']['verified'] and d['history']['checks']==rel.read('agent-tests.json')['groups']['history']['checks']
    assert d['evidence37']['assertion']==['XPSO','extra37','decimal/yes/0/4/one/revise']
    z=d['compare']
    assert z['sha256']==HASH and z['bytes']==898560 and z['control']==dict(bytes=rel.SIZE,sha256=rel.SHA,build=BUILD)
    assert sorted(z['changed'])==['CartGate.property_conflict','Loom.carry_out','Runtime.note_seen'] and not z['new_matches']
    assert z['reachable']==1138 and z['peers']==rel.read('audit.json')['peers']
    assert z['inventory']==sha(ex38.encode(sorted(r['sha256'] for r in rel.read('audit.json')['comparisons'])).encode())
    return dict(strict_differences=sorted(failures),matched=241-len(failures),
        normalized=sum(bool(v.get('normalized')) for v in d.values()),comparison=z)
def other():
    ordinary=old.packed('other-NGJL.json.xz')
    assert len(ordinary)==65
    for a in ('HKF',FINAL):assert packed('other-'+a+'.json.xz')==ordinary,a
    summary=[dict(group=k,records=len(v),control=digest(v),candidate=digest(v)) for k,v in sorted(ordinary.items())]
    assert sum(len(v) for v in ordinary.values())==26463
    output('replay.csv',table(summary))
    return dict(groups=len(summary),records=26463)
def measure():
    out={}
    for fn in (ledger,procedures,dispatches,limited):
        d,t=fn()
        for k,v in t.items():output(k+'.csv',table(v))
        out[fn.__name__]=d
    return out
if __name__=='__main__':
    data=baseline()
    print('control and source checked',flush=True)
    data['runs']=measure()
    print('paired record checks complete',flush=True)
    if '--partial' not in sys.argv:
        data['others']=other()
        data['legacy']=historical()
        data['inputs']={str(p.relative_to(F)):sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!='summary.json'}
        output('summary.json',data)
        print('Verified',FINAL,HASH,flush=True)

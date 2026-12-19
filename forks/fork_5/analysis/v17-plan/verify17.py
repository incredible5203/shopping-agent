"""Check the frozen control, every measured alternative, paired terminal decisions and resource bounds."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure17 import *
from proof17 import witness

FINAL='JKDXNF'
REPLAY=('HKCX','JKDXN',FINAL)
PROBES={
    'new':('v16','U','H','J','A','K','X','KX','B','C','D','N','HKC','HKCX','JKDX','JKDXN',FINAL,'JKDXNR'),
    'bounds':('v16','D','N','KX','HKC','HKCX','JKDX','JKDXN',FINAL,'JKDXNR'),
    'isolate':('v16','HKCX','JKDX','JKDXN',FINAL,'JKDXNR'),
    'contract':('v16','HKCX','JKDXN',FINAL,'JKDXNR'),
    'proof':('v16',*REPLAY),
    **{k:REPLAY for k in (*lab.RETAINED,*lab.DIRECTED,'fresh','compare')}}
EXPECTED={a+'-'+name for name,arms in PROBES.items() for a in arms}

def inspect(arm):
    result={}
    for group in ('new','bounds','isolate','contract'):
        if arm not in PROBES[group]:continue
        old=saved('v16-'+group)
        for label,rows in saved(arm+'-'+group).items():
            result[label]=stats(old[label],rows,label)
    return result

def retained(a):
    before=lab.saved
    after=lambda k:saved(a+'-'+k)
    for k in ('stress','stores','holdout','more'):
        assert before(k)==after(k),(a,k)
    left,right=before('controls'),after('controls')
    for records in (left,right):
        for v in records.values():
            for e in v['events']:e.pop('line',None)
    assert len(right)==27 and left==right
    for name in ('paths','edges'):
        old,new=before(name),after(name)
        assert old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}=={'brand'},(name,a)
        if name=='paths':assert new['brand']==after('contexts')['brand']
        else:assert not old['brand']['correct'] and new['brand']['correct']
    ref=read('../v16/behavior.json')
    history=verify15.earlier(after('history'))
    assert ref['history']==history
    assert ref['stress']==2612
    checks=after('compare')
    digest=sha(variant(a).encode())
    assert checks['sha256']==digest and checks['control']==pin() and not checks['new_matches']
    peers=read('../v16/audit.json')
    hashes=sorted({r['sha256'] for r in peers['comparisons']})
    assert checks['peers']==len(hashes)==peers['peers'] and checks['inventory']==sha(encode(hashes).encode())
    assert checks['reachable']==1128
    changed=['CartFit.states_needs','Interview.keep_negation','Interview.send']
    if a!='HKCX':changed.append('CartFit.stated_fit')
    if a==FINAL:changed.append('Interview._state')
    assert checks['changed']==sorted(changed)
    return dict(history=history,stress=ref['stress'],checks=checks)

def summary():
    deps=saved('dependencies')
    assert deps==normalize(inventory()) and deps['control']==pin()
    assert len(deps['functions'])==1128 and len(deps['fields'])==519
    assert len(deps['functions']['CartFit.stated_fit']['callers'])==8
    assert len(deps['functions']['CartFit.states_needs']['callers'])==10
    files={p.name[:-8] for p in HERE.glob('*.json.xz')}
    assert files==EXPECTED|{'dependencies'},files^EXPECTED^{'dependencies'}
    stages={}
    metrics={}
    for arm in PROBES['new']:
        code=variant(arm).encode()
        assert len(code)<900000
        compile(code,'<trial>','exec')
        stages[arm]=dict(bytes=len(code),sha256=sha(code))
        metrics[arm]=inspect(arm)
    assert stages['v16']['sha256']==SHA and variant('v16').encode()==SOURCE
    assert len(metrics['U']['envelopes']['new_wrong'])==15
    assert len(metrics['B']['alternatives']['new_wrong'])==2
    assert len(metrics['HKCX']['provenance']['new_wrong'])==2
    assert metrics['JKDXNR']['valid']['loss']
    assert metrics[FINAL]['provenance']['wrong']==['Z/combined','Z/nested','Z/unrelated']
    assert len(metrics[FINAL]['valid']['loss'])==0
    before,paired={},{}
    for a in REPLAY:
        result,rows=ledger(a)
        before[a]=retained(a)
        paired[a]={k:v[a] for k,v in result.items()}
        for name,data in metrics[a].items():assert data==paired[a][name]
        if a==FINAL:
            control={k:v['v16'] for k,v in result.items()}
            table=rows
            assert not any(d['new_wrong'] or d['loss'] for d in paired[a].values())
    assert sum(x['cases'] for x in control.values())==359+14+193+44+42+8
    assert [paired[FINAL][k]['correct'] for k in ('cross','extra','ordinary','brand','fresh')]==[26,15,45,27,13]
    assert paired[FINAL]['cross']['wrong']==[] and len(control['cross']['wrong'])==1
    assert all(saved(a+'-proof')==witness(a) for a in PROBES['proof'])
    digests={k:sha((HERE/(k+'.json.xz')).read_bytes()) for k in sorted(files)}
    return dict(control=pin(),selected=FINAL,source=stages,tests=metrics,paired=dict(v16=control,**paired),
                regressions=before,digests=digests),table

def replay(names):
    for group,arms in PROBES.items():
        for arm in arms:
            key=arm+'-'+group
            if names and key not in names:continue
            data=witness(arm) if group=='proof' else collect(group,arm)
            assert normalize(data)==saved(key),key
            print('Replayed',key,flush=True)

if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1:2]==['--only']:
        assert sys.argv[2:] and set(sys.argv[2:])<=EXPECTED
        replay(sys.argv[2:])
        raise SystemExit
    assert sys.argv[1:] in ([],['--record'],['--full'])
    if '--full' in sys.argv:replay([])
    data,table=summary()
    if '--record' in sys.argv:
        write('summary.json',data)
        write('effects.csv',table)
    assert read('summary.json')==data and (HERE/'effects.csv').read_text()==table
    print('Verified',len(EXPECTED),'replays,',len(table.splitlines())-1,'paired records,',FINAL,data['source'][FINAL])

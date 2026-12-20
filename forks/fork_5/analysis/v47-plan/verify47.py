"""Verify the frozen baseline, every intervention and each deliberate historical difference."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from history47 import *
import report47 as report,panels46 as prior
FINAL='NGJL'
FREEZE='d1133ba165b13fb5401ed02bcb4f96102fc13df7'
BUILD='cd5e3a19b4f8cdeee05ffd5939713fef87060b48'
HASH='4cc4d4a658ce4215f0b9a84315415c9a08d72446bf14553da48f853ebd037ef3'
def output(name,value):
    raw=(json.dumps(value,indent=1,sort_keys=True)+'\n' if not isinstance(value,str) else value).encode()
    if '--record' in sys.argv:(HERE/name).write_bytes(raw)
    assert raw==(HERE/name).read_bytes(),name
def baseline():
    assert __debug__ and Path.cwd()==rel.ROOT and rel.SHA==sha(BASE.encode())
    for name in rel.SOURCES:
        assert rel.git(FREEZE,F/name)==BASE.encode()
        if name!='agent_v46.py':assert rel.git(BUILD,F/name)==BASE.encode()
    rec=rel.read('../../agent_v46.json')
    assert rec['build_commit']==BUILD and rec['gates']['ok']
    assert rel.git(FREEZE,F/'agent_v46.json')==(F/'agent_v46.json').read_bytes()
    for path in K.iterdir():
        if path.is_file():assert rel.git(BUILD,path)==path.read_bytes(),path
    assert (rel.read('agent-tests.json')['groups']==rel.read('dist-tests.json')['groups'])
    assert (rel.read('agent-panels.json')['groups']==rel.read('dist-panels.json')['groups'])
    graph=packed('dependencies.json.xz')
    assert len(graph['functions'])==1138 and len(graph['fields'])==535
    related=rows('related.csv')
    assert len(set(r['method'] for r in related))==255 and len(set(r['stage'] for r in related))==32
    sizes=read('sizes.json')
    assert sizes['units']==2036
    for a in ARMS:
        b=trial(a).encode()
        assert len(b)+89<900000 and sizes['arms'][a]==dict(bytes=len(b),sha256=sha(b))
    assert sizes['arms'][FINAL]==dict(bytes=898211,sha256=HASH)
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
                related=len(related),definitions=1138,fields=535,methods=255)
def heldout():
    status,tables=report.package()
    for k,data in tables.items():output(k+'.csv',table(data))
    assert not status['flags']
    for panel in ('hard','transfer','new'):
        assert all(status[panel][k]==0 for k in ('lost','new_wrong','switched_wrong','lost_stop'))
    assert status['new']['gains']==228 and status['hard']['gains']==64
    bound=packed('bounded.json.xz')
    assert bound['source']==HASH and bound['visits']==read('visits.json')['NGJ']
    data=bound['groups']
    fresh=packed('fresh.json.xz')
    assert {k:h for g,d in data.items() if g.startswith('fresh') for k,h in d.items()}=={k:digest(x['NGJ']) for k,x in fresh.items()}
    for g,d in packed('chosen.json.xz')['NGJ'].items():
        assert data[g]=={k:x['candidate'] for k,x in d.items()}
    assert sum(map(len,data.values()))==3152 and len(data)==12
    assert [(e['case'],e['sha256']) for e in bound['visits']['forward']]==[(e['case'],digest(fresh[e['case']]['NGJ'])) for e in bound['visits']['forward']]
    cost={(r['arm'],r['style'],int(r['rows'])):r for r in rows('probes.csv')}
    assert len(cost)==100
    for k,v in cost.items():
        a,style,n=k
        if a!='NGJL':continue
        ref=cost['B' if n>12 else 'NGJ',style,n]
        assert dict(v,arm=ref['arm'])==ref
    assert [int(cost[a,'lower',48]['check']) for a in ('B','NGJ','NGJL')]==[3,4418,3]
    assert [int(cost[FINAL,'lower',n]['check']) for n in (6,12,13)]==[50,242,3]
    return status
def measured(r):return r.get('actual',r)
def ledger():
    h=packed('history.json.xz')
    assert set(h)==set(CHECKS)
    assert h['paths38']['B']==packed('locations.json.xz')['B']
    assert h['paths38'][FINAL]==packed('locations.json.xz')['NGJ']
    assert h['evidence38']['B']==packed('events.json.xz')['B']
    assert h['evidence38'][FINAL]==packed('events.json.xz')['NGJ']
    orig=rel.read('agent-tests.json')['groups']
    expected={}
    diffs=[]
    for g,both in sorted(h.items()):
        x,y=both['B'],both[FINAL]
        assert set(x)==set(y)
        assert measured(orig[g])['digest']==ex38.digest(g,x)['digest'],g
        expected[g]=ex38.digest(g,y)
        for k,r in x.items():
            t=y[k]
            if r==t:continue
            add=Counter()
            if g.startswith('paths'):
                assert r['record']==t['record'] and r['entry']==t['entry']
                assert set(r['events'])==set(t['events'])
                for fn,u in r['events'].items():
                    v=t['events'][fn]
                    if u['calls']!=v['calls']:add[fn]=v['calls']-u['calls']
                category='internal calls' if add else 'executed lines'
            elif g.startswith('evidence'):
                if r['actions']!=t['actions']:
                    assert g=='evidence37' and k=='extra37/decimal/yes/0/4/one/revise'
                    for arm,v in (('B',r),(FINAL,t)):
                        z=h['extra37'][arm][k.split('/',1)[1]]
                        assert v['actions']==z['actions'] and v['outcome']==z['result']
                    category='same extra37 change'
                else:
                    assert r['outcome']==t['outcome']
                    def events(v):return Counter((e['method'],digest(e)) for e in v['events'])
                    left,right=events(r),events(t)
                    assert not left-right,(g,k)
                    add.update(n for n,v in (right-left).elements())
                    assert set(add)<={'item_number','buyable','price_of','named_ids','states_needs','property_conflict'}
                    category='internal calls'
            else:
                q=pair(g,k,r,t)
                assert not q['flags'] and k.startswith('decimal/') and r['result']=='miss' and t['result'] in ('correct','held')
                category='miss to '+t['result']
            diffs.append(dict(group=g,case=k,change=category,extra=dict(add),control=digest(r),candidate=digest(t)))
    output('historical.csv',table(diffs))
    out=Counter(r['group'] for r in diffs)
    assert out==dict(paths36=13,paths37=14,paths38=17,evidence36=5,evidence37=4,evidence38=7,extra37=16),out
    d=packed('edits.json.xz')
    want=packed('chosen.json.xz')['NGJ']
    assert len(d)==80
    for g in ('names38','limits38'):
        old=original(g)
        actual={k:d.get(g+'/'+k,v) for k,v in old.items()}
        for k,y in actual.items():assert pair(g,k,old[k],y)==want[g][k]
        expected[g]=ex38.digest(g,actual)
    return expected,dict(counts=out,types=Counter(r['change'] for r in diffs))
def historical(expected):
    d=read('inherited-'+FINAL+'.json')
    assert set(d)==set(rel.read('agent-tests.json')['groups']) and len(d)==243
    assert read('additional-NGJL.json')==dict(base=rel.SHA,source=HASH,groups={k:d[k] for k in ('compare','history')})
    failures={k for k,v in d.items() if k not in ('compare','history') and not v['equal']}
    assert failures==set(expected),failures
    for k,r in expected.items():
        if k=='evidence37':
            assert d[k]['assertion']==['XPSO','extra37','decimal/yes/0/4/one/revise']
        else:assert d[k]['actual']==r,(k,r,d[k])
    assert d['history']['verified'] and d['history']['checks']==rel.read('agent-tests.json')['groups']['history']['checks']
    z=d['compare']
    assert z['sha256']==HASH and z['bytes']==898211 and z['control']==dict(bytes=rel.SIZE,sha256=rel.SHA,build=BUILD)
    assert sorted(z['changed'])==['CartGate.property_conflict','Loom.carry_out'] and not z['new_matches']
    assert z['reachable']==1138 and z['peers']==rel.read('audit.json')['peers']==538
    assert z['inventory']==sha(ex38.encode(sorted(r['sha256'] for r in rel.read('audit.json')['comparisons'])).encode())
    return dict(strict_differences=sorted(failures),matched=241-len(failures),
        normalized=sum(bool(v.get('normalized')) for v in d.values()),comparison=z)
def other():
    want=prior.expected()
    assert len(want)==73
    ordinary={k:v for k,v in want.items() if not k.startswith('basket/')}
    assert len(ordinary)==65
    for a in ('NZH','NGJ',FINAL):
        assert packed('other-'+a+'.json.xz')==ordinary,a
    summary=[dict(group=k,records=len(v),control=digest(v),candidate=digest(v)) for k,v in sorted(ordinary.items())]
    assert sum(len(v) for v in ordinary.values())==26463
    output('replay.csv',table(summary))
    return dict(groups=len(summary),records=26463)
if __name__=='__main__':
    data=baseline()
    print('control and source checked',flush=True)
    data['runs']=heldout()
    expected,data['internal']=ledger()
    print('paired record checks',data['internal'],flush=True)
    if '--partial' not in sys.argv:
        data['others']=other()
        data['legacy']=historical(expected)
        data['inputs']={str(p.relative_to(F)):sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!='summary.json'}
        output('summary.json',data)
        print('Verified',FINAL,HASH,flush=True)

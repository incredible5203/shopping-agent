"""Execute the built source and compare complete decisions with the agreed experiments."""
import sys,json,argparse
from pathlib import Path
from unittest.mock import patch
from collections import defaultdict, Counter
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import verify8 as v
from base8 import o,d,p,m,h,w,prior
import boundaries8 as b,limits8 as l,notice8 as n,stores8 as s,preserve8 as old
ARM=v.ARM
SHA='a606f7568c9fac7fa21a077067a3531e44aaa109a16533c462b034038acd161e'
def source(path):
    assert not path.is_symlink() and path in [o.FORK/k for k in ('agent.py','dist/agent.py','agent_v8.py')]
    raw=path.read_bytes()
    assert o.sha(raw)==SHA and len(raw)<900000
    return raw.decode()
def load(path):
    a=d.load(source(path))
    assert {a.LIGHT,a.HEAVY,a.SPARE}=={'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'}<=set(o.read('../v8/allowlist.json')['models'])
    assert a._Limits().spend_hard==0.048855
    return a
def panel(path):
    a=load(path)
    ref=o.read('summary.json')['panel']
    stored={(r['driver'],r['task'],r['proposal']):r for r in v.decoded(v.load('panel.csv.xz')) if r['arm']==ARM}
    assert len(stored)==8091
    summaries={}
    for driver in v.panel.configs():
        records=[]
        for c in p.panel.schedule():
            for kind,ids in m.proposed(c):
                if kind!='conflict' and driver in ('ignore','limited','last'):continue
                key=driver,c['task'],kind
                original=stored.pop(key)
                row=v.panel.run(a,c,ids,kind,driver)
                assert {k:str(value) for k,value in row.items()}=={k:value for k,value in original.items() if k!='arm'},(key,original,row)
                records.append(row)
        assert v.group(records)==ref[driver][ARM]['all']
        summaries[driver]=dict(v.group(records),digest=prior.digest(records))
    assert not stored
    return dict(sha256=SHA,matched=sum(r['n'] for r in summaries.values()),summary=summaries)
def preserved(path):
    ref=o.read('preserved.json')
    assert o.sha(o.SOURCE)==ref['control']['sha256']==o.SHA
    with patch.object(o,'pin',lambda:ref['control']):
        result=old.run(source(path))
    for k in ('stores','additional','advice','boundaries','restored','store_records'):
        assert result[k]==ref[k]
    return dict(sha256=SHA,**result)
def checks(path):
    a=load(path)
    changed=set(o.read('comparison.json')['changed'])
    visits=defaultdict(dict)
    def watch(frame,event,arg):
        if event=='call' and frame.f_code.co_filename=='<plan>':
            name=frame.f_code.co_qualname
            if name in changed:visits[name][key]=visits[name].get(key,0)+1
    expected=json.loads(v.load('stores.json.xz'))[ARM]
    rows={}
    previous=sys.getprofile()
    try:
        sys.setprofile(watch)
        for key in s.CASES:
            row=s.entry(a,key)
            assert d.e.normalized(row)==expected[key],(key,row,expected[key])
            rows[key]=row
    finally:
        sys.setprofile(previous)
    assert changed==set(visits),changed-set(visits)
    assert len(rows)==len(expected)==57
    summary=dict(n=len(rows),outcomes=dict(Counter(r['outcome'] for r in rows.values())),
            contacts=sum(len(r['contacts']) for r in rows.values()),peak=max(r['paid'] for r in rows.values()),
            **{k:sum(r[k] for r in rows.values()) for k in ('steps','paid','requests','unknown')})
    assert summary==o.read('summary.json')['stores'][ARM]
    c=next(c for c in p.panel.schedule() if c['mode']=='specified')
    qcase=next(c for c in p.panel.schedule() if c['mode']=='ask')
    ncase=next(c for c in p.panel.schedule() if c['mode']=='specified' and len(list(m.proposed(c)))==2 and len(c['products'])>8)
    states=dict(quotes={k:b.quote(a,c,k) for k in b.QUOTES},
                pages={k:b.continuation(a,c,k) for k in b.CONTROLS},
                refused={k:d.e.decision.unchanged(a,k) for k in ('same','more','partial','fee','stock','missing')},
                previous={k:b.x.preserve7.add.entry(a,k) for k in b.PREVIOUS})
    limits=dict(receipts={k:l.receipt(a,k) for k in l.RECEIPTS},questions={k:l.choice(a,qcase,k) for k in l.QUESTIONS})
    notices=dict(cases={k:n.check(a,ncase,k) for k in n.CASES},stores={})
    for k in o.read('notice.json')[ARM]['stores']:
        obj=s.Shop(a,k)
        obj.view['opening']['next_cursor']='more'
        notices['stores'][k]=w.run(a,k,factory=lambda *args:obj)
    for result,ref in [(states,o.read('boundaries.json')[ARM]),(limits,json.loads(v.load('limits.json.xz'))[ARM]),
                       (notices,o.read('notice.json')[ARM])]:
        assert d.e.normalized(result)==ref,[(k,key) for k in result for key in result[k] if d.e.normalized(result[k][key])!=ref[k][key]]
    return dict(sha256=SHA,reference=o.SHA,plan=ARM,entrypoint=visits,summary=summary,
                matched_records={k:prior.digest(r) for k,r in rows.items()},
                states=states,limits=limits,notices=notices)

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('suite',choices=('checks','panel','preserved','additional'))
    parser.add_argument('--source',default='agent.py',choices=('agent.py','agent_v8.py','dist/agent.py'))
    args=parser.parse_args()
    path=o.FORK/args.source
    if args.suite=='additional':
        import extra8
        report=extra8.run(load(path),SHA)
    else:
        report={'checks':checks,'panel':panel,'preserved':preserved}[args.suite](path)
    print(o.encode(report),end='')

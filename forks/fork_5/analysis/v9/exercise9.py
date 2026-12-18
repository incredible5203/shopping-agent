"""Exercise the exact build through the earlier isolated transports and paired decisions."""
import argparse,sys
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v9-plan')]
from base9 import *
import trial9 as t, panel9 as g, stores9 as z, chains9 as seq, preserve9 as previous
SHA='0d517997b66e372b8e01c858816b23aa5a2b58791c8d0a88f9077befcf08c654'
ARM=t.FINAL
SOURCES=('agent.py','dist/agent.py','agent_v9.py')
SUITES=('checks','additional','panel','restored','preserved')

def source(name):
    assert name in SOURCES
    target=o.FORK/name
    data=target.read_bytes()
    assert not target.is_symlink() and o.sha(data)==SHA and len(data)==849561
    return data.decode()

def load(code):
    a=d.load(code)
    assert {a.LIGHT,a.HEAVY,a.SPARE}=={'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'}<=set(o.read('../v9/allowlist.json')['models'])
    assert a._Limits().spend_hard==0.048855
    return a

def panel(code):
    a=load(code)
    stored=[r for r in csv.DictReader(io.StringIO(packed('panel.csv.xz'))) if r['arm']==ARM]
    assert len(stored)==2612
    it=iter(stored)
    summary={}
    expected=o.read('summary.json')['panel']
    for driver in g.groups():
        rows=[]
        for c in p.panel.schedule():
            for kind,ids in g.propose(c,driver):
                row=g.run(a,c,ids,kind,driver)
                ref=next(it)
                assert {k:str(v) for k,v in row.items()}=={k:v for k,v in ref.items() if k!='arm'},(driver,c['task'],kind,ref,row)
                rows.append(row)
        data=x.v.group(rows)
        assert all(expected[driver][ARM]['all'][k]==v for k,v in data.items())
        summary[driver]=dict(data,digest=prior.digest(rows))
    assert next(it,None) is None
    return dict(sha256=SHA,matched=len(stored),summary=summary)

def checks(code):
    a=load(code)
    expected=json.loads(packed('stores.json.xz'))[ARM]
    changed=set(o.read('comparison.json')['changed'])
    visits=defaultdict(dict)
    def watch(frame,event,arg):
        if event=='call' and frame.f_code.co_filename=='<plan>':
            name=frame.f_code.co_qualname
            if name in changed:visits[name][key]=visits[name].get(key,0)+1
    old=sys.getprofile()
    rows={}
    try:
        sys.setprofile(watch)
        for key in z.CASES:
            row=z.entry(a,key)
            assert d.e.normalized(row)==expected[key],(key,row,expected[key])
            rows[key]=prior.digest(row)
    finally:sys.setprofile(old)
    assert set(visits)==changed and len(rows)==len(expected)==37
    c=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['hidden'] is None and c['mode']=='basket')
    plain=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['lines'][1]['criterion'] is None
               and len({r['price'] for r in c['products'] if h.matches(r,c['lines'][1])})>1 and c['mode']=='basket')
    paths=dict(chains={k:seq.run(a,c,k) for k in seq.CASES},category={k:seq.scope(a,plain,k) for k in ('known','omitted')},
               preserved={k:d.run(a,k) for k in ('stock/line-zero','stock/line-short','stock/line-okay')})
    assert d.e.normalized(paths)==o.read('chains.json')[ARM]
    combined=o.read('combined.json')
    observed={first:{k:seq.run(a,c,k,first) for k in cases} for first,cases in combined[ARM].items()}
    assert d.e.normalized(observed)==combined[ARM]
    return dict(sha256=SHA,reference=o.SHA,plan=ARM,entrypoint=visits,matched_records=rows,
                summary=o.read('summary.json')['stores'][ARM],paths=paths,combined=observed)

def bound_history():
    expected=o.read('preserved.json')
    ref=json.loads(o.encode(expected).replace(expected['trial'],SHA))
    for sha,entry in ((expected['trial'],expected),(SHA,ref)):
        older=entry['restored']
        extras=dict(o.read('../v7/additional.json'),sha256=sha)
        public=o.read('../v5/raw.json')
        public['client']['candidate']=sha
        if entry is expected:
            assert older['extra_records']==prior.digest(extras)
            assert older['preserved']['previous']['public_digest']==prior.digest(public)
        else:
            older['extra_records']=prior.digest(extras)
            older['preserved']['previous']['public_digest']=prior.digest(public)
    return ref

def earlier(code,suite):
    if suite=='restored':
        with patch.object(x,'source',lambda _:code),patch.object(x,'SHA',SHA):
            result=x.panel(o.FORK/'agent_v8.py')
        assert result==dict(o.read('restored-panel.json'),sha256=SHA)
        return result
    expected=o.read('preserved.json')
    with patch.object(o,'pin',lambda:expected['control']):result=previous.run(code)
    assert d.e.normalized(result)==bound_history()
    return result

def run(name,suite):
    code=source(name)
    if suite=='additional':
        import extra9
        return extra9.run(load(code),SHA)
    if suite in ('preserved','restored'):return earlier(code,suite)
    return {'checks':checks,'panel':panel}[suite](code)

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('suite',choices=SUITES)
    parser.add_argument('--source',default='agent.py',choices=SOURCES)
    args=parser.parse_args()
    print(o.encode(run(args.source,args.suite)),end='')

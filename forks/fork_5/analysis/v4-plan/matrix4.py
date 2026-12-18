"""Recompute grouped results from exact v3 and disposable interventions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import worlds4 as w, challenge4 as c
from worlds4 import o,d,additional,limits
from trials4 import revision
FINAL='TLKJGVCRPABMDNIOFH'
GROUPS={
 'X':'terminal contract','T':'terminal contract','TL':'terminal contract','TLK':'terminal contract',
 'TLKJ':'terminal contract','TLKJG':'terminal contract','V':'terminal contract','VC':'terminal contract',
 'TLKJGVC':'terminal contract','Y':'result ack','R':'result ack','RP':'result ack mixed',
 'U':'clause instruction','A':'clause instruction mixed','Z':'ban notice instruction','B':'ban notice clause instruction mixed',
 'M':'clause instruction mixed','AM':'clause instruction mixed','AB':'clause ban instruction mixed',
 'D':'answer notice mixed','N':'notice instruction','BDN':'ban notice instruction answer',
 'I':'operation','IO':'operation','ABMDNIO':'clause ban notice instruction answer mixed operation',
 'F':'offer edge mixed','FH':'offer edge mixed','FHS':'offer edge mixed','AFH':'mixed',
 'ABMDNIOFH':'mixed','TLKJGVCRPABMDNIO':'mixed terminal contract result ack',
}
TRACE='terminal/intended terminal/mirrored terminal/opaque-driver terminal/described terminal/names terminal/enum-back result/nested result/refusal-list result/charged result/paid clause/without clause/waived clause/before clause/split ban/order ban/after offer/live offer/after-contact offer/sold offer/no-room-sold offer/reserved-blind answer/denied answer/positive notice/reason notice/missing mixed/pending mixed/tight-sold mixed/no-amount edge/denied order/partial order/clean'.split()

def multi(a):
    return {col+'/'+key:r for col in ('original','seller','vendor','brand','availability')
            for key,r in d.mixed_rows(a,None if col=='original' else col).items()}

def source(flags):
    text=revision(flags)
    raw=text.encode()
    return dict(bytes=len(raw),sha256=o.sha(raw)),d.load(text)

def probes(a,include=None):
    rows={}
    for label in w.CASES+c.ALL:
        group=label.split('/')[0]
        if include and group not in include:continue
        rows[label]=w.run(a,label,factory=w.Shop if label in w.CASES else c.Extra)
    if not include or 'operation' in include:
        rows.update(c.inspections(a))
    return rows

def compare():
    o.pin()
    sources,rows,paths,roles,earlier,old,focus,limits_out,repeats,tests,stores,logs,rename={},{},{},{},{},{},{},{},{},{},{},{},{}
    for flags in ['',*GROUPS,FINAL]:
        name=flags or 'v3'
        print(name,file=sys.stderr,flush=True)
        sources[name],a=source(flags)
        primary=flags in ('',FINAL)
        groups=GROUPS.get(flags,'').split()
        rows[name]=probes(a,groups)
        if primary or 'terminal' in groups:
            roles[name]=c.aliases(a)
            def renamed(a):
                q=d.p.question(3)
                for entry in q['environment']['policy_view']['tools']:
                    fn=entry['function']
                    fn['name']={'put':'stash','contact':'consult','pay':'complete','leave':'withdraw'}[fn['name']]
                obj=a.Loom(q)
                obj.roles=dict(buy='complete',refuse='withdraw',cart='stash',ask='consult')
                obj.split_ends(obj.brief)
                return sorted(obj.unassigned_end)
            rename[name]=renamed(a)
        if primary or flags in ('F','FH','FHS'):
            paths[name]={k:c.branch(a,k) for k in 'good shortage zero price wrong failure short'.split()}
        if flags in ('F','FH','FHS','X','TLKJGVC','RP','ABMDNIO') or primary:
            old[name]={k:d.run(a,k) for k in d.ALL}
            earlier[name]=d.e.normalized(d.episodes.episodes(a))
        if not primary: continue
        focus[name]=d.focused(a)
        limits_out[name]={k:limits.special(a,k) for k in d.one(d.read('limits.json')['trials'],d.FINAL)}
        repeats[name]=d.regress(a)
        tests[name]=additional.challenge(a)
        stores[name]=multi(a)
        logs[name]={}
        for key in TRACE:
            factory=w.Shop if key in w.CASES else c.Extra if key in c.ALL else c.Operation
            result,events=w.run(a,key,True,factory)
            assert result==rows[name][key],key
            logs[name][key]=events
    assert repeats['v3']==repeats[FINAL] and tests['v3']==tests[FINAL]
    assert stores['v3']==stores[FINAL]
    for key,table in [('episodes',earlier),('fresh',old),('branches',focus),('multi',stores)]:
        assert d.e.normalized(table['v3'])==d.one(d.read('decision.json')[key],d.FINAL),key
    assert d.e.normalized(limits_out['v3'])==d.one(d.read('limits.json')['trials'],d.FINAL)
    return dict(sources=sources,tests=d.pack(rows),paths=d.pack(paths),roles=d.pack(roles),renamed=rename,
                episodes=d.pack(earlier),fresh=d.pack(old),branches=d.pack(focus),limits=d.pack(limits_out),
                old=repeats,extra=d.pack(tests),multi=d.pack(stores),trace=logs)

def raw():
    import public_checks
    report={}
    for flags in ('',FINAL):
        a=source(flags)[1]
        control=d.e.normalized(d.e.observations.probe(a))
        assert control==d.read('../v1/observations.json')
        report[flags or 'v3']=dict(archive=control['totals'],messages=public_checks.receipts(a))
    return report

if __name__=='__main__':
    assert __debug__
    print(o.encode(raw() if '--raw' in sys.argv else compare()),end='')

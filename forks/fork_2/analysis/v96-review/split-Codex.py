"""Localize lost recovery to one rule. Probe a new proposal after a delivered edit grant."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import inspect,json,lzma,runpy,sys

A = Path(__file__).resolve().parent
G = runpy.run_path(str(A/'combined-Codex.py'))
R,H,D,pack,sha,read = [G[k] for k in ('R','H','D','pack','sha','read')]
P = runpy.run_path(str(A/'proposals-Codex.py'))

def parts(before,after):
    a,b = before.splitlines(True),after.splitlines(True)
    i,j,k = [x for x in range(len(a)) if a[x]!=b[x]][:3]
    assert a[k:]==b[k+1:] and 'resumed_at' in a[i] and 'cart_pause' in a[j] and 'fixed' in b[k]
    def change(restart,carry,activate):
        s = list(a)
        if restart:s[i] = b[i]
        if carry:s[j] = b[j]
        if activate:s.insert(k,b[k])
        return ''.join(s)
    assert change(1,1,1)==after
    return dict(restart=change(1,0,0),carry=change(0,1,0),activate=change(0,0,1),
                pair=change(1,0,1))

def driver():
    # Keep both forced reads, budgets and contacts. Repeat only a vetoed proposal,
    # after new explicit permission. The added proposal belongs to the test driver.
    nursery = R['R']['N']
    source = inspect.getsource(nursery['W']['visit'])
    old = "        for q in c['prompts']:say(q)\n        stage()"
    split = """        for q in c['prompts'][:2]:say(q)
        stage()
        blocked = not frames[-1]['ok'] and not any(a['role']=='cart' for a in shop.events)
        read()
        mark('confirmed')
        for q in c['prompts'][2:]:say(q)
        if blocked and not ep.reply_failed and not getattr(ep,'cart_pause',False) and not ep.pending_write:
            stage()
        shop.recheck=True
        read()
        mark('recheck')"""
    assert source.count(old)==1
    env = dict(R['visit'].__globals__)
    exec(compile(source.replace(old,split),'repeat-after-authorization','exec'),env)
    return env['visit']

def anchor():
    v = D['unpack'](G['V']/'transfer-Codex.json.xz')
    j = D['unpack'](G['J']/'joint-Codex.json.xz')
    protected = H['sample']()
    old = {}
    for key in protected:
        n,k = key.split('/',1)
        old[key] = j.get(n,{}).get(k,v['base96'][key])
    return protected,old

def run(job):
    name,a = job
    pair = H['load'](str(q/'arms'/((a if a!='retry' else 'combined')+'.py')))
    rows = {}
    for k,(m,c) in groups[name].items():
        if a=='retry':
            if not k.startswith(('cap-release/','cap-restart/','cap-restart-ask/','cap-restart-consent/','cap-restart-quote/')):
                continue
            assert 3 in c['allowed'] and len(c['answers']) in c['allowed']
            m = proposal
        rows[k] = H['visit'](m,pair,c)
    print(name,a,len(rows),flush=True)
    (q/f'{name}-split-{a}.xz').write_bytes(lzma.compress(pack(rows),preset=1))

def report(groups,changes,archive,meta):
    results = {}
    for name,g in groups.items():
        by = results[name] = {}
        for a,rows in changes[name].items():
            stats = by[a] = {}
            for k,(m,c) in g.items():
                if a=='retry' and k not in rows:
                    continue
                b = original[name][k] if a!='retry' else combined[k]
                t = rows.get(k,b)
                x,y = G['errors'](c,b),G['errors'](c,t)
                w,p = G['timing'](c,t)
                if 'allowed' not in c:
                    w = len(t['result']['writes']) if not c['expected']['writes'] else 0
                    p = int(bool(t['result']['paid'] and not c['expected']['paid']))
                assert len(t['actions'])<=c['limit'] and not t['effort']['models'] and not t['effort']['cost']
                values = dict(n=1,correct=int(not y),gains=int(bool(x) and not y),lost=int(not x and bool(y)),
                              changed=int(b!=t),new=int(bool(y-x)),tracking=int('tracking' in y),
                              paid=int(bool(t['result']['paid'])),miss=int(not t['result']['paid'] and bool(c['expected']['paid'])),
                              valid=int(bool(t['result']['paid']) and not y),extra=int(len(t['actions'])>len(b['actions'])),
                              contacts=int(t['contacts']!=b['contacts']),local=int(t['effort']['requests']>b['effort']['requests']),
                              unfinished=int(not t['result']['end']),forbidden_ops=w,edit_visits=int(bool(w)),unapproved=p)
                if 'allowed' in c:
                    values['false_success'] = int(not H['faults'](c,t) and bool(y))
                for fault in y-x:
                    values['added_'+fault]=1
                for tag in ('all','script/'+c['script'],'shape/'+c['shape']):
                    stats.setdefault(tag,Counter()).update(values)
            print(name,a,stats['all'],flush=True)
    return dict(archive=sha(archive),programs=meta,results=results)

if __name__ == '__main__':
    hist = D['unpack'](A/'histories-Codex.json.xz')
    protected,old = anchor()
    groups = {k:v for k,v in G['decks']().items() if k in ('early','staged','adverse')}
    groups['protected'] = protected
    original = {n:v['base96']|v['window'] for n,v in hist.items() if n in groups}
    original['protected'] = old
    combined = hist['staged']['base96'] | hist['staged']['combined']
    if len(sys.argv)>1:
        q = Path(sys.argv[1])
        sources = {n:(q/'arms'/(n+'.py')).read_text() for n in ('compact','combined')}
    else:
        sources = P['build']()[0]
    for n in ('compact','combined'):
        assert P['meta'](sources[n])==read(A/'programs-Codex.json')['programs'][n]
    trials = parts(sources['compact'],sources['combined'])
    meta = {n:P['meta'](s) for n,s in trials.items()}
    if len(sys.argv)>1:
        for n,s in trials.items():
            (q/'arms'/(n+'.py')).write_text(s)
        proposal = driver()
        jobs = [('staged','retry')]+[(name,a) for name in groups for a in trials]
        with get_context('fork').Pool(6) as pool:
            pool.map(run,jobs,chunksize=1)
        changes = {n:{} for n in groups}
        for name,a in jobs:
            records = D['unpack'](q/f'{name}-split-{a}.xz')
            if a!='retry':assert records.keys()==groups[name].keys()
            changes[name][a] = {k:t for k,t in records.items() if a=='retry' or t!=original[name][k]}
        archive = lzma.compress(pack(changes),preset=3)
        result = report(groups,changes,archive,meta)
        (q/'split.json.xz').write_bytes(archive)
        (q/'split.json').write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    else:
        archive = (A/'split-Codex.json.xz').read_bytes()
        changes = json.loads(lzma.decompress(archive))
        result = report(groups,changes,archive,meta)
        assert result==read(A/'split-Codex.json')

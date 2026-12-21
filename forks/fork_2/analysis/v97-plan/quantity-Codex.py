"""Paired physical seller episodes and in-memory counterexamples at the first uncertain write."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from multiprocessing import get_context
from itertools import zip_longest
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=T['R']
Q=R['Q']
D,pack,sha,read=[R[i] for i in ('D','pack','sha','read')]
P=J.parent/'v96-plan'
load=R['R']['N']['H']['FIX']['load']
def deck():
    extra=Q['B']['decks']()
    reference=D['unpack'](P/'limits-Codex.json.xz')
    groups=[]
    for n,tag in [('stress','conflicting'),('extension','fee_bool')]:
        m,cs=extra[n]
        r=reference[n]
        rows=r['base95']|r['guard96']
        info=R['doc']['results'][n]
        assert sha(pack(rows))==info['target'] and sha(pack(cs))==info['inputs']
        groups.append([(n,k,m,c,rows[k])for k,c in sorted(cs.items())if c['policy']==tag])
    return [v for group in zip_longest(*groups)for v in group if v]
def summarize(c,b,t):
    faults=lambda row:set(D['G']['M']['faults'](c,row))
    x,y=faults(b),faults(t)
    a=t['result']
    return dict(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
        new=int(bool(y-x)),tracking=int('tracking'in y),unfinished=int(not a['end']),paid=int(bool(a['paid'])),
        changed=int(b!=t),contacts=int(b['contacts']!=t['contacts']),writes=int(a['writes']!=b['result']['writes']),
        extra=int(len(t['actions'])>len(b['actions'])),local=int(t['effort']['requests']>b['effort']['requests']),
        reads=t['effort']['reads'],steps=len(t['actions']),attempts=len(t['attempts']))
def run(arm):
    path=q/'arms'/(arm+'.py')
    pair=load(str(path))
    changes={}
    stats={}
    for n,k,m,c,b in examples:
        t=D['M']['visit'](m,pair,c)
        if b!=t:changes[n+'/'+k]=t
        for g in ('all',n,n+'/'+c['shape'],n+'/'+c['route']):
            stats.setdefault(g,Counter()).update(summarize(c,b,t))
    print(arm,stats['all'],flush=True)
    return arm,dict(program=T['meta'](path.read_text()),stats=stats),changes
def compare(root):
    global q,examples
    q=root
    examples=deck()
    with get_context('fork').Pool(3)as workers:items=list(workers.imap_unordered(run,T['arms']))
    data={n:diff for n,r,diff in items}
    info={n:r for n,r,diff in items}
    assert not data['base96']and not data['compact']
    (q/'quantity.json.xz').write_bytes(lzma.compress(pack(data),preset=3))
    (q/'quantity.json').write_text(json.dumps(dict(programs=info,archive=sha((q/'quantity.json.xz').read_bytes())),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]))

"""Replay every chronological case in reverse key order and bind each control to v106."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
C=runpy.run_path(str(J.parent/'v99-plan/contrast-Codex.py'))
X,G,D,H,pack,sha,read,P=[C[k] for k in ('X','G','D','H','pack','sha','read','P')]
V=runpy.run_path(str(J.parent/'v98-build/authority-Codex.py'))
def setup():
    groups=G['decks']()
    groups['protected'],_=V['original']('split','anchor',H=H,D=D,G=G)()
    before=X['history']()
    before['protected']=D['unpack'](P/'interactions-Codex.json.xz')['observed']['base97']['protected']
    delta=D['unpack'](P/'complete-Codex.json.xz')['joint']
    base={n:rows|delta.get(n,{})for n,rows in before.items()}
    auth=read(J.parent/'v98-build/authority-Codex.json')
    assert set(base)==set(groups)==set(auth['groups'])
    for n,r in auth['groups'].items():
        assert sha(pack(base[n]))==r['digest']
        assert sha(pack({k:c for k,(m,c)in groups[n].items()}))==r['inputs']
    add=D['unpack'](J.parent/'v99-plan/full-carry-Codex.json.xz')
    base={n:b|add[n] for n,b in base.items()}
    for n,r in read(J.parent/'v99-build/authority-Codex.json')['groups'].items():
        assert sha(pack(base[n]))==r['digest']
    reply=D['unpack'](J.parent/'v100-plan/full-reply-Codex.json.xz')
    base={n:b|reply[n] for n,b in base.items()}
    auth=J.parent/'v100-build/authority-Codex.json'
    if auth.is_file():
        for n,r in read(auth)['groups'].items():assert sha(pack(base[n]))==r['digest']
    last=D['unpack'](J.parent/'v101-plan/full-combined-Codex.json.xz')
    base={n:b|last[n]for n,b in base.items()}
    auth=J.parent/'v101-build/authority-Codex.json'
    if auth.is_file():
        for n,r in read(auth)['groups'].items():assert sha(pack(base[n]))==r['digest']
    adjustment=D['unpack'](J.parent/'v102-plan/full-combined-Codex.json.xz')
    base={n:b|adjustment[n]for n,b in base.items()}
    auth=J.parent/'v102-build/authority-Codex.json'
    if auth.is_file():
        for n,r in read(auth)['groups'].items():assert sha(pack(base[n]))==r['digest']
    permission=D['unpack'](J.parent/'v103-plan/full-scoped-Codex.json.xz')
    base={n:b|permission[n]for n,b in base.items()}
    auth=J.parent/'v103-build/authority-Codex.json'
    if auth.is_file():
        for n,r in read(auth)['groups'].items():assert sha(pack(base[n]))==r['digest']
    fresh=D['unpack'](J.parent/'v104-plan/full-renew-Codex.json.xz')
    base={n:b|fresh[n]for n,b in base.items()}
    auth=J.parent/'v104-build/authority-Codex.json'
    if auth.is_file():
        for n,r in read(auth)['groups'].items():assert sha(pack(base[n]))==r['digest']
    scoped=D['unpack'](J.parent/'v105-plan/full-scoped-Codex.json.xz')
    base={n:b|scoped[n]for n,b in base.items()}
    auth=J.parent/'v105-build/authority-Codex.json'
    if auth.is_file():
        for n,r in read(auth)['groups'].items():assert sha(pack(base[n]))==r['digest']
    saved=D['unpack'](J.parent/'v106-plan/recheck/full-scoped-Codex.json.xz')
    base={n:b|saved[n]for n,b in base.items()}
    for n,r in read(J.parent/'v106-build/authority-Codex.json')['groups'].items():
        assert sha(pack(base[n]))==r['digest']
    return groups,base
def run(n):
    pair=H['load'](str(path))
    obs={k:H['visit'](m,pair,c)for k,(m,c)in sorted(groups[n].items(),reverse=True)}
    assert obs.keys()==base[n].keys()
    delta={k:r for k,r in obs.items()if r!=base[n][k]}
    print(n,len(obs),len(delta),flush=True)
    return n,delta
def summarize(groups,base,d):
    stats={}
    for n,g in groups.items():
        stats[n]=Counter()
        for k,(_,c)in g.items():
            b=base[n][k]
            t=d[n].get(k,b)
            r=X['evaluate'](c,b,t)
            w,p=G['timing'](c,b)if 'allowed'in c else (len(b['result']['writes'])if not c['expected']['writes']else 0,int(bool(b['result']['paid']and not c['expected']['paid'])))
            r.update(increased_edits=int(r['forbidden_ops']>w),increased_charges=int(r['charges']>p))
            stats[n].update(r)
    stats['chronological']=sum((r for n,r in stats.items()if n!='protected'),Counter())
    return stats
if __name__=='__main__':
    q,arm=Path(sys.argv[1]),sys.argv[2]
    path=q/f'arms/{arm}.py'
    meta=read(q/'meta.json')[arm]
    assert sha(path.read_bytes())==meta['sha256']
    groups,base=setup()
    with get_context('fork').Pool(4)as pool:
        d=dict(pool.imap_unordered(run,sorted(groups,key=lambda n:-len(groups[n]))))
    stats=summarize(groups,base,d)
    print(stats['chronological'],stats['protected'])
    raw=lzma.compress(pack(d),preset=3)
    (J/f'full-{arm}-Codex.json.xz').write_bytes(raw)
    (J/f'full-{arm}-Codex.json').write_text(json.dumps(dict(program=meta,arm=arm,stats=stats,archive=sha(raw)),indent=1,sort_keys=True)+'\n')

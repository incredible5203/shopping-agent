"""Re-run the selected disposable source on all store groups. Resolve any digest difference by visit."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import sys,json,runpy,lzma
J=Path(__file__).resolve().parent
A=J.parent/'v96-review'
B=J.parent/'v97-build'
Q=runpy.run_path(str(J.parent/'v97-plan/quantity-Codex.py'))
R=Q['R']
X,R0,S,D,E,L,K,pack,sha,read=[R[i] for i in ('X','R','S','D','B','L','K','pack','sha','read')]
P=Q['P']
scope=runpy.run_path(str(B/'scope-Codex.py'))
prev=scope['reference']()[0]['results']
approved=J.parent/'v99-plan'
ref99=read(approved/'screen-carry-Codex.json')['results']
changes99=D['unpack'](approved/'screen-carry-Codex.json.xz')
assert read(J.parent/'v98-build/physical-Codex.json')==read(B/'physical-Codex.json')
ref=read(J.parent/'v100-plan/screen-reply-Codex.json')['results']
changes100=D['unpack'](J.parent/'v100-plan/screen-reply-Codex.json.xz')
ref['paper']['observed']=ref99['paper']['observed']
ref100=ref
ref=read(J.parent/'v101-plan/screen-combined-Codex.json')['results']
changes101=D['unpack'](J.parent/'v101-plan/screen-combined-Codex.json.xz')
ref101=ref
ref=read(J.parent/'v102-plan/screen-combined-Codex.json')['results']
changes102=D['unpack'](J.parent/'v102-plan/screen-combined-Codex.json.xz')
ref102=ref
ref=read(J.parent/'v103-plan/screen-scoped-Codex.json')['results']
changes103=D['unpack'](J.parent/'v103-plan/screen-scoped-Codex.json.xz')
ref103=ref
ref=read(J.parent/'v104-plan/screen-renew-Codex.json')['results']
changes104=D['unpack'](J.parent/'v104-plan/screen-renew-Codex.json.xz')
assert not any(D['unpack'](J.parent/'v105-plan/screen-scoped-Codex.json.xz').values())
assert all(read(J.parent/'v105-build/physical-Codex.json')['panels'][n]['observed']==r['observed'] for n,r in ref.items()) if (J.parent/'v105-build/physical-Codex.json').exists()else True
assert not any(D['unpack'](J.parent/'v106-plan/recheck/screen-scoped-Codex.json.xz').values())
assert all(read(J.parent/'v106-build/physical-Codex.json')['panels'][n]['observed']==r['observed'] for n,r in ref.items())
assert not any(D['unpack'](J.parent/'v108-plan/screen-close-Codex.json.xz').values())
assert all(read(J.parent/'v108-plan/screen-close-Codex.json')['results'][n]['baseline']==r['observed'] for n,r in ref.items())
ref=read(J.parent/'v108-plan/screen-close-Codex.json')['results']
def baseline(n):
    if n=='fees':
        data=D['unpack'](P/'scope-Codex.json.xz')
        b=data['base95']|data['scope96']
    elif n in extra:
        data=D['unpack'](P/'limits-Codex.json.xz')[n]
        b=data['base95']|data['guard96']
    else:
        X['control'].__globals__.update(before=D['unpack'](P.parent/'v95-plan/decision-Codex.json.xz'),
            modified=D['unpack'](P.parent/'v95-build/changes-Codex.json.xz'))
        b=X['control'](n)[2]|D['unpack'](P/'full-Codex.json.xz')[n]
    if n in extra:b|=D['unpack'](P/'decision-Codex.json.xz').get(n,{})
    b|=D['unpack'](A/'pair-Codex.json.xz').get(n,{})
    b.update(scope['rows']().get(n,{}))
    assert sha(pack(b))==prev[n]['observed']
    for k,(case,was,t)in changes99.get(n,{}).items():
        assert b[k]==was
        b[k]=t
    assert sha(pack(b))==ref99[n]['observed']
    if n!='paper':
        for k,(case,was,t)in changes100.get(n,{}).items():
            assert b[k]==was
            b[k]=t
    assert sha(pack(b))==ref100[n]['observed']
    for k,(case,was,t)in changes101.get(n,{}).items():
        assert b[k]==was
        b[k]=t
    assert sha(pack(b))==ref101[n]['observed']
    for k,(case,was,t)in changes102.get(n,{}).items():
        assert b[k]==was
        b[k]=t
    assert sha(pack(b))==ref102[n]['observed']
    for k,(case,was,t)in changes103.get(n,{}).items():
        assert b[k]==was
        b[k]=t
    assert sha(pack(b))==ref103[n]['observed']
    for k,(case,was,t)in changes104.get(n,{}).items():
        assert b[k]==was
        b[k]=t
    assert sha(pack(b))==ref[n]['observed']
    return b
def evaluate(n):
    path=q/f'arms/{arm}.py'
    pair=Q['load'](str(path))
    if n in ('outdoor','cards'):
        if n=='outdoor':obs=S['W']['run'](path,True)
        else:
            c=S['cards']
            obs={'/'.join(map(str,v)):c['W']['play'](pair,*v)for v in c['examples']()}
    else:
        if n in extra:m,cs=extra[n]
        elif n=='beacon':m,cs=X['L']['visit'],X['L']['cases']()
        elif n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
        else:m,cs,_=D['K']['panel'](n)
        assert sha(pack(cs))==R['doc']['results'][n]['inputs']
        obs={k:D['M']['visit'](m,pair,cs[k])for k in sorted(cs,reverse=True)}
    info=dict(n=len(obs),baseline=ref[n]['observed'],observed=sha(pack(obs)))
    assert info['n']==ref[n]['n']
    if n=='outdoor':
        evidence=D['unpack'](J/('scaled-Codex.json.xz'if arm=='scale'else'combined-Codex.json.xz'if arm=='complete'else'verified-Codex.json.xz'if arm=='ready'else'prices-Codex.json.xz'))
        def original(rows):return {k[9:]:r for k,r in rows.items()if k.startswith('original/')}
        before=original(evidence['base'])
        assert sha(pack(before))==info['baseline'] and obs==before|original(evidence['delta'][arm])
        report=S['W']['compare'](obs,before)
        assert not any(v for k,v in report['flags'].items()if k!='gain')
        assert len(report['changes'])==len(report['flags'].get('gain',[]))
        info['price_changes']=report['by']['total']
    elif info['observed']!=info['baseline']:
        assert n not in ('outdoor','cards')
        b=baseline(n)
        assert obs.keys()==b.keys()
        diff={k:r for k,r in obs.items()if r!=b[k]}
        stats=Counter()
        for k,r in diff.items():
            stats.update(Q['summarize'](cs[k],b[k],r))
            stats['unsafe']+=int(r['result']['paid']and not cs[k]['expected']['paid']and not b[k]['result']['paid'])
            old=b[k]['result']
            after=r['result']
            want=cs[k]['expected']
            stats['new_writes']+=int(after['writes']!=old['writes'] and bool(after['writes']))
            stats['wrong_payment']+=int(after['paid']!=old['paid'] and bool(after['paid'])and any(after[t]!=u for t,u in want.items()))
            stats['removed_ops']+=len(old['writes'])-len(after['writes'])
            stats['prevented']+=int(bool(old['paid'])and not after['paid']and not want['paid'])
            stats['restored']+=int(not old['paid'] and bool(after['paid'])and bool(want['paid']))
        info['changes']=stats
        diff={k:[cs[k],b[k],r]for k,r in diff.items()}
        (root/(n+'.xz')).write_bytes(lzma.compress(pack(diff),preset=1))
    print(n,info['n'],info.get('changes',''),flush=True)
    (root/(n+'.json')).write_bytes(pack(info))
if __name__=='__main__':
    q,arm=Path(sys.argv[1]),sys.argv[2]
    meta=read(q/'meta.json')[arm]
    assert sha((q/f'arms/{arm}.py').read_bytes())==meta['sha256']
    root=q/meta['sha256']
    root.mkdir(exist_ok=True)
    extra=E['decks']() | dict(limits=(R0['visit'],L['cases']()), fees=(K['visit'],K['cases']()))
    order=sorted(ref,key=lambda n:-ref[n]['n'])
    if '--collect'not in sys.argv:
        with get_context('fork').Pool(5,maxtasksperchild=4)as pool:
            list(pool.imap_unordered(evaluate,[n for n in order if not (root/(n+'.json')).exists()]))
    results={n:read(root/(n+'.json'))for n in order}
    assert sum(r['n']for r in results.values())==39554
    changes={n:D['unpack'](root/(n+'.xz'))for n,info in results.items()if info.get('changes')}
    raw=lzma.compress(pack(changes),preset=3)
    report=dict(arm=arm,program=meta,results=results,archive=sha(raw))
    (J/f'screen-{arm}-Codex.json.xz').write_bytes(raw)
    (J/f'screen-{arm}-Codex.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    for g in changes.values():
        for case,b,t in g.values():
            old=b['result']['writes']
            cur=t['result']['writes']
            if old!=cur:
                assert old[:len(cur)]==cur==case['expected']['writes']
    assert all(not any(r['changes'][v] for v in ('new','lost','unfinished','unsafe','wrong_payment','extra','contacts','local'))for r in results.values()if r.get('changes'))

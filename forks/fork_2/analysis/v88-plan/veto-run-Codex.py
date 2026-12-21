"""Offline v87 charge continuity comparison. Regenerate from private/oro under Python 3.12.15 -IB."""
from pathlib import Path
from hashlib import sha256
from multiprocessing import get_context
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).parent
P=Path('forks/fork_2/analysis/v87-plan')
V=runpy.run_path(str(J/'veto-Codex.py'))
A=runpy.run_path('forks/fork_2/analysis/v86-plan/arrival-Codex.py')
read=lambda p:json.loads(p.read_bytes())
def task(job):return A['run_arm'](job)
STOCK=A['W']['STOCK'][:]
FORMS=A['W']['FORMS'].copy()
def inputs(name):
    A['W']['STOCK'][:]=STOCK
    A['W']['FORMS'].update(FORMS)
    if name=='interrupted':return runpy.run_path(str(J/'veto-cases-Codex.py'))['make'](A)
    if name=='dialogue':return runpy.run_path('forks/fork_2/analysis/v86-plan/arrival-histories-Codex.py')['fixture']()
    if name=='weaving':return A['make_specs']()
    fresh=runpy.run_path(str(P/'delivery-shop-Codex.py'))['make'](A)
    if name=='fresh':return fresh
    assert name=='numbers'
    cases={}
    for k,s in fresh.items():
        if '/mixed/' not in k:continue
        cases['words/'+k]=s
        cases['digits/'+k]=dict(s,request=s['request'].replace('six rivets','6 rivets'))
    return cases
def assess(name,data,hashes):
    specs,arms=data['specs'],data['arms']
    baseline=arms['base']
    if name!='interrupted':
        old=json.loads(lzma.decompress((P/f'{name}-Codex.json.xz').read_bytes()))
        deltas=json.loads(lzma.decompress((P/'revised-payment-Codex.json.xz').read_bytes()))
        assert old['specs']==specs
        ref=old['rows']['joint']|deltas.get(name+'-verified',{})
        assert baseline==ref
    score={}
    for a,rows in arms.items():
        assert specs.keys()==rows.keys()
        groups={}
        for k,r in rows.items():
            assert r['end']in ('buy','decline') and r['resources']['steps']==len(r['calls'])
            for group in ('total',*k.split('/')[-3:]):
                g=groups.setdefault(group,Counter())
                g.update(r['resources'])
                g.update(cases=1,correct=int(not r['errors']),valid=int(not r['errors']and r['end']=='buy'),
                    forbidden=int('unauthorized charge'in r['errors']),missing=int('missed order'in r['errors']),
                    edits=int('unauthorized edit'in r['errors']),charged=r['actual']['paid'])
        changes=A['comparison'](baseline,rows,specs)
        score[a]=dict(source=hashes[a],groups=groups,changes=changes)
        print(name,a,dict(groups['total']),{k:r['count']for k,r in changes.items()},flush=True)
    return score
def main(root,file,name,arms,mode):
    root.mkdir(exist_ok=True,parents=True)
    path=root/f'veto-{name}-Codex.json.xz'
    result=root/f'veto-{name}-Codex.json'
    s=file.read_text()
    assert sha256(s.encode()).hexdigest()==V['PIN'] and sys.flags.isolated and __debug__
    src={a:V['variant'](s,a)for a in arms}
    sources={a:dict(bytes=len(t.encode()),sha256=sha256(t.encode()).hexdigest())for a,t in src.items()}
    specs=inputs(name)
    if mode=='run':
        work=root/'arms'
        work.mkdir(exist_ok=True)
        for a,t in src.items():(work/f'{a}.py').write_text(t)
        with get_context('fork').Pool(2)as pool:
            rows=dict(zip(arms,pool.map(task,[(a,work/f'{a}.py',specs)for a in arms]),strict=True))
        packed=dict(specs=specs,base=rows['base'],delta={a:{k:r for k,r in m.items()if r!=rows['base'][k]} for a,m in rows.items()if a!='base'})
        path.write_bytes(lzma.compress(json.dumps(packed,sort_keys=True,separators=(',',':')).encode(),preset=5))
    data=json.loads(lzma.decompress(path.read_bytes()))
    assert data['specs']==json.loads(json.dumps(specs))
    baseline=data['base']
    assert {'base',*data['delta']}==set(arms)
    data['arms']={a:baseline|data['delta'].get(a,{})for a in arms}
    report=dict(scores=assess(name,data,sources),sha256=sha256(path.read_bytes()).hexdigest())
    if mode=='run':result.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    else:assert report==read(result)
if __name__=='__main__':
    root,source=map(Path,sys.argv[1:3])
    mode=sys.argv[3]
    assert mode in ('run','verify')
    for name in sys.argv[4:]:main(root,source,name,['base','bridge','anchored','isolated']+(['onlywait','onlyveto','carry','stale','wide']if name=='interrupted'else []),mode)

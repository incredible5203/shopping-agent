"""Re-pair all museum dialogues and cross the two spelling axes with independent outcomes."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json,lzma,multiprocessing
J=Path(__file__).parent
H=J.parent/'v87-build'
R=runpy.run_path(str(H/'pressroom-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
pack,sha=R['pack'],R['sha']
def paired(c):return dict(c,request=c['request'].replace('check out','pay'))
def contracts():
    library=R['contracts']()
    cs={k:c for k,c in library.items()if not k.endswith('/pay')}
    for k,c in list(cs.items()):cs[k+'/pay']=paired(c)
    assert all(cs[k]==v for k,v in library.items())and len(cs)==3456
    # Change the linked quantity while preserving the buyer's unit convention and computing a fresh cap.
    old=R['SHAPES']['linked']
    for n,w in enumerate('six seven eight nine ten'.split(),6):
        for fmt,number in [('spoken',w),('digit',str(n))]:
            R['SHAPES']['linked']=(f'one ticket embosser and {number} relief dies',[1,n])
            for script,route,mode in product(('approve','arrival','fee','grant','waiver','still-capped','waive-grant','cancel-arrival','allow-edit','revoke','restart','blue','bill-revise','refused'),('direct','finish'),('set','delta')):
                detail='sparse'if mode=='delta'else 'full'
                ending='singletool'if mode=='set'else 'split'
                c=R['contract']('linked',detail,'room',script,route,mode,ending)
                k='/'.join((fmt,w,script,route,mode))
                cs[k],cs[k+'/pay']=c,paired(c)
    R['SHAPES']['linked']=old
    assert len(cs)==4576
    return cs
def sample(name,k,c):
    if name in ('paired88','final88','current87','terms88'):return True
    if name in ('delivery88','edit88','widescope88'):return k.endswith('/pay')and k.startswith('single/')
    return k.startswith('spoken/')or k.startswith('digit/')or k.startswith('single/')
ARMS=('current87','paired88','final88','terms88','word','delivery88','edit88','widescope88')
def execute(args):
    q,name=args
    path=q/f'arms/{name}.py'
    assert path.read_text()==T['build'](name)
    pair=R['FIX']['load'](str(path))
    data={}
    for k,c in contracts().items():
        if not sample(name,k,c):continue
        row=R['visit'](pair,c)
        # Keep action and transition digests as well as all effects, violations and effort.
        data[k]=dict(errors=R['errors'](c,row),result=row['result'],effort=row['effort'],
            states=sha(pack(row['states'])),actions=sha(pack(row['actions'])),proposals=sha(pack(row['attempts'])),
            prompts=sha(pack(row['local_inference'])),contacts=row['contacts'])
        if len(data)%800==0:print(name,len(data),flush=True)
    (q/f'equiv-{name}.json').write_bytes(pack(data))
    print(name,len(data),'finished',flush=True)
def score(rows):
    cs=contracts()
    previous=json.loads(lzma.decompress((H/'pressroom-Codex.json.xz').read_bytes()))
    base=rows['current87']
    for k,v in previous['rows']['v87'].items():
        b=base[k]
        for field in ('actions','states'):assert sha(pack(v[field]))==b[field]
        assert all(b[t]==v[t]for t in ('effort','result','contacts'))
    stats={}
    for arm in ARMS:
        data=rows[arm]
        assert set(data)=={k for k,c in cs.items()if sample(arm,k,c)}
        groups={}
        for k,r in data.items():
            b=base[k]
            if k in previous['cases']:group='original-pay'if k.endswith('/pay')else 'original'
            elif k.startswith(('spoken/','digit/')):group=k.split('/')[0]+('-pay'if k.endswith('/pay')else '')
            else:group='extended-pay'
            changes=dict(total=1,correct=int(not r['errors']),gain=int(bool(b['errors'])and not r['errors']),
                         lost=int(not b['errors']and bool(r['errors'])),added=int(bool(set(r['errors'])-set(b['errors']))),
                         charge=int('unauthorized payment'in r['errors']),edits=int('unauthorized edit'in r['errors']),
                         missed=int('missed order'in r['errors']),actions=int(b['actions']!=r['actions']),
                         prompts=int(b['prompts']!=r['prompts']),contacts=int(b['contacts']!=r['contacts']),
                         extra=int(any(r['effort'][f]>b['effort'][f]for f in ('steps','reads','requests','contacts','edits'))),
                         contrast=int(k.endswith('/pay')and k[:-4]in data and data[k[:-4]]['actions']!=r['actions']))
            for tag in ('all',group,cs[k]['script']):groups.setdefault(tag,Counter()).update(changes)
        stats[arm]=groups
        print(arm,dict(groups['all']),flush=True)
    return dict(groups=stats,sources={a:T['meta'](T['build'](a))for a in ARMS},manifest=sha(pack(cs)))
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'equivalence-Codex.json.xz'
    if len(sys.argv)>2:
        with multiprocessing.get_context('fork').Pool(4)as pool:pool.map(execute,[(q,n)for n in sys.argv[2:]])
    else:
        if q.resolve()!=J.resolve():
            data={a:json.loads((q/f'equiv-{a}.json').read_bytes())for a in ARMS}
            path.write_bytes(lzma.compress(pack(data),preset=4))
        result=score(json.loads(lzma.decompress(path.read_bytes())))
        result['archive']=sha(path.read_bytes())
        out=q/'equivalence-Codex.json'
        if q.resolve()==J.resolve():assert json.loads(pack(result))==json.loads(out.read_bytes())
        else:out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')

"""Measure each sign-off rule and their combinations against unchanged buyer goals."""
from multiprocessing import get_context
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
D=J.parent/'v90-plan'
B=J.parent/'v90-build'
H=runpy.run_path(str(B/'bench-Codex.py'))
G=runpy.run_path(str(D/'scope-check-Codex.py'))
M=G['M']
sha,pack=H['sha'],H['pack']
def unpack(f):return json.loads(lzma.decompress(f.read_bytes()))
P=J.parent/'v91-plan'
V=runpy.run_path(str(P/'dialogue-Codex.py'))
L=runpy.run_path(str(J.parent/'v91-build/paper-check-Codex.py'))
def cases(n):
    if n=='paper':return L['M'],L['M']['cases']()
    if n in ('wording','currency'):return M,runpy.run_path(str(J/f'{n}-Codex.py'))['inputs'](G,M)
    return V['cases'](n)
def control(n):
    if n in ('currency','wording'):return
    if n=='paper':return unpack(J.parent/'v91-build/paper-Codex.json.xz')['rows']['sender91']
    d=unpack(P/f'dialogue-{n}-Codex.json.xz')
    return (V['control'](n)or d['base'])|d['delta']['sender91']
def faults(c,r):
    errors,count=L['inspect'](c,r)
    if count['prohibited']:errors.add('prohibited charge')
    if count['missed']:errors.add('missed order')
    return errors
def execute(args):
    n,arm,q=args
    m,cs=cases(n)
    path=q/f'arms/{arm}.py'
    assert path.read_text()==T['build'](arm)
    pair=(m['FIX'] if n not in ('studio','paper')else m['H']['FIX'])['load'](str(path))
    data={}
    for k,c in cs.items():data[k]=m['visit'](pair,c)
    for k in list(cs)[::-67]:assert data[k]==m['visit'](pair,cs[k])
    (q/f'{n}-{arm}.json').write_bytes(pack(data))
    print(n,arm,len(data),flush=True)
def score(q,n):
    m,cs=cases(n)
    stem='dialogue-'+n+'-Codex.json'
    blob=q/(stem+'.xz')
    prev=control(n)
    if q!=J:
        base=json.loads((q/f'{n}-base91.json').read_bytes())
        if prev is not None:assert prev==base,n
        delta={}
        for arm in panels[n]:
            rows=json.loads((q/f'{n}-{arm}.json').read_bytes())
            assert rows.keys()==base.keys()
            delta[arm]={k:r for k,r in rows.items()if r!=base[k]}
        blob.write_bytes(lzma.compress(pack(dict(delta=delta,base=base if prev is None else None)),preset=4))
    data=unpack(blob)
    b=prev or data['base']
    assert cs.keys()==b.keys()
    info=dict(archive=sha(blob.read_bytes()),inputs=sha(pack(cs)),baseline=sha(pack(b)),rules=sha((J/'dialogue-policy-Codex.md').read_bytes()),results={})
    for arm in panels[n]:
        rows=b|data['delta'][arm]
        groups={}
        for k,r in rows.items():
            first=b[k]
            spec=cs[k]
            issues=faults if n=='paper'else m['H']['issues']if n=='studio'else m['issues']
            x,y=[issues(spec,z)for z in (first,r)]
            for tag in ('all',k.split('/')[0],spec.get('shape',spec.get('profile','other')),spec['route']):
                groups.setdefault(tag,Counter()).update(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                    new=int(bool(set(y)-set(x))),changed=int(r!=first),actions=int(first['actions']!=r['actions']),
                    sent=int(r['result'].get('checkouts',int(bool(r['result']['paid'])))>first['result'].get('checkouts',int(bool(first['result']['paid'])))),edits=int(first['result']['writes']!=r['result']['writes']),adverse=int(any(v!=first['result'][f]and v!=spec['expected'][f]for f,v in r['result'].items())),
                    contacts=int(first['contacts']!=r['contacts']),local=int(first['local']!=r['local']),
                    extra=int(any(v>first['effort'][f]for f,v in r['effort'].items())),
                    charges=int(bool({'prohibited charge','unapproved charge'}&set(y))),missed=int('missed order'in y))
        info['results'][arm]=dict(groups=groups,program=T['meta'](T['build'](arm)),digest=sha(pack(rows)))
        print(n,arm,groups['all'],flush=True)
    file=q/stem
    if q==J:assert json.loads(file.read_bytes())==info
    else:file.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
main='base91 slim nested unit terms92'.split()
panels=dict(wording=T['names'],studio=main,field=main,scope=main,new=T['names'],paper=T['names'],currency=T['names'])
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    for n in sys.argv[2:]:
        if q!=J:
            with get_context('fork').Pool(3,maxtasksperchild=1)as pool:pool.map(execute,[(n,a,q)for a in panels[n]],chunksize=1)
        score(q,n)

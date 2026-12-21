"""Paired complete purchases, edit authority, fee changes, side effects and literal controls."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
from multiprocessing import get_context
J=Path(__file__).resolve().parent
A=Path('forks/fork_2/analysis')
P=A/'v92-plan'
B=A/'v92-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
S=runpy.run_path(str(P/'side-effects-Codex.py'))
G=S['G']
L=runpy.run_path(str(B/'lamps-Codex.py'))
pack,sha,unpack=G['pack'],G['sha'],G['unpack']
panels='fresh tape lamps paper studio field scope new currency wording'.split()
def cases(n):
    if n=='tape':return S['baskets'](n)
    if n=='fresh':return L,runpy.run_path(str(J/'boundaries-Codex.py'))['cases'](L),None
    if n=='lamps':return L,L['cases'](),unpack(B/'lamps-Codex.json.xz')['terms92']
    m,cs=G['cases'](n)
    d=unpack(P/f'dialogue-{n}-Codex.json.xz')
    b=(G['control'](n)or d['base'])|d['delta']['terms92']
    assert sha(pack(b))==json.loads((B/'contracts-Codex.json').read_bytes())[n]['terms92']['digest']
    return m,cs,b
def affected(n,c):
    if n in ('fresh','tape'):return True
    if n=='lamps':return c['script'] in ('held','changed','too-low','literal')
    return n in ('paper','studio','field')and c['script']in ('current','preserve','separate','stronger','renew-color','revised','renewed','literal','shortage')
def subset(n,cs,arm):
    if arm in ('guard93','base92','shared'):return list(cs)
    return [k for k,c in cs.items()if affected(n,c)]
def load(m,q,arm):
    f=q/f'arms/{arm}.py'
    assert f.read_text()==T['build'](arm)
    return (m if 'FIX'in m else m['H'])['FIX']['load'](str(f))
def run(job):
    n,q,arm=job
    m,cs,_=cases(n)
    keys=subset(n,cs,arm)
    if not keys:return
    pair=load(m,q,arm)
    rows={k:m['visit'](pair,cs[k])for k in keys}
    for k in keys[::-71]:assert rows[k]==m['visit'](pair,cs[k])
    (q/f'{n}-{arm}.json').write_bytes(pack(rows))
    print(n,arm,len(rows),flush=True)
def faults(c,r):
    expected=c['expected']
    errors={k for k,v in expected.items()if r['result'][k]!=v}
    if r['contacts']!=c['prompts']:errors.add('contacts')
    frame=r['frames'][-1]
    if frame['pending']or frame['cart']!=frame['ledger']or frame['cart']!=frame['observed']:errors.add('tracking')
    return errors
def score(n,q):
    m,cs,old=cases(n)
    blob=q/f'matrix-{n}-Codex.json.xz'
    arms={arm:subset(n,cs,arm)for arm in T['names']}
    if q!=J:
        b=json.loads((q/f'{n}-base92.json').read_bytes())
        assert old is None or old==b,n
        delta={}
        for arm,keys in arms.items():
            if not keys:continue
            d=json.loads((q/f'{n}-{arm}.json').read_bytes())
            assert set(d)==set(keys)
            delta[arm]={k:v for k,v in d.items()if b[k]!=v}
        blob.write_bytes(lzma.compress(pack(dict(delta=delta,control=b if old is None else None)),preset=3))
    data=unpack(blob)
    b=old or data['control']
    assert b.keys()==cs.keys()
    result=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),archive=sha(blob.read_bytes()),groups={})
    assert not data['delta']['shared']and not data['delta']['base92']
    assert data['delta'].keys()=={a for a,keys in arms.items()if keys}
    for arm,delta in data['delta'].items():
        groups=result['groups'][arm]={}
        assert set(delta)<=set(arms[arm])
        for k in arms[arm]:
            c=cs[k]
            a=b[k]
            r=delta.get(k,a)
            x,y=faults(c,a),faults(c,r)
            first,last=a['result'],r['result']
            if n in ('lamps','fresh'):
                errors,metrics=L['inspect'](c,r)
                assert bool(errors)==bool(y)
            assert not r['effort']['models']and not r['effort']['cost']
            assert r['effort']['steps']==len(r['actions'])<=c['limit']
            counted=Counter(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                new=int(bool(y-x)),forbidden=int(bool(last['writes'])and not c['expected']['writes']),
                charges=int(bool(last['paid'])and not c['expected']['paid']),missed=int(not last['paid']and bool(c['expected']['paid'])),
                legal=int(not y and bool(last['paid'])),edits=len(last['writes']),steps=len(r['actions']),changed=int(a!=r),
                calls=int(a['local']!=r['local']),contacts=int(a['contacts']!=r['contacts']),sent=int(sum(t['role']=='buy'for t in r['actions'])>sum(t['role']=='buy'for t in a['actions'])),
                extra=int(any(v>a['effort'][f]for f,v in r['effort'].items())),
                adverse=int(any(v!=first[f]and v!=c['expected'][f]for f,v in last.items())))
            for tag in ('all','route/'+c['route'],'script/'+c['script'],'shape/'+c.get('shape',c.get('profile','other'))):
                groups.setdefault(tag,Counter()).update(counted)
        print(n,arm,*[groups['all'][f]for f in 'n correct gains lost new adverse extra contacts calls sent'.split()],flush=True)
    file=q/f'matrix-{n}-Codex.json'
    if q==J:assert json.loads(file.read_bytes())==result
    else:file.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    return result
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    selected=sys.argv[3:]or panels
    assert set(selected)<=set(panels)
    if sys.argv[2]=='run':
        assert q!=J
        with get_context('fork').Pool(5,maxtasksperchild=1)as pool:
            pool.map(run,[(n,q,a)for n in selected for a in T['names']if a in ('guard93','shared','base92')or n in panels[:6]],chunksize=1)
    else:assert sys.argv[2]=='check'
    for n in selected:score(n,q)

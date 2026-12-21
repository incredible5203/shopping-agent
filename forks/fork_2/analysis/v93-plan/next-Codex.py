"""Isolate repeated instructions, revisions, price reapplication and overbroad waiver handling."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J/'matrix-Codex.py'))
T,pack,sha=M['T'],M['pack'],M['sha']
one=T['once']
def program(name):
    s=T['build']('guard93')
    if name=='guard93':return s
    if name in ('follow','joint'):
        s=one(s,T['pause'],T['pause']+'                self.kept=instruction\n')
        s=one(s,T['anchor'],"""            elif turn==2 and direct and topic and not events and hasattr(self,'kept')and instruction in(self.kept,'you may pay now'):self.cart_pause,self.pay_term=True,active
"""+T['anchor'])
    extra=''
    if name in ('revision','joint'):
        extra+=r"""            if direct and topic and not(self.process or events)and full(r'please use the [\w -]+ instead\. wait for my approval',instruction):self.delivery_turn,self.delivery_term=turn,active
"""
    if name=='always':
        extra+="            if active and not self.pay_term:self.pay_term=active\n"
    if name=='mention':
        extra+="            if direct and topic and 'waive my checkout limit'in instruction:self.delivery_turn,self.delivery_term=turn,active\n"
    if name=='joint':
        pre='from re import fullmatch as _full\n'
        assert '_full'not in s and s.count('re.fullmatch(')==91
        t=one(s.replace('re.fullmatch(','_full('),'import re\n','import re\n'+pre)
        assert t.replace(pre,'').replace('_full(','re.fullmatch(')==s
        s=t
    return one(s,T['anchor'],extra+T['anchor'])
arms='guard93 follow revision joint always mention'.split()
names='fresh lamps tape paper studio new'.split()
def panel(n):
    m,cs,ref=M['cases'](n)
    doc=M['unpack'](J/f'matrix-{n}-Codex.json.xz')
    b=(ref or doc['control'])|doc['delta']['guard93']
    if n=='fresh':pick=set('repeat plain-grant reopen-edit reopen-both reopen-high waive revoke quote failed supplier'.split())
    elif n=='tape':pick={v['script']for v in cs.values()if v['script'].startswith('later-')or v['script']in ('both','edit-only','literal')}
    elif n=='lamps':pick=set('revised renewed increase condition released joint literal held'.split())
    else:pick={v['script']for v in M['S']['revisions'](n)[1].values()}
    subset={k:v for k,v in cs.items()if v['script']in pick}
    return m,subset,{k:b[k]for k in subset}
def run(job):
    n,q=job
    m,cs,base=panel(n)
    out={}
    for arm in arms:
        p=q/f'{n}-extra-{arm}.py'
        p.write_text(program(arm))
        pair=(m if 'FIX'in m else m['H'])['FIX']['load'](str(p))
        rows={k:json.loads(pack(m['visit'](pair,c)))for k,c in cs.items()}
        out[arm]={k:r for k,r in rows.items()if base[k]!=r}
        print(n,arm,len(cs),len(out[arm]),flush=True)
    (q/f'extra-{n}.json').write_bytes(pack(out))
def compare(q):
    blob=q/'next-Codex.json.xz'
    programs={n:T['meta'](program(n))for n in arms}
    assert min(v['room']for v in programs.values())>=0
    if q!=J:
        with get_context('fork').Pool(5,maxtasksperchild=1)as pool:pool.map(run,[(n,q)for n in names],chunksize=1)
        blob.write_bytes(lzma.compress(pack({n:json.loads((q/f'extra-{n}.json').read_bytes())for n in names}),preset=3))
    data=M['unpack'](blob)
    result=dict(programs=programs,archive=sha(blob.read_bytes()),panels={})
    for n in names:
        m,cs,b=panel(n)
        d=data[n]
        assert not d['guard93']and set(d)==set(arms)
        assert not d['follow'].keys()&d['revision'].keys()and d['joint']==d['follow']|d['revision']
        p=result['panels'][n]=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),stats={})
        for arm,delta in d.items():
            groups=p['stats'][arm]={}
            for k,c in cs.items():
                a=b[k]
                r=delta.get(k,a)
                x,y=[M['faults'](c,z)for z in (a,r)]
                for tag in ('all',c['script']):
                    groups.setdefault(tag,Counter()).update(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                        changed=int(a!=r),new=int(bool(y-x)),contacts=int(a['contacts']!=r['contacts']),extra=int(any(v>a['effort'][f]for f,v in r['effort'].items())))
            print(n,arm,groups['all']['gains'],groups['all']['lost'],groups['all']['new'],flush=True)
    f=q/'next-Codex.json'
    if q==J:assert json.loads(f.read_bytes())==result
    else:f.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())

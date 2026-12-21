"""Separate experiments after finding missed wait instructions. Never install these arms."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'revision-Codex.py'))
H=runpy.run_path(str(J/'holdout-Codex.py'))
M,pack,sha=R['M'],R['pack'],R['sha']
one=R['one']
def source(name):
    s=R['program']('shared')
    mark="if edit and edit[5]=='only'"
    rule=mark
    if name in ('wait','together'):
        s=one(s,"or full(r'(please|you may) pay( now)?|i approve|go ahead',instruction)","or full(r'please wait|(please|you may) pay( now)?|i approve|go ahead',instruction)")
        rule+="or instruction=='please wait'"
    if name in ('same','together','sticky'):
        rule+='or '+(''if name=='sticky'else'self.same_instruction(instruction)and ')+"getattr(self,'delivery_turn',-1)==turn-1"
    return one(s,mark,rule)
def samples():
    c=H['cases']()
    old=M['unpack'](J/'holdout-Codex.json.xz')['scope94']
    m,cs,_=M['cases']('boundary')
    d=M['unpack'](J/'matrix-boundary-Codex.json.xz')
    b=d['control']|d['delta']['scope94']
    pick='pause print edit-and-go inclusive explicit-release approval edit-after-both both-after-edit seller lost new-current over-after-both conditional priced-approval'.split()
    for k,v in cs.items():
        if v['script'] in pick:c['extra/'+k],old['extra/'+k]=v,b[k]
    assert len(c)==len(old)==1920
    return c,old
names=('shared','same','wait','together','sticky')
def run(job):
    q,name=job
    path=q/f'continuity-{name}.py'
    path.write_text(source(name))
    pair=H['W']['H']['FIX']['load'](str(path))
    cs,b=samples()
    out={}
    for k,c in cs.items():
        r=json.loads(pack(H['W']['visit'](pair,c)))
        if r!=b[k]:out[k]=r
    return name,out
def compare(q):
    cs,b=samples()
    f=q/'continuity-Codex.json.xz'
    sizes={a:M['T']['meta'](source(a))for a in names}
    assert min(r['room']for r in sizes.values())>=0
    if q!=J:
        with get_context('fork').Pool(5)as pool:delta=dict(pool.map(run,[(q,n)for n in names]))
        f.write_bytes(lzma.compress(pack(delta),preset=3))
    data=M['unpack'](f)
    assert not data['shared']and set(data)==set(names)
    report=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),archive=sha(f.read_bytes()),programs=sizes,results={})
    for name,d in data.items():
        groups=report['results'][name]={}
        for k,c in cs.items():
            a=b[k]
            r=d.get(k,a)
            x,y=[M['faults'](c,z)for z in (a,r)]
            for tag in ('all',c['script']):
                groups.setdefault(tag,Counter()).update(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                    new=int(bool(y-x)),contacts=int(a['contacts']!=r['contacts']),extra=int(any(v>a['effort'][f]for f,v in r['effort'].items())))
        print(name,groups['all'])
    dest=q/'continuity-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==report
    else:dest.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())

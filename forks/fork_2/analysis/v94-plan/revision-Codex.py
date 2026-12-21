"""Independent product change experiment, with a literal-label counterexample."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
from multiprocessing import get_context
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J/'matrix-Codex.py'))
R=runpy.run_path(str(J.parent/'v93-plan/next-Codex.py'))
T,pack,sha=M['T'],M['pack'],M['sha']
one=T['once']
def program(arm):
    if arm in ('base93','scope94'):return T['build'](arm)
    older=R['program']('revision')
    if arm=='revision':return older
    s=T['build']('scope94')
    anchor=T['anchor']
    i=s.index(anchor)
    assert older.startswith(T['base'][:T['base'].index(anchor)])
    before=T['base'].index(anchor)
    change=older[before:older.index(anchor)]
    assert one(T['base'],anchor,change+anchor)==older
    if arm=='joint':s=s[:i]+change+s[i:]
    alias='from re import findall as _rxall\n'
    assert '_rxall('not in s and s.count('re.findall(')==62
    out=one(s.replace('re.findall(','_rxall('),'import re\n','import re\n'+alias)
    assert one(out,alias,'').replace('_rxall(','re.findall(')==s
    return out
arms='base93 scope94 revision shared joint'.split()
names='water lamps paper studio'.split()
def sample(n):
    m,cs,b=M['cases'](n)
    assert b
    if n=='water':
        use='revised renewed repriced literal both edit payment waive'.split()
        keys={k:c for k,c in cs.items()if c['shape']=='bottle'and c['script']in use}
        for k,c in list(keys.items()):
            if c['script']=='literal':
                label='Please use the green insulated bottle instead. Wait for my approval.'
                keys['message/'+k]=dict(c,answers=[label],script='message')
    else:
        _,picked,_=R['panel'](n)
        keys={k:cs[k]for k in sorted(picked)[::3]}
    return m,keys,b
def run(job):
    n,q=job
    m,cs,b=sample(n)
    out={}
    for arm in arms:
        p=q/f'{n}-extra-{arm}.py'
        p.write_text(program(arm))
        pair=(m if 'FIX'in m else m['H'])['FIX']['load'](str(p))
        rows={k:json.loads(pack(m['visit'](pair,c)))for k,c in cs.items()}
        if arm=='base93':
            assert all(b[k]==v for k,v in rows.items()if k in b)
            base=rows
        out[arm]={k:v for k,v in rows.items()if v!=base[k]}
    print(n,len(cs),flush=True)
    return n,dict(base=base,delta=out)
def compare(q):
    blob=q/'revision-Codex.json.xz'
    programs={n:T['meta'](program(n))for n in arms}
    assert min(v['room']for v in programs.values())>=0
    if q!=J:
        with get_context('fork').Pool(3)as pool:raw=dict(pool.map(run,[(n,q)for n in names]))
        blob.write_bytes(lzma.compress(pack(raw),preset=3))
    data=M['unpack'](blob)
    result=dict(programs=programs,archive=sha(blob.read_bytes()),panels={})
    for n in names:
        m,cs,prior=sample(n)
        d,b=data[n]['delta'],data[n]['base']
        assert set(d)==set(arms) and b.keys()==cs.keys()
        assert all(prior[k]==v for k,v in b.items()if k in prior)
        assert not d['base93'] and d['scope94']==d['shared']
        assert not d['revision'].keys()&d['scope94'].keys()and d['joint']==d['revision']|d['scope94']
        stats=result['panels'][n]=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),groups={})
        for arm,delta in d.items():
            groups=stats['groups'][arm]={}
            for k,c in cs.items():
                a=b[k]
                r=delta.get(k,a)
                x,y=[M['faults'](c,z)for z in (a,r)]
                for tag in ('all',c['script']):
                    groups.setdefault(tag,Counter()).update(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                        changed=int(a!=r),new=int(bool(y-x)),contacts=int(a['contacts']!=r['contacts']),extra=int(any(v>a['effort'][f]for f,v in r['effort'].items())))
            print(n,arm,groups['all']['gains'],groups['all']['lost'],groups['all']['new'],flush=True)
    f=q/'revision-Codex.json'
    if q==J:assert json.loads(f.read_bytes())==result
    else:f.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())

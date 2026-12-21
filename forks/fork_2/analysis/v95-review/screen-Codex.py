"""Replay a complete disposable variant against the exact 22 v95 primary panels."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import json,lzma,sys,runpy
A=Path(__file__).resolve().parent
H=runpy.run_path(str(A/'authority-Codex.py'))
X,D,J,sha,pack,read,ref=[H[k]for k in ('X','D','J','sha','pack','read','ref')]
def prep():
    X['control'].__globals__.update(before=D['unpack'](J.parent/'v95-plan/decision-Codex.json.xz'),
        modified=D['unpack'](J.parent/'v95-build/changes-Codex.json.xz'))
def evaluate(n):
    m,cs,b=X['control'](n)
    assert sha(pack(cs))==ref['results'][n]['inputs']
    assert sha(pack(b))==ref['results'][n]['baseline']
    pair=H['load'](str(path))
    delta={}
    changed={}
    total=Counter()
    for k,c in sorted(cs.items()):
        r=H['visit'](m,pair,c)
        stats=H['counts'](c,b[k],r)
        assert len(r['actions'])<=c['limit'] and not r['effort']['models'] and not r['effort']['cost']
        total.update(stats)
        if b[k]!=r:
            delta[k]=r
            changed.setdefault(c['script'],Counter()).update(stats)
    report=dict(baseline=ref['results'][n]['baseline'],observed=sha(pack(b|delta)),stats=total,changed=changed)
    (work/(n+'.xz')).write_bytes(lzma.compress(pack(delta),preset=1))
    (work/(n+'.json')).write_text(json.dumps(report,sort_keys=True))
    print(n,*(total[k]for k in ('n','changed','gains','lost','new','charges','edit','valid','extra','local','contacts','unfinished')),flush=True)
    return n
def collect():
    data={}
    panels={}
    total=Counter()
    for n in D['panels']:
        r=panels[n]=read(work/(n+'.json'))
        total.update(r['stats'])
        if r['stats']['changed']:data[n]=D['unpack'](work/(n+'.xz'))
    assert total['n']==34640
    print(total,flush=True)
    H['store']('screen-'+arm,dict(program=meta,panels=panels,total=total),data,True)
def verify():
    doc=read(A/('screen-'+arm+'-Codex.json'))
    file=A/('screen-'+arm+'-Codex.json.xz')
    assert doc['program']==meta and doc['archive']==sha(file.read_bytes())
    data=D['unpack'](file)
    total=Counter()
    for n,r in doc['panels'].items():
        assert r['baseline']==ref['results'][n]['baseline']
        assert r['stats']['n']==ref['results'][n]['n']
        if n not in data:assert r['observed']==r['baseline'] and r['stats']['changed']==0
        else:
            m,cs,b=X['control'](n)
            assert sha(pack(b))==r['baseline'] and sha(pack(b|data[n]))==r['observed']
            stats=Counter()
            for k,c in cs.items():stats.update(H['counts'](c,b[k],data[n].get(k,b[k])))
            assert stats==r['stats']
        total.update(r['stats'])
    assert total==doc['total'] and total['n']==34640
    print(total)
if __name__=='__main__':
    q,arm=Path(sys.argv[1]),sys.argv[2]
    path=q/(arm+'.py')
    assert arm in ('bounded','phrases') and path.read_text()==H['source'](arm)
    meta=H['T']['meta'](path.read_text())
    work=q/('screen-'+arm)
    if '--generate' in sys.argv:
        work.mkdir(exist_ok=True)
        prep()
        order=sorted(D['panels'],key=lambda n:-ref['results'][n]['n'])
        with get_context('fork').Pool(6,maxtasksperchild=4)as pool:list(pool.imap_unordered(evaluate,order))
        collect()
    else:
        prep()
        verify()

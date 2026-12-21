"""Reapply the two price proposals to protected baskets and changed stores."""
import sys,json,lzma,runpy
from pathlib import Path
from collections import Counter
J=Path(__file__).resolve().parent
C=runpy.run_path(str(J/'cross-Codex.py'))
T,pack,sha=C['T'],C['pack'],C['sha']
def run(q):
    result={}
    for name in ('transfer','protected'):
        R=runpy.run_path(str(T['H']/f'{name}-Codex.py'))
        g=R['R']if name=='transfer'else R['g']
        cs=R['cases']()
        before=json.loads(lzma.decompress((T['H']/f'{name}-Codex.json.xz').read_bytes()))['terms88']
        assert cs.keys()==before.keys()
        f=q/f'{name}-joint-Codex.json.xz'
        if q!=J:
            change={}
            for arm,source in C['programs']().items():
                p=q/f'{arm}-store.py'
                p.write_text(source)
                pair=g['FIX']['load'](str(p))
                rows={k:g['visit'](pair,c)for k,c in cs.items()}
                change[arm]={k:r for k,r in rows.items()if r!=before[k]}
            f.write_bytes(lzma.compress(pack(change)))
        change=json.loads(lzma.decompress(f.read_bytes()))
        result[name]=dict(archive=sha(f.read_bytes()),inputs=sha(pack(cs)),outcomes={})
        for a,s in C['programs']().items():
            c=Counter()
            for k,b in before.items():
                r=change[a].get(k,b)
                assert set(r['errors'])<=set(b['errors'])
                if r!=b:
                    assert b['errors']and not r['errors'],k
                    assert name=='transfer' and all(v<=b['effort'][f]for f,v in r['effort'].items())
                    assert r['questions']==b['questions']and r['unavailable']==b['unavailable']
                c.update(total=1,correct=int(not r['errors']),changed=int(r!=b))
            result[name]['outcomes'][a]=dict(program=T['meta'](s),totals=c)
            print(name,a,c,flush=True)
    file=q/'boundaries-Codex.json'
    if q==J:assert json.loads(file.read_bytes())==json.loads(pack(result))
    else:file.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())

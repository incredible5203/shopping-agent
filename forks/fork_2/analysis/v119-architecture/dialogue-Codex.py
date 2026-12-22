"""Compare every historical conversation to frozen v118 with the original time-of-action scorer."""
from pathlib import Path
from itertools import zip_longest
from collections import Counter
import runpy,sys,json,lzma
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K.parent/'v111-plan/contracts-Codex.py'))
E=runpy.run_path(str(K.parent/'v119-plan/conditions-Codex.py'))
def main(q,out):
    d=E['raw'](K.parent/'v118-build/dialogue-Codex.json.xz')
    groups,_=X['X']['get']('scale')
    assert d['inputs']=={n:{k:c for k,(m,c)in g.items()}for n,g in groups.items()}
    blocks=[[(n,k)for k in sorted(g,reverse=True)]for n,g in reversed(list(groups.items()))]
    pair=X['H']['load'](str(q/'arms/selected.py'))
    stats={};delta={};changed=Counter()
    for block in zip_longest(*blocks):
        for nk in block:
            if nk is None:continue
            n,k=nk
            m,c=groups[n][k]
            a=d['delta']['selected'][n].get(k,d['base'][n][k])
            b=X['H']['visit'](m,pair,c)
            counts=X['X']['evaluate'](c,a,b)
            for name in ('all',n):stats.setdefault(name,Counter()).update(counts)
            if a!=b:
                delta[n+'/'+k]=b
                changed.update(t for t in set(a)|set(b)if a.get(t)!=b.get(t))
    print(stats['all'],changed,flush=True)
    assert stats['all']['n']==8597
    E['save'](out,'dialogue',delta,dict(by=stats,fields=changed))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

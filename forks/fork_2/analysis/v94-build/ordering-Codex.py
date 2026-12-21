"""Audit repeated category lookups in fresh interpreters and retain paired branch records."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
V=J.parent/'v94-dependencies'
R=runpy.run_path(str(V/'trace-Codex.py'))
def compare(q):
    first=R['read'](V/'trace-Codex.json.xz')
    second=R['read'](q/'trace-Codex.json.xz')
    assert first['order']==second['order']
    assert R['report'](second)==json.loads((q/'trace-Codex.json').read_bytes())
    for arm,a in first['runs'].items():
        b=second['runs'][arm]
        assert a['initial']==b['initial']and a['transitions']==b['transitions']
        assert len(a['sites'])==len(b['sites'])
        change=[]
        for x,y in zip(a['sites'],b['sites'],strict=True):
            assert x[:-1]==y[:-1]
            if x!=y:
                assert x[1:3]==['get','CatalogRows.owner_of']and x[3]in (3644,3645,3646,3647,3648)
                change.append((x[0],y[-1]-x[-1]))
        assert not change or len(change)==3 and {t[0]for t in change}=={'items','owners_seen','adopted'}and len({t[1]for t in change})==1
        print(arm,change)
def measure(q):
    pair=R['G']['pair'](R['B']['W'],q,'linked94')
    cls=pair[0].Loom
    original=cls.owner_of
    counts=Counter()
    def probe(self,label):
        cached=(label,len(self.items))in self.owners_seen
        f=sys._getframe(1)
        chain=[str(cached)]
        while len(chain)<6 and f and f.f_code.co_filename==original.__code__.co_filename:
            chain.append(f.f_code.co_qualname+'@'+str(f.f_lineno))
            f=f.f_back
        counts[' '.join(chain)]+=1
        return original(self,label)
    cls.owner_of=probe
    for n,k,visit,c,expected in R['sample']():
        assert json.loads(R['pack'](visit(pair,c)))==expected['linked94'],(n,k)
    return counts
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(measure(q),sort_keys=True,indent=1)+'\n')
    else:compare(q)

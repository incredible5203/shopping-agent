"""Remove both general payment extensions and measure the remaining combination from scratch."""
from pathlib import Path
import json,sys,runpy
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import anatomy28 as anatomy
from anatomy28 import v
SELECT='VXFR'
TARGET='4ad23332e2882977f048467f2f6f5b75f54173dd58881958015eb34a72beacdc'

def run(op,paid):
    assert v.c.info(v.variant(SELECT))==dict(bytes=898942,usable=1057,sha256=TARGET)
    if op=='anatomy':return anatomy.graph(SELECT)
    if op=='timing':
        import carry28
        return carry28.run('timing',paid)
    if op=='prefix':
        import prefix28
        return prefix28.run(paid)
    if op=='challenge':
        import challenge28
        return challenge28.run()
    if op=='accepted':
        import groups28
        return groups28.run()
    if op=='cross':
        import cross28
        return cross28.run()
    if op=='carts':
        import cart28
        return cart28.run()
    if op in ('earlier','events','preserve','coverage','paths','post','empty','scope'):
        import original28
        return original28.run(op,paid)
    if op=='denial':
        import denial28
        path=v.HERE/'out'/'build-grants.json'
        old=v.c.read
        def read(p):
            if p==path:
                data=old(p)
                data[SELECT]=old(v.HERE/'out'/'final-build-grants.json')[SELECT]
                return data
            return old(p)
        with patch.object(v.c,'read',read):return denial28.run()
    if op.startswith('kept-'):
        import carry28
        return carry28.run(op[5:],paid)
    import study28
    return study28.run(op,[SELECT])
if __name__=='__main__':
    with patch.multiple(anatomy,ARM=SELECT,PIN=TARGET):
        print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),default=sorted,sort_keys=True))

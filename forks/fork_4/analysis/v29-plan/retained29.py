"""Reproduce the v28 historical differences separately from the fresh v28/v29 pair."""
from pathlib import Path
from unittest.mock import patch
import sys,json,importlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from matrix29 import v,ARM,PIN,read,LAST
sys.path.insert(0,str(LAST))

def run(name,paid):
    import anatomy28 as old
    if name=='anatomy':
        with patch.multiple(old,v=v,PIN=PIN,ARM=ARM):return old.graph(ARM)
    if name in ('coverage','accepted','prefix','paths','carts'):
        with patch.multiple(old,v=v,PIN=PIN,ARM=ARM):
            if name=='accepted':
                import groups28
                return groups28.run()
            if name=='prefix':
                import prefix28
                return prefix28.run(paid)
            if name=='carts':
                import cart28
                return cart28.run()
            import original28
            return original28.run(name,paid)
    if name=='timing':
        file=v.HERE.parent/'v12-plan/timing.py'
        source=file.read_text().replace('v11','v28').replace('from anatomy12','from matrix29')
        ns=dict(__file__=str(file),__name__='v29_timing')
        exec(compile(source,'timing.py','exec'),ns)
        return ns['run']()
    if name.startswith('contract-'):
        import contract28 as z
        with patch.object(z,'v',v):return z.run(['Y',ARM],name.split('-')[1])
    # Some earlier drivers intentionally compare to pre-v28 references.
    # Retain their true control and change only the supplied candidate.
    writer=old.v.write
    original=old.v.variant
    def source(arm):
        return v.variant(arm) if arm==ARM else original(arm)
    def load(arm,folder=None):
        if arm==ARM:return v.write(ARM,folder)
        return writer(arm,folder)
    with patch.multiple(old,ARM=ARM,PIN=PIN),patch.multiple(old.v,write=load,variant=source):
        if name=='challenge':
            import challenge28
            return challenge28.run()
        assert name in ('earlier','events','preserve','empty','post','scope')
        import original28
        return original28.run(name,paid)

if __name__=='__main__':print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),default=sorted,sort_keys=True))

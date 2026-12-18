"""Replay all display, shopper response and stock grades from the v16 record."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy18 import v,ARM
old=v.HERE.parent/'v16-plan'
sys.path.insert(0,str(old))


def run(name,paid):
    reference=v.c.read(old/'out'/(name+'.json'))
    if name=='stock16':
        import stock16 as t
        table={}
        for arm in ('base','RFSTU','Z',ARM):
            path=v.write(arm)
            a=t.d.load(path)
            a.time=t.s.inventory['api']['old']['Clock']()
            prior={**t.s.inventory['measure'](a),**t.s.extra(a)}
            rows=t.checks(a)
            if arm=='base':
                before=rows
            from hashlib import sha256
            h=sha256(json.dumps(list(rows.values()),sort_keys=True).encode()).hexdigest()
            if arm in ('base','RFSTU','Z',ARM):
                assert h==reference['PAVE']['digest'] and prior==reference['PAVE']['prior']
            changed=[k for k,x in rows.items() if x!=before[k]]
            table[arm]=dict(changed=changed,digest=h,n=len(rows),prior=prior,**v.c.info(path.read_text()))
        return table
    if name=='choice16':
        import choice16
        with patch.object(choice16,'v',v):
            data=choice16.run(paid,['RFSTU','Z',ARM])
        # The v16 report's difference counters use v15 as their control.
        # Match the raw digest and outcomes, then compare deltas against v17.
        saved=reference['PAVE']
        assert data['base']['digest']==saved['digest'] and data['base']['panels']==saved['panels']
        for k,r in data.items():
            assert r==dict(data['base'],**v.c.info(v.variant(k)))
        return data
    if name=='entry16':
        import entry16
        result={}
        ref=reference['PAVE']['rows']
        for arm in ('base','RFSTU','Z',ARM):
            a=entry16.r.show['load'](v.write(arm))
            import re
            rows={}
            for key in ref:
                case,cap=re.fullmatch(r'(.+?)(\d+)',key).groups()
                rows[key]=entry16.row(a,case,int(cap))
            assert rows==ref
            result[arm]=dict(n=len(rows),digest=entry16.digest(rows),**v.c.info(v.variant(arm)))
        return result
    assert name in ('answers16','displays16')
    import displays16 as h
    import answers16 as q
    inputs={k:(q.PROPOSAL,True,x) for k,x in q.ANSWERS.items()} if name=='answers16' else h.CASES.copy()
    with patch.object(h,'v',v),patch.dict(h.CASES,inputs,clear=True), \
         patch.object(sys,'argv',[name,'R','F','T','RFSTU','Z',ARM]):
        out=h.run()
    reference=v.c.read(v.HERE.parent/'v17-plan/out'/(name+'.json'))
    assert out['inputs']==reference['inputs']
    assert out['arms']['base']['digest']==reference['arms']['BDNQU']['digest']
    return out


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,indent=2))

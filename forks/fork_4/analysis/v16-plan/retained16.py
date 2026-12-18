"""Replay v15 open tests strictly, keeping on-wire and outcome digests separate from new tests."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy16 import v,ARM

def run(name):
    old=v.HERE.parent/'v15-build'
    sys.path[:0]=[str(old),str(v.HERE.parent/'v15-plan')]
    results={}
    if name=='payment':
        import closure15 as c, reserve15 as r
        for source,forms,inputs in [('closure15',c.MORE,c.cases),('reserve15',r.RESERVE,r.inputs)]:
            previous=v.c.read(v.HERE.parent/'v15-plan/out'/(source+'.json'))['arms']['KOTUCL']
            keys=list(inputs())
            with patch.dict(c.h.FORMS,forms):
                for code in ('base',ARM):
                    a=c.d.f.load(v.write(code))
                    records=[c.h.observe(a,k) for k in keys]
                    digest=c.d.digest(records)
                    assert digest==previous['digest'],(digest,len(records) if name=='payment' else len(rows))
                    results.setdefault(source,{})[code]=dict(n=len(records),digest=digest,sha256=v.c.info(v.variant(code))['sha256'])
        return results
    import collateral as m
    import challenge as z
    report=v.c.read(old/'out'/(name+'.json'))
    previous=report['arms']['source']
    if name!='challenge':
        api=runpy.run_path(str(old.parent/'v3-plan'/('choice/probe.py' if name=='choices' else 'stock/controls.py')))
    for code in ('base','PV','AV','PAV','E',ARM):
        a=z.load(v.write(code))
        a.time=z.Clock()
        if name=='challenge':
            rows=[z.Market(a,k).run() for k in z.cases()]
            digest=z.digest(rows)
            assert digest==previous['digest'],(digest,len(records) if name=='payment' else len(rows))
            result=dict(n=len(rows),digest=digest)
        else:
            result=getattr(m,name)(a,api)
            if code=='base':
                assert result['groups']==previous['groups']
                if name=='shortages':
                    assert result['digest']==previous['digest']
            if name=='shortages':
                # The original exercise asks for 15 actions on a 10-action seed.
                # Preserve it verbatim, then change only the initial local clock.
                setup=api['setup']
                starts=[]
                def aligned(*args,**kwargs):
                    q,shop=setup(*args,**kwargs)
                    starts.append([q.step,q.env.count,q.max_steps])
                    q.cart_at=q.env.step=0
                    assert len(q.step_rows)==q.step==q.env.count==0
                    return q,shop
                with patch.dict(api,setup=aligned):
                    result['aligned']=m.shortages(a,api)
                assert starts==[[-5,0,10]]*16
                result['initial']=starts[0]
        results[code]=dict(**result,sha256=a.source_digest)
    return dict(lock=report['lock'],arms=results)

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))

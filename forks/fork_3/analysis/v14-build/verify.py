"""Reapply the predecessor's public expectations and compare both clients in memory."""
from collections import Counter
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'v13-build'
PARENT=runpy.run_path(str(HERE/'build.py'))['PARENT']
digest=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def clients(paths):
    tools=runpy.run_path(str(OLD/'parity.py'))
    loaded=[tools['load'](p) for p in paths]
    raw=[list(tools['exercises'](m)) for m,_ in loaded]
    assert all(v==raw[0] for v in raw)
    core={k:v for k,v in vars(loaded[0][0]).items() if isinstance(v,str) and len(v)>96 and not k.startswith('__')}
    for m,_ in loaded:
        assert all(getattr(m,k)==v for k,v in core.items())
    # Check depth and enum shapes, both kinds of coupon evidence, and flattening collisions.
    def local(m):
        c=m.Cairn(dict(environment=dict(binding={},policy_view=dict(query='Buy a bowl.',tools=[],max_steps=40))))
        for depth in range(10):
            node={'enum':[' Warm ',None,'warm','Plum',4]}
            for _ in range(depth):
                node=dict(child=node,other=2)
            c.schemas=dict(a=node,b={'enum':['Soft']})
            yield c.labels()
        for v in [{}, {'a':{'codes':['SALE9']}},{'b':{'works':['SALE9','MORE88']}}]:
            c.fit_index=lambda: dict(marks={k:{field:[x.lower() for x in values] for field,values in obj.items()} for k,obj in v.items()})
            for x in ['No code','SALE9','EXTRA3 and MORE88',None]:
                yield c.names_code(dict(code=x))
        for obj in ({'a':{}},{'a':{'b':1,'c':[],'d':{}},'a b':3},{'a b':4,'a':{'b':2},'q':False}):
            yield m._flat_block(obj)
    outputs=[list(local(m)) for m,_ in loaded]
    assert outputs[0]==outputs[-1]
    return dict(pins=[pin for m,pin in loaded],equal=True,trials=Counter(k for k,_ in raw[0]),
                extra=len(outputs[0]),strings=len(core),independent_mutable_fields=True)


def panels(source,pin):
    sys.path.insert(0,str(OLD/'independent'))
    import compare,postpin,finalcheck,compact
    evidence={}
    for name,run in [('comparison',compare.compare),('postpin',postpin.compare_cases),('finalcheck',finalcheck.collect)]:
        prior=json.loads((OLD/'independent'/(name+'-'+PARENT+'.json')).read_bytes())
        now=run(source,pin)
        assert now['sources']==prior['sources'] and now['candidate']==pin
        rows=[]
        for old,row in zip(prior['cases'],now['cases'],strict=True):
            assert row['name']==old['name']
            a=old['candidate']
            b=json.loads(json.dumps(compact.outcome(row['candidate'])))
            rows.append((a,b))
        evidence[name]=dict(cases=len(rows),passed=sum(b['ok'] for a,b in rows),
            differences=dict(Counter(k for a,b in rows for k in a if b[k]!=a[k])),
            resources={k:[sum(x[i][k] for x in rows) for i in (0,1)] for k in ('model_calls','store_calls','messages','invalid')})
    return evidence


def legacy(parent,source):
    helpers=runpy.run_path(str(OLD/'independent/legacy_probes.py'))
    saved=tempfile.tempdir
    with tempfile.TemporaryDirectory() as work:
        try:
            tempfile.tempdir=work
            pairs=helpers['compare'](*[helpers['replay'](p) for p in (parent,source)])
        finally:
            tempfile.tempdir=saved
    return {k:dict(**v['summary'],changed_rows=sum(bool(r['pin']) for r in v['rows'])) for k,v in pairs.items()}


if __name__=='__main__':
    parent,neutral,source=[Path(p).resolve() for p in sys.argv[1:]]
    pin=digest(source)
    assert __debug__ and digest(parent)==PARENT
    with contextlib.redirect_stdout(io.StringIO()):
        data=dict(parent=PARENT,sha256=pin,legacy=legacy(parent,source),
                  clients=clients([parent,neutral,source]),independent=panels(source,pin))
    assert digest(source)==pin
    print(json.dumps(data,indent=2))

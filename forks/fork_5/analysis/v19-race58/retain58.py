"""Execute frozen expectations on the pinned follow-up trial. No provider traffic."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
import verify19, proof19
SELECTED='DMRCFUHKIJLWB'
DIGEST='70a2d39376b9f6fa8c8eafa716d210c16adaa37c288d960c5905bd0accb7a4c6'
GROUPS=list(verify19.PROBES)
def flatten(data,key):
    if key=='controls':
        for r in data.values():
            for e in r['events']:e.pop('line',None)
    if key=='proof':
        for r in data.values():
            for e in r['events'].values():e.pop('lines',None)
    return data
def differences(x,y,p=()):
    if x==y:return
    if isinstance(x,dict) and isinstance(y,dict) and x.keys()==y.keys():
        for k in x:yield from differences(x[k],y[k],p+(k,))
    elif isinstance(x,list) and isinstance(y,list) and len(x)==len(y):
        for i,k in enumerate(x):yield from differences(k,y[i],p+(i,))
    else:yield [list(p),str(x)[:160],str(y)[:160]]
def execute(key):
    code=variant(SELECTED)
    assert sha(code.encode())==DIGEST
    if key=='last':
        import last19
        with patch.object(last19,'SHA',DIGEST):data=normalize(last19.run(code))
    elif key=='proof':
        with patch.object(proof19,'variant',lambda _:code):data=proof19.execute('v18')
    else:
        with patch.object(prior,'variant',lambda _:code):data=normalize(prior.collect(key,SELECTED))
    if key=='compare':return data
    if key=='history':
        ref=prior.read('../v18/behavior.json')['history']
        result=prior.verify15.earlier(deepcopy(data))
        assert result==ref
        return dict(checks=result,full=sha(encode(data).encode()),
            matched={k:v['digest'] for k,v in data.items() if isinstance(v,dict) and v.get('matched') is True},
            count=len(data))
    alt=HERE.parent/'v19-plan'/('v18-'+key+'.json.xz')
    old=prior.saved('v18-'+key) if alt.exists() else prior.lab.saved(key)
    a,b=[flatten(v,key) for v in (old,data)]
    dif=list(differences(a,b))
    return dict(control=sha(encode(a).encode()),trial=sha(encode(b).encode()),changes=dif)
def run(keys,record):
    for k in keys:
        assert k in GROUPS
        data=execute(k)
        p=HERE/'frozen-tests'/(k+'.json')
        if record:
            p.parent.mkdir(exist_ok=True)
            p.write_text(encode(data))
        assert json.loads(p.read_bytes())==data
        print(k,str(data)[:600],flush=True)
if __name__=='__main__':
    assert __debug__
    args=sys.argv[1:]
    record=args[:1]==['--record']
    if record:args=args[1:]
    run(args or GROUPS,record)

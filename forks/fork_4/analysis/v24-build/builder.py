"""Pin the approved experiment, compound reply correction and each actual file."""
from contextlib import contextmanager
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from revision24 import HERE, PLANNED, FIRST, LAB, plan, v, revised, initial
sys.path.insert(0,str(HERE.parent/'v6-build'))
import build as prior

SOURCE='29c131c939dc5464a5ca5ce9f4262369358e5b8e'
PIN='46fe57fe01e443b1b27e7c4d71784e3656773b9d65799e6c6e65961af995b732'
INFO=dict(sha256=PIN,bytes=892546,usable=7453)
APPROVED=v.c.info(initial)
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
CONTROL=v.c.FORK/'agent_v23.py'
FINAL=revised()
assert v.c.info(FINAL)==INFO

def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==FINAL.encode()
    assert not any(b<32 and b not in (9,10,13) for b in raw)
    return raw.decode()

def expected(name):
    """Update only the candidate's file identity. Preserve every action and grade."""
    def walk(x):
        if isinstance(x,list):return [walk(y) for y in x]
        if isinstance(x,dict):
            y={k:walk(z) for k,z in x.items()}
            if x.get('sha256')==APPROVED['sha256']:
                for k in ('bytes','usable'):
                    if k in y:
                        assert x[k]==APPROVED[k]
                        y[k]=INFO[k]
            return y
        return PIN if x==APPROVED['sha256'] else x
    ref=v.c.read(v.HERE/'out'/(name+'.json'))
    data=walk(ref)
    if name.startswith('kept-') and name!='kept-timing':
        # The outer witness hashes the complete older result, including the agent
        # hash. Reconstruct the approved rows first and verify the original seal.
        from hashlib import sha256
        import json
        old='6d62cc5da8a83227d373fb4f349c4bf5512bbf05d397d8d81a0067c5196967d5'
        def original(x):
            if isinstance(x,list):return [original(y) for y in x]
            if isinstance(x,dict):
                y={original(k):original(z) for k,z in x.items()}
                if x.get('sha256')==old:
                    for k in ('bytes','usable'):
                        if k in y:y[k]=APPROVED[k]
                return y
            return plan.ARM if x=='OTPRADLHVY' else APPROVED['sha256'] if x==old else x
        rows=ref.get('trial') or original(v.c.read(v.HERE.parent/'v22-plan/out'/(name[5:]+'.json')))
        def seal(d):return sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
        assert seal(rows)==ref['result_sha256']
        data['result_sha256']=seal(walk(rows))
    return data

@contextmanager
def implementation():
    variant=v.variant
    def select(code):
        return FINAL if code==plan.ARM else variant(code)
    with patch.object(plan,'PIN',PIN),patch.object(v,'variant',select):
        yield

if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=PIN,actual=actual):
        prior.run()

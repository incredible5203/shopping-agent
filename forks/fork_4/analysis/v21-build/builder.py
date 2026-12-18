"""Pin the approved experiment, both narrow corrections and each actual file."""
from contextlib import contextmanager
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from revision21 import HERE, PLANNED, FIRST, LAB, plan, v, revised, initial
sys.path.insert(0,str(HERE.parent/'v6-build'))
import build as prior

SOURCE='6e4aa635110b53feb50acedbab61bcee4bb19d3e'
PIN='db526809967f7212d7bf2071e10def74b3090a9e71097b0ab359e44fcea9432a'
INFO=dict(sha256=PIN,bytes=882395,usable=17604)
APPROVED=v.c.info(initial)
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
CONTROL=v.write('base',LAB)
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
    return walk(v.c.read(v.HERE/'out'/(name+'.json')))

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

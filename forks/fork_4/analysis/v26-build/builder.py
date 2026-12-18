"""Build v26 from the selected commit and check the physical inputs."""
from pathlib import Path
from unittest.mock import patch
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v26-plan'))
import anatomy26 as plan
from anatomy26 import v, PIN
sys.path.insert(0,str(HERE.parent/'v6-build'))
import build as prior

SOURCE='981eb7f14618c6bef8d316615102dd9f489c0862'
PLANNED='c0eae7087696b35f88f581a15d48d62d17247e28'
LAB=v.LAB.parent/'v26-build'
CONTROL=v.c.FORK/'agent_v25.py'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
INFO=dict(sha256=PIN,bytes=896722,usable=3277)
FINAL=v.variant(plan.ARM)
assert v.c.info(FINAL)==INFO

def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==FINAL.encode()
    assert not any(b<32 and b not in (9,10,13) for b in raw)
    return raw.decode()

def expected(name):
    return v.c.read(v.HERE/'out'/(name+'.json'))

def stable_peer(path):
    # A peer's distribution can be rebuilt during a static read. Discard that read.
    from hashlib import sha256
    for _ in range(3):
        before=sha256(path.read_bytes()).digest()
        result=prior.features(path)
        if sha256(path.read_bytes()).digest()==before:return before,result
        print('Retrying changed comparison input',path,file=sys.stderr,flush=True)
    raise AssertionError(path)

if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=PIN,actual=actual,fingerprint=stable_peer):
        prior.run()

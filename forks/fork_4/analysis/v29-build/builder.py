"""Build v29 from the selected commit and check the physical inputs."""
from pathlib import Path
from unittest.mock import patch
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v29-plan'))
import matrix29 as plan
from matrix29 import v, PIN
sys.path.insert(0,str(HERE.parent/'v6-build'))
import build as prior

SOURCE='b620d2a7f024c125e282eb77474a1fc9d90b20a5'
PLANNED='50cac1750280ae0533b03d5037dade76d7c15b12'
LAB=v.LAB.parent/'v29-build'
CONTROL=v.c.FORK/'agent_v28.py'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
INFO=dict(sha256=PIN,bytes=892000,usable=7999)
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

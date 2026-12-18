"""Build the committed fork_4 source with the shared public comparison gate."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v22-plan'))
import anatomy22 as plan
v=plan.v
sys.path.insert(0,str(HERE.parent/'v6-build'))
import build as prior

SOURCE='0e1f59f1162fefcbc0d239f1750634307ff079a2'
PIN='6d62cc5da8a83227d373fb4f349c4bf5512bbf05d397d8d81a0067c5196967d5'
LAB=v.LAB.parent/'v22-build'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
CONTROL=v.c.FORK/'agent_v21.py'
INFO=dict(sha256=PIN,bytes=886559,usable=13440)


def expected(name):
    return v.c.read(v.HERE/'out'/(name+'.json'))


def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    assert PIN==plan.PIN and v.c.info(raw.decode())==INFO
    assert not any(b<32 and b not in (9,10,13) for b in raw)
    return raw.decode()


if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=PIN,actual=actual):
        prior.run()

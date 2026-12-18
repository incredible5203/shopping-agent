"""Build the committed fork_4 source with the shared public comparison gate."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v23-plan'))
import anatomy23 as plan
v=plan.v
sys.path.insert(0,str(HERE.parent/'v6-build'))
import build as prior

SOURCE='ecf2bfd271a6e71e98909bae36f104150d8ad69c'
PIN='8a88e83eb0a0f68ccdaa954737fa94b70beb723a74aff6fd20677dce879d9318'
LAB=v.LAB.parent/'v23-build'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
CONTROL=v.c.FORK/'agent_v22.py'
INFO=dict(sha256=PIN,bytes=889890,usable=10109)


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

"""Build the approved fork_4 v16 source and verify both physical files."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v16-plan'),str(HERE.parent/'v6-build')]
import anatomy16 as plan
from anatomy16 import v
import build as prior

PLANNED='dafcc040be21eb0e569c89a393ac06aaca697bab'
SOURCE='0b7be3a4db98bf8609da0135815064081fa13d5e'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
LAB=v.LAB.parent/'v16-build'
CONTROL=v.write('base',LAB)


def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode())==dict(sha256=plan.PIN,bytes=863741,usable=36258)
    return raw.decode()


if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=plan.PIN,actual=actual):
        prior.run()

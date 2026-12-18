"""Build the approved fork_4 v17 source and verify both physical files."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v17-plan'),str(HERE.parent/'v6-build')]
import anatomy17 as plan
from anatomy17 import v
import build as prior

PLANNED='73049d7768a1e7a66052c697d2798442e1e002c3'
SOURCE='bd8b0514a6bb3a5b6fb58b435fa5998b895e6c56'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
LAB=v.LAB.parent/'v17-build'
CONTROL=v.write('base',LAB)


def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode())==dict(sha256=plan.PIN,bytes=866561,usable=33438)
    return raw.decode()


if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=plan.PIN,actual=actual):
        prior.run()

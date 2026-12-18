"""Build the approved fork_4 v15 source and verify both physical files."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v15-plan'),str(HERE.parent/'v6-build')]
import anatomy15 as plan
from anatomy15 import v
import build as prior

PLANNED='54afd4c0822c82b3708c1021d580afdf5115e37f'
SOURCE='5f22697e23613b099e8353124011fcc910d16be5'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
LAB=v.LAB.parent/'v15-build'
CONTROL=v.write('base',LAB)


def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode())==dict(sha256=plan.PIN,bytes=857674,usable=42325)
    return raw.decode()


if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=plan.PIN,actual=actual):
        prior.run()

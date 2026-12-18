"""Build the approved fork_4 v19 source and verify both physical files."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v19-plan'),str(HERE.parent/'v6-build')]
import anatomy19 as plan
from anatomy19 import v
import build as prior

PLANNED='e162c2d1bc3595be3e0334c30a80d0f9c33127bf'
SOURCE='edcfc761af3a02efd55019aa4a004808b8dbb8ce'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
LAB=v.LAB.parent/'v19-build'
CONTROL=v.write('base',LAB)


def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode())==dict(sha256=plan.PIN,bytes=874869,usable=25130)
    return raw.decode()


if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=plan.PIN,actual=actual):
        prior.run()

"""Build the approved fork_4 v18 source and verify both physical files."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v18-plan'),str(HERE.parent/'v6-build')]
import anatomy18 as plan
from anatomy18 import v
import build as prior

PLANNED='f756d6aaddd966f739f0d0fa593a24d51bd4ac90'
SOURCE='47474c4ca7a29173d3a96207573ced2d1b475725'
FILES={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
LAB=v.LAB.parent/'v18-build'
CONTROL=v.write('base',LAB)


def actual(path):
    assert __debug__ and path in FILES.values()
    raw=path.read_bytes()
    assert CONTROL.read_bytes()==v.base().encode()
    assert raw==v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode())==dict(sha256=plan.PIN,bytes=871136,usable=28863)
    return raw.decode()


if __name__=='__main__':
    (HERE/'out').mkdir(exist_ok=True)
    with patch.multiple(prior,HERE=HERE,PIN=plan.PIN,actual=actual):
        prior.run()

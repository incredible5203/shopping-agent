"""Bind the shared fork builder to the approved v12 source and frozen v11 rollback point."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v12-plan'), str(HERE.parent/'v6-build')]
import anatomy12 as plan
import candidate12 as v
import build as prior

PLANNED = 'bdca74becc4f826f00cbb1acb897155ea57c9650'
SOURCE = 'd32e67976c02ff2f36559738323cd4633b79704b'
FILES = {'source': v.c.FORK/'agent.py', 'distribution': v.c.FORK/'dist/agent.py'}
CONTROL = v.c.FORK/'agent_v11.py'


def actual(path):
    assert __debug__ and path in FILES.values()
    raw = path.read_bytes()
    assert CONTROL.read_bytes() == v.base().encode()
    assert raw == v.c.git(SOURCE, 'agent.py') == v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode()) == dict(sha256=plan.PIN, bytes=844626, usable=55373)
    return raw.decode()


if __name__ == '__main__':
    with patch.multiple(prior, HERE=HERE, PIN=plan.PIN, actual=actual):
        prior.run()

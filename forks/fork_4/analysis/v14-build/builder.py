"""Bind the shared fork builder to the approved v14 source and frozen v13 rollback point."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v14-plan'), str(HERE.parent/'v6-build')]
import anatomy14 as plan
import candidate14 as v
import build as prior

PLANNED = '73b11c77fb07f987cca8a0d1e039ce618cb54173'
SOURCE = 'c8e9f44c887e8217136fe4c2c27d9ee9adada82d'
FILES = {'source': v.c.FORK/'agent.py', 'distribution': v.c.FORK/'dist/agent.py'}
CONTROL = v.c.FORK/'agent_v13.py'


def actual(path):
    assert __debug__ and path in FILES.values()
    raw = path.read_bytes()
    assert CONTROL.read_bytes() == v.base().encode()
    assert raw == v.c.git(SOURCE, 'agent.py') == v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode()) == dict(sha256=plan.PIN, bytes=857045, usable=42954)
    return raw.decode()


if __name__ == '__main__':
    with patch.multiple(prior, HERE=HERE, PIN=plan.PIN, actual=actual):
        prior.run()

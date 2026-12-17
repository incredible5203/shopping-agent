"""Build the committed v10 source with the shared fork_4 all-public gate."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v10-plan'), str(HERE.parent/'v6-build')]
import anatomy10 as plan
import candidate10 as v
import build as prior

PLANNED = '7ccd51c0a9bfb225c5d63ffdcffcb1e35d18bee0'
SOURCE = '36841a08dfe64d0bfd1fd9968f545d99492bf346'
FILES = {'source': v.c.FORK/'agent.py', 'distribution': v.c.FORK/'dist/agent.py'}
CONTROL = v.c.FORK/'agent_v9.py'


def actual(path):
    assert __debug__ and path in FILES.values()
    raw = path.read_bytes()
    assert CONTROL.read_bytes() == v.base().encode()
    assert raw == v.c.git(SOURCE, 'agent.py') == v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode()) == dict(sha256=plan.PIN, bytes=838145, usable=61854)
    return raw.decode()


if __name__ == '__main__':
    with patch.multiple(prior, HERE=HERE, PIN=plan.PIN, actual=actual):
        prior.run()

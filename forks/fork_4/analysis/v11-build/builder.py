"""Build the committed v11 source with the shared fork_4 all-public gate."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v11-plan'), str(HERE.parent/'v6-build')]
import anatomy11 as plan
import candidate11 as v
import build as prior

PLANNED = '1859574e6a9d180eef27dff4ddbde36787a61079'
SOURCE = '9d7825549c6f119b48d1af4eb922d79c1977d7fa'
FILES = {'source': v.c.FORK/'agent.py', 'distribution': v.c.FORK/'dist/agent.py'}
CONTROL = v.c.FORK/'agent_v10.py'


def actual(path):
    assert __debug__ and path in FILES.values()
    raw = path.read_bytes()
    assert CONTROL.read_bytes() == v.base().encode()
    assert raw == v.c.git(SOURCE, 'agent.py') == v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode()) == dict(sha256=plan.PIN, bytes=841425, usable=58574)
    return raw.decode()


if __name__ == '__main__':
    with patch.multiple(prior, HERE=HERE, PIN=plan.PIN, actual=actual):
        prior.run()

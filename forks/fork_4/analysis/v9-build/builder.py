"""Build the selected v9 source through the shared all-public check."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v9-plan'), str(HERE.parent/'v6-build')]
import anatomy9 as plan
import v9_arms as v
import build as prior

SOURCE = '42d86e1ba7613c560e6e1b694b6da38a084643c7'


def actual(path):
    assert __debug__ and path in prior.FILES
    raw = path.read_bytes()
    assert raw == v.c.git(SOURCE, 'agent.py') == v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode()) == dict(sha256=plan.PIN, bytes=837091, usable=62908)
    return raw.decode()


if __name__ == '__main__':
    with patch.multiple(prior, HERE=HERE, PIN=plan.PIN, actual=actual):
        prior.run()

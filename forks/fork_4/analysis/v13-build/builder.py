"""Bind the shared fork builder to the approved v13 source and frozen v12 rollback point."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v13-plan'), str(HERE.parent/'v6-build')]
from types import SimpleNamespace
from anatomy13 import FINAL, FINAL_PIN
plan = SimpleNamespace(ARM=FINAL, PIN=FINAL_PIN)
import candidate13 as v
import build as prior

PLANNED = '3753f92fc9d4c2fef6e57fbbfcb87a638d975b60'
SOURCE = 'e323c2dbb0794cd89db41578a110614b795ea0dd'
FILES = {'source': v.c.FORK/'agent.py', 'distribution': v.c.FORK/'dist/agent.py'}
CONTROL = v.c.FORK/'agent_v12.py'


def actual(path):
    assert __debug__ and path in FILES.values()
    raw = path.read_bytes()
    assert CONTROL.read_bytes() == v.base().encode()
    assert raw == v.c.git(SOURCE, 'agent.py') == v.variant(plan.ARM).encode()
    assert v.c.info(raw.decode()) == dict(sha256=plan.PIN, bytes=849080, usable=50919)
    return raw.decode()


if __name__ == '__main__':
    with patch.multiple(prior, HERE=HERE, PIN=plan.PIN, actual=actual):
        prior.run()

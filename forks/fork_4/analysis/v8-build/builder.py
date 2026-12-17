"""Run the shared full scan and build from the approved, committed functional source."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v8-plan'),str(HERE.parent/'v6-build')]
import capacity as c
import build as prior
PIN='8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f'

def actual(path):
    assert __debug__ and path in prior.FILES
    text=path.read_bytes().decode('utf-8')
    assert c.info(text)==dict(sha256=PIN,bytes=828657,usable=71342)==c.read(c.HERE/'trial.json')
    return text

if __name__=='__main__':
    with patch.multiple(prior,HERE=HERE,PIN=PIN,actual=actual):
        prior.run()

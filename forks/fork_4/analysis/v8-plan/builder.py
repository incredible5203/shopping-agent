"""Build the capacity stage using the shared builder and its concurrent read-only scan."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v6-build')]
import capacity as c
import build as prior

def actual(path):
    assert __debug__ and path in prior.FILES
    raw=path.read_bytes()
    assert len(raw)<900000 and raw.decode('utf-8')==c.reduced()
    assert c.info(c.reduced())['sha256']==c.read(HERE/'capacity.json')['widths']['2']['sha256']
    return raw.decode('utf-8')

if __name__=='__main__':
    with patch.multiple(prior,HERE=HERE,PIN=c.info(c.reduced())['sha256'],actual=actual):
        prior.run()

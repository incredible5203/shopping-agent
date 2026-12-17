"""Use the shared builder and the previous release's concurrent peer scanner."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v6-build')]
import revision as r
import build as prior


def actual(path):
    assert __debug__ and path in r.FILES
    raw=path.read_bytes()
    assert len(raw)<900000 and raw.decode('utf-8')==r.revised()
    assert r.v.info(r.revised())['sha256']==r.PIN
    return raw.decode('utf-8')


if __name__=='__main__':
    assert prior.FILES==r.FILES
    with patch.multiple(prior,HERE=HERE,PIN=r.PIN,actual=actual):
        prior.run()

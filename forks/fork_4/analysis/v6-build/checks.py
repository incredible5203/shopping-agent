"""Run the historical controls on the exact working source or built file."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from v6_steps import ARM, PLAN, PIN, actual, exp, read, identity
import preserve


def run(path, paid):
    actual(path)
    # The historical harness requests a path by arm name. Keep the candidate file read-only.
    used=[]
    def use_file(folder, key):
        assert key=='Fcurrency'
        used.append(key)
        return path
    def identify(key):
        assert key=='Fcurrency'
        return identity(actual(path))
    with patch.object(exp,'write',use_file),patch.object(exp,'describe',identify):
        result=preserve.audit('Fcurrency',paid)
    assert used and result['sha256']==PIN
    prior=read(PLAN/'without-correction-preserve.json')
    for key in ('integrated_digest','panels','selector_delta'):
        assert result[key]==prior[key],key
    assert result['history']==dict(prior['history'],sha256=PIN)
    assert result['equivalent'] and not result['changed']
    actual(path)
    return result


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), indent=2, sort_keys=True))

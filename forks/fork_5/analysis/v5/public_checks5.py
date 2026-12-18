"""Replay local public client and archived response controls against actual candidate bytes."""
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise5 as x
from exercise5 import o, prior, FINAL

def verify(path):
    with patch.object(prior.x,'load',x.load):
        results = prior.pub.verify(path)
    old = o.read('public.json')
    expected = old['proxy_and_archive']
    expected['client']['candidate'] = o.sha(path.read_bytes())
    assert results == expected
    repeated = prior.archive5.observe({'v5':x.load(path)})
    reference = old['repeated']
    for row in reference['repeat'].values():
        row['recoverable'] = {'v5':row['recoverable'][FINAL]}
    assert repeated == reference
    attempts = repeated['repeat']
    assert len(attempts)==78 and sum(r['recoverable']['v5'] for r in attempts.values())==77
    return dict(**results,repeated=attempts,parent_sha=repeated['parent_sha'])

if __name__ == '__main__':
    assert __debug__
    src = o.FORK/('agent_v5.py' if '--frozen' in sys.argv else 'agent.py')
    print(o.encode(verify(src)),end='')

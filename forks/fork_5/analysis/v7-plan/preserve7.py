"""Replay each selected in-memory candidate against the unchanged archived assertions."""
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common7 import o,p,d,prior,s,x,add
import trial7 as t

class Memory:
    def __init__(self,src):self.src=src.encode()
    def read_bytes(self):return self.src

def checks(code):
    a=d.load(code)
    ref=o.read('../v6/checks.json')
    stores={k:s.b.run(a,k) for k in s.b.CASES}
    assert all(s.score(k,v) for k,v in stores.items())
    records={k:prior.digest(v) for k,v in stores.items()}
    assert records==ref['matched_records'],[k for k in records if records[k]!=ref['matched_records'][k]]
    other=dict(extra={k:add.entry(a,k) for k in add.CASES},boundaries=add.boundaries(a),
               attribution=s.ownership(a),revisions=s.changes(a))
    for k,data in other.items():
        assert d.e.normalized(data)==ref[k],k
    return dict(matched=len(records),records=prior.digest(records),
                **{k:dict(n=len(v),digest=prior.digest(v)) for k,v in other.items()})

def run():
    code=t.trial(t.FINAL)
    path=Memory(code)
    saved=checks(code)
    with patch.object(x,'load',lambda path:d.load(path.read_bytes().decode())):
        previous=x.preserved(path)
        proposals=x.proposals(path)
    ref=o.read('../v6/panel.json')
    ref['sha256']=o.sha(code.encode())
    assert proposals==ref
    return dict(control=o.pin(),trial=t.FINAL,checks=saved,previous=previous,proposals=proposals)

if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')

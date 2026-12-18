"""Check v5's exact store records and replay original public-client controls."""
from pathlib import Path
import sys
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial6 as t
from trial6 import o
sys.path.insert(0,str(o.HERE.parent/'v5'))
import exercise5 as prior, public_checks5 as pub
from exercise5 import d,s,w,z,m,controls5

def checks():
    known=o.read('../v5/checks.json')
    code=t.trial(t.FINAL)
    a=d.load(code)
    rows={**{k:s.run(a,k) for k in s.CASES},**{k:w.run(a,k,factory=z.Shop) for k in z.CASES}}
    hashes={k:prior.digest(v) for k,v in d.e.normalized(rows).items()}
    assert hashes==known['matched_records'],[k for k in hashes if hashes[k]!=known['matched_records'][k]]
    groups=dict(controls={k:controls5.run(a,k) for k in controls5.CASES},
                alternate={k:controls5.alternate(a,k) for k in controls5.ALT},
                revisions=m.revisions(a),rewind=z.rewind(a),preserved=prior.preserved(a))
    for k,data in groups.items():
        assert d.e.normalized(data)==known[k],k
    public=o.read('../v5/raw.json')
    digest=o.sha(code.encode())
    public['client']['candidate']=digest
    with patch.object(prior,'load',lambda path:d.load(path.read_bytes().decode())):
        raw=pub.verify(SimpleNamespace(read_bytes=lambda:code.encode()))
    assert d.e.normalized(raw)==public
    return dict(control=o.pin(),trial=digest,matched=len(rows),records=prior.digest(hashes),
                groups={k:dict(n=len(v),sha256=prior.digest(v)) for k,v in groups.items()},
                preserved=groups['preserved'],public_digest=prior.digest(raw))
if __name__=='__main__':
    assert __debug__
    print(o.encode(checks()),end='')

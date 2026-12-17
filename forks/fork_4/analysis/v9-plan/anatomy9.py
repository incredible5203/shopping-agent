"""Compare class members, trace candidate state dependencies and pin the trial bytes."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import v9_arms as v
import anatomy as prior

ARM='UPWCGH'
PIN='e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f'

def graph():
    text=v.variant(ARM)
    identity=v.c.info(text)
    assert identity==dict(bytes=837091,sha256=PIN,usable=62908)
    before=prior.members(v.base())
    after=prior.members(text)
    assert not before.keys()-after.keys()
    delta=sorted(k for k in before if before[k]!=after[k])
    added=sorted(after.keys()-before.keys())
    assert delta==['CartGate.message_evidence','Runtime.act']
    assert added==['CartGate.declared_risk','CartGate.payment_warning']
    fields=prior.fields+'pending_lines early_terms unknown_terms last_message direct_edit tools roles'.split()
    methods=prior.methods+'declared_risk payment_warning work left step call keep_group drop'.split()
    with patch.multiple(prior.indexer,FIELDS=fields,METHODS=methods):
        refs=prior.indexer.index(text)
    assert all(x['definitions'] for x in refs['methods'].values())
    assert all(refs['fields'].values())
    refs.update(changed=delta,added=added,**identity)
    return refs

if __name__=='__main__':
    print(json.dumps(graph(),sort_keys=True,indent=2,default=sorted))

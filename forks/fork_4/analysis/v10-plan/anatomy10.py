"""Compare every method and map readers, writers and callers in the chosen trial."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate10 as v
import anatomy as prior

ARM='KNFA'
PIN='f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5'
FREEZE='f75ed20877b81741a171d72f3968525b4ba157b2'


def graph():
    text=v.variant(ARM)
    identity=v.c.info(text)
    assert identity==dict(bytes=838145, sha256=PIN, usable=61854)
    assert v.c.git(FREEZE,'agent_v9.py')==v.base().encode()
    before=prior.members(v.base())
    after=prior.members(text)
    assert before.keys()==after.keys()
    delta=sorted(k for k in before if before[k]!=after[k])
    assert delta==['CartGate.payment_warning','Runtime.act']
    fields=prior.fields+'pending_lines early_terms unknown_terms last_message direct_edit tools roles'.split()
    methods=prior.methods+'declared_risk payment_warning work left step call keep_group drop'.split()
    with patch.multiple(prior.indexer,FIELDS=fields,METHODS=methods):
        refs=prior.indexer.index(text)
    assert all(x['definitions'] for x in refs['methods'].values())
    assert all(refs['fields'].values())
    refs.update(changed=delta, added=[], removed=[], **identity)
    return refs


if __name__=='__main__':
    print(json.dumps(graph(),sort_keys=True,indent=2,default=sorted))

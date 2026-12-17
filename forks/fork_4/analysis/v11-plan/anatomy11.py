"""Compare every method and map readers, writers and callers in the chosen trial."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate11 as v
import anatomy as prior

ARM='PAEDV'
PIN='d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4'
FREEZE='8186cb226a70a8f4e6a63f4b613a17b87d0ad03b'


def graph():
    text=v.variant(ARM)
    identity=v.c.info(text)
    assert identity==dict(bytes=841425, sha256=PIN, usable=58574)
    assert v.c.git(FREEZE,'agent_v10.py')==v.base().encode()
    before=prior.members(v.base())
    after=prior.members(text)
    assert before.keys() < after.keys()
    added=sorted(after.keys()-before.keys())
    assert added==['CartGate.payment_recorded','CartGate.simple_tools']
    delta=sorted(k for k in before if before[k]!=after[k])
    assert delta==['CartGate.declared_risk','CartGate.payment_warning','CartGate.simple_sale','Runtime.act']
    fields=prior.fields+'pending_lines early_terms unknown_terms last_message direct_edit tools roles early_clock terminal_at note_sold note_named sold_lines unavailable gone'.split()
    methods=prior.methods+'declared_risk payment_warning work left step call keep_group drop payment_recorded simple_tools find_sold mark_gone take_note reread_offers absorb sold_out hr_recheckout hr_sold_swap'.split()
    with patch.multiple(prior.indexer,FIELDS=fields,METHODS=methods):
        refs=prior.indexer.index(text)
    assert all(x['definitions'] for x in refs['methods'].values()), [k for k,x in refs['methods'].items() if not x['definitions']]
    assert all(refs['fields'].values())
    refs.update(changed=delta, added=added, removed=[], **identity)
    return refs


if __name__=='__main__':
    print(json.dumps(graph(),sort_keys=True,indent=2,default=sorted))

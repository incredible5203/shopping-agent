"""Compare every method and map readers, writers and callers in the chosen trial."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate12 as v
import anatomy as prior

ARM='PDHUBR'
PIN='6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01'
FREEZE='84e4b08b0f274b71e7f84118694fc8c52f64e9ee'


def graph():
    text=v.variant(ARM)
    identity=v.c.info(text)
    assert identity==dict(bytes=844626, sha256=PIN, usable=55373)
    assert v.c.git(FREEZE,'agent_v11.py')==v.base().encode()
    before=prior.members(v.base())
    after=prior.members(text)
    assert before.keys() < after.keys()
    added=sorted(after.keys()-before.keys())
    assert added==['CartGate.current_warning']
    delta=sorted(k for k in before if before[k]!=after[k])
    assert delta==['CartGate.payment_warning','Runtime.act']
    fields=prior.fields+'reversal_notice decline_at pending_lines early_terms unknown_terms last_message direct_edit tools roles early_clock terminal_at note_sold note_named sold_lines unavailable gone'.split()
    methods=prior.methods+'current_warning declared_risk payment_warning work left step call keep_group drop payment_recorded simple_tools find_sold mark_gone take_note reread_offers absorb sold_out hr_recheckout hr_sold_swap edit_kind reply_moves swap_links refuse_swap'.split()
    with patch.multiple(prior.indexer,FIELDS=fields,METHODS=methods):
        refs=prior.indexer.index(text)
    assert all(x['definitions'] for x in refs['methods'].values()), [k for k,x in refs['methods'].items() if not x['definitions']]
    assert all(refs['fields'].values())
    refs.update(changed=delta, added=added, removed=[], **identity)
    return refs


if __name__=='__main__':
    print(json.dumps(graph(),sort_keys=True,indent=2,default=sorted))

"""Summarize private v2 recordings. No agent, transcript replay or requests are run."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EPISODES = HERE.parents[1]/'v2-eval/episodes.jsonl'


def observed(root):
    rows = []
    ledger = [json.loads(t) for t in EPISODES.read_text().splitlines()]
    v2 = [r for r in ledger if r['version'] == 'v2']
    assert len(v2) == 74
    for row in v2:
        key = row['task']
        folder = root/(row['cell']+'-v2-s0')
        name = 'X0-'+key+'.json'
        trace = json.loads((folder/'events'/name).read_text(), parse_float=Decimal)
        brief = next(t['brief'] for t in trace if t['kind']=='brief')
        steps = [p for p in brief.get('process', []) if p.get('when') == 'choose']
        blocked = [(i, t) for i, t in enumerate(trace) if t['kind']=='blocked' and 'choice' in t['reason']]
        if not steps:
            assert not blocked
            continue
        assert len(steps) == len(brief['process']) == 1
        world = json.loads((folder/'worlds'/name).read_text())
        contacts = [i for i, c in enumerate(world['canonical_calls'], 1) if c['name']=='contact_customer']
        edits = [i for i, c in enumerate(world['canonical_calls'], 1) if c['name']=='put_quantity']
        gates = [t for t in trace if t['kind']=='gate']
        assert all(g['stage']=='choose' for g in gates)
        models = [m for t in trace if t['kind']=='calls' for m in t['model']]
        assert len(models) == row['calls']
        paid = [m for m in models if m['call']=='gate']
        crashes = [i for i, t in enumerate(trace) if t['kind']=='crash']
        if blocked:
            assert not edits
            assert len(contacts) == world['message_limit'] == row['messages'] == 3
            assert contacts[-1] <= blocked[0][1]['step']
            assert not crashes or min(crashes) > blocked[0][0]
        with (folder/'calls.jsonl').open() as receipts:
            line = next(r for r in map(json.loads, receipts) if r['episode']=='X0:'+key and
                        'REQUEST:\n' in str(r['request']['messages'][-1]['content']))
        request = str(line['request']['messages'][-1]['content']).split('REQUEST:\n')[-1].lower()
        match = next(x for x in ledger if x['version']=='v0' and x['cell']==row['cell'] and x['task']==key)
        rows.append(dict(cell=row['cell'], task=key, v0_credit=match['correct'], v2_credit=row['correct'],
                         step=steps[0]['step'], explicit_first=bool(brief.get('ask_first')),
                         generic_invitation='ask me what you need' in request, shelf_request='shelf offers' in request,
                         contacts=contacts, cart_edits=edits, single_pack_in_reply=any('single' in str(r).lower() for r in world['replies']),
                         malformed_questions=sum('shopper what' in q for q in world['messages']),
                         first_block_after=blocked[0][1]['step'] if blocked else None,
                         blocked=len(blocked), reason=blocked[0][1]['reason'] if blocked else None,
                         gate_records=len(gates), paid_gate_calls=len(paid),
                         gate_usd_from_trace=str(sum((m['usd'] for m in paid), Decimal(0))), crashes=len(crashes)))
    assert len(rows)==8 and sum(r['blocked'] for r in rows)==103
    return dict(ledger=sha256(EPISODES.read_bytes()).hexdigest(), v2_assignments=len(v2), choice=rows)


if __name__ == '__main__':
    print(json.dumps(observed(Path(sys.argv[1])), indent=2))

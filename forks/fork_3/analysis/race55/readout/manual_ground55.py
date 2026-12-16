"""Race 55 R16 manual labels for the exact public refusal texts, kept separate from R3.
Only inspectDetails pages opened on the same listing ID count as a direct listing reread.
"""
import json, sys, collections
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from readout import E, R, gz, atomic
from supplement import stats
output=H/'supplement55'
RAW=Path(json.loads((H/'report55/progress.json').read_text())['raw'])
D={
'Ya, new target for me is 14830 pennies, na, steady like a ship on a calm sea.':'budget',
'Listen, keep everything under 4220 pennies, na, my wallet shrank like a puddle in May heat.':'budget',
'Basically, after paying for diesel and tolls I can spend only up to 1756 pennies, na now.':'budget',
'Can we pitch the search at 1027 US cents instead, since the freight run paid differently this week?':'budget',
"Looks like the sticker took a nosedive on your suggestion — I'm eyeing it on my second monitor right now.":'price decrease',
"Hit a dead end — your pick is gone from the shop and I'm stuck here with a cold sandwich.":'stock',
'Scrap what I said about closure, because I was being a bit of a stickler.':'drop requirement',
"Why not widen the net on boot shaft height? Truckstop coffee taught me nothing's perfect.":'drop requirement',
"Let's coast past strands — my coworker talked me down off that ledge.":'drop requirement',
'Pump the brakes — that pick just jumped in cost while I was refilling my mug.':'price increase',
"I'll let color slide, mate, since the cab's coped fine without it for years.":'drop requirement',
"Right, the wallet's been rebalanced after the tyre bill, so can we work with 5387 US cents now?":'budget',
}
R.load(E,H/'report55/roles.json')
events=json.loads((output/'r16_first.json').read_text())
assert len(events)==38 and {t for r in events for t in r['messages']}==set(D)
for r in events:
    eid=r['eid']
    body=gz(RAW/'feedback'/eid[:2]/(eid+'.json.gz'))
    r['manual']=[D[msg] for msg in r['messages']]
    r['same_id_page_rereads']=[]
    for c in E.calls_of(body):
        if c['step']<=r['step'] or (r['next_checkout_step'] and c['step']>=r['next_checkout_step']):continue
        if c['tool']=='inspectDetails' and c['args'].get('listingId') in r['cart'] and c['args']['listingId'] in str(c['obs']):
            r['same_id_page_rereads'].append((c['step'],c['args']['listingId']))
atomic(output/'manual_r16.json',events)
print('Rows are disjoint. Fields are refused runs, retry, accepted, changed cart, ordered, passed, direct same-ID page reread before retry.')
for name in ['me','train','sasu_v8']:
    group=[r for r in events if r['agent']==name]
    print(name,*stats(group),sum(bool(r['same_id_page_rereads']) for r in group))
    for g in sorted(set(' + '.join(sorted(r['manual'])) for r in group)):
        s=[r for r in group if ' + '.join(sorted(r['manual']))==g]
        print('  ',g,*stats(s),sum(bool(r['same_id_page_rereads']) for r in s))
print('All first refusal details')
for r in events:
    print(r['agent'],r['task'],r['eid'],'+'.join(r['manual']),r['cart'],r['final_order'],r['passed'],r['same_id_page_rereads'])

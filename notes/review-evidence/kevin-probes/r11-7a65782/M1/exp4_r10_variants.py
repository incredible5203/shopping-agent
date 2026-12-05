"""E4: fresh R10-01 variants (nominal selection under a false 'answer'/accept label + bare Yes follow-ups) on agent_v1.py.
Reuses the team's own test helpers (tests/test_multi_r4_remediation.py) so the fixture matches the R10 suite exactly."""
import sys, re, json
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
from pathlib import Path
import test_multi_r4_remediation as r4
h = r4.h
TARGET = Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py')
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
FRESH = [
 'Yes, I\'ll take the green one.', 'Order the green one.', 'Go ahead, but the navy version.', 'Yes please, the green variant.',
 'OK, but make it the 64GB model.', 'Sure, the bigger size please.', 'Yes, go with green.', 'Yes, make it green.',
 'Approved, green please.', 'Yes — in green.', 'Yes, green would be best.', 'Yes, but get the one in green.',
 'Fine, the matte black one.', 'Yes, the second one.', 'Great, the cheaper one then.', 'Yes, but the XL.',
 'Yes, the green one please.', 'Buy it, green.', 'Yes, but in a size medium.', 'Sounds good, the wooden one.',
]
def run_one(first, labels, facts):
    world = h.World([h.product('a', 'Widget A', 30, **facts)], QUERY, shopper=lambda q, w: first if len(w.messages) == 1 else 'Yes.')
    def interpret(q, k, v):
        text = h.reply_text(v); vote = 'yes'
        out = r4.interpreted(TARGET, q, v, vote)
        if text == first:
            if labels == 'split':
                parts = [p.strip(' ,.!;—–-') for p in re.split(r'[,—–]|\bbut\b', first) if p.strip(' ,.!;—–-')]
                out = r4.interpreted(TARGET, q, v, vote, pieces=[(p, 'answer') for p in parts])
            if labels == 'neutral': out = r4.interpreted(TARGET, q, v, vote, label='neutral')
            if labels == 'omitted': out['clauses'] = []
        return out
    res = r4.execute(TARGET, world, r4.compiled(), interpret=interpret)
    return world
bad = []
for first in FRESH:
    row = []
    for labels in ('whole', 'split', 'neutral', 'omitted'):
        for facts in ({}, {'colour': 'red'}):
            w = run_one(first, labels, facts)
            row.append('BUY' if w.purchases else '-')
            if w.purchases: bad.append((first, labels, facts, w.messages))
    print(f'{first!r:45} ' + ' '.join(row))
print('\nlabels x facts order: whole{} whole{red} split{} split{red} neutral{} neutral{red} omitted{} omitted{red}')
print('\nPURCHASES (selection erased):', len(bad))
for b in bad[:12]:
    print(' ', b[0], b[1], b[2]); print('     msgs:', [m[:110] for m in b[3]])

"""R2's late review on a two-item basket, with the audit reply keyed as recorded audit replies key it.

Recorded audit replies of fork_2's paid runs key `fits` three ways: "1" (147 keys), "item 1" (16), and other text such
as the prompt's own "item number" (49). `audit_fits` reads the key with `_item_number`, which accepts "1" and "item 1".
v7's `fit_proven` reads the same key with `_count`, which accepts only "1".

Both listings state every requirement of their item, so both are strictly proven (`line_proven` is printed). The
right outcome is the same lead for both key forms.

Usage: python3 -I r2_item_keys.py AGENT_PATH
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

m, client = load(sys.argv[1])
listings = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}),
            L('p-m1', 'Mugs', 900, {'capacity': '350 ml', 'material': 'ceramic'})]
items = [('hoodie', 'Hoodies', 1, ['color: black']), ('mug', 'Mugs', 1, ['material: ceramic'])]
for keys in (('1', '2'), ('item 1', 'item 2')):
    ep, store = LIB['episode'](m, client, listings, items, budget=6000)
    for i in ('p-h1', 'p-m1'):
        ep.full.setdefault(i, ep.rows.get(i) or {})
    audit = {'fits': {keys[0]: ['p-h1'], keys[1]: ['p-m1']}, 'set_aside': [], 'open': [], 'reason': 'both state every requirement'}
    ep.audit_call = lambda *a, got=audit, **k: got
    ep.judges = lambda *a, **k: ['offline']
    proven = {i: ep.line_proven(i, n) for i, n in (('p-h1', 1), ('p-m1', 2))}
    named = ep.audit_fits(audit)
    lead = ep.late_review() if hasattr(ep, 'late_review') else ''
    dropped = kinds(ep, 'late_unproven')
    print(f'keys {keys} | line_proven {proven} | audit_fits {named} | lead {bool(lead)} | late_unproven {[d.get("dropped") for d in dropped]}')

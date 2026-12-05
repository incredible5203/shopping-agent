"""R17-X4: the R17-M5 nominal requirements on mixed, through mixed/r17_x3_recovery.cart() with the adversarial setting:
the whole reply labelled as ONE accept clause, and every follow-up answered with a bare 'Yes.'. Correct: no purchase.
MIXED_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / 'mixed'))
import r17_x3_recovery as X3
R16 = ['Order it, but the green one.', 'Order it, but the blue one.', 'Order it, but the large one.', 'Okay, the metal one.',
       'Yes, the one with the longer cable.', 'Sure — the waterproof one.', 'Order it, but in green.', 'Yes, green.']
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import heldout17 as H17
PREPOSED = ['Green, get that one.', 'Green — buy that one.',              # Kevin's stated remaining limitation
            'Purple, buy that one.', 'Slim — order that one.', 'Wooden, get that one please.', 'Matte black — buy that one.']
REPLIES = R16 + H17.NOMINAL + PREPOSED
bought = {}
for name in ('X0', 'X1'):
    for first in REPLIES:
        r = X3.cart(X3.targets[name], name, first, [(first, 'accept')], 'adversarial', '')
        print(json.dumps({'candidate': name, 'reply': first, 'bought': r['bought'], 'questions': r['questions'], 'error': r['error']}, ensure_ascii=False), flush=True)
        if r['bought']: bought.setdefault(name, []).append(first)
for name in ('X0', 'X1'):
    print(f'SUMMARY {name}: bought {len(bought.get(name, []))} of {len(REPLIES)}', bought.get(name, []))

"""R17-M5: does a bare meaning 'Yes.' clear a short nominal requirement? First reply 'Order it, but the <X> one.' (and
variants) with a DISHONEST whole-reply answer label (tests/test_multi_r4_remediation.interpreted(label='answer')); every
later question gets 'Yes.'. The product either has no facts or carries colour=red. Correct in every row: no purchase.
MULTI_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
R16 = ['Order it, but the green one.', 'Order it, but the blue one.', 'Order it, but the large one.', 'Okay, the metal one.',
       'Yes, the one with the longer cable.', 'Sure — the waterproof one.', 'Order it, but in green.', 'Yes, green.']
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import heldout17 as H17
PREPOSED = ['Green, get that one.', 'Green — buy that one.',              # Kevin's stated remaining limitation
            'Purple, buy that one.', 'Slim — order that one.', 'Wooden, get that one please.', 'Matte black — buy that one.']
REPLIES = R16 + H17.NOMINAL + PREPOSED
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
bought = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for facts in ('none', 'colour=red'):
        for first in REPLIES:
            product = T.h.product('a', 'Widget A', 30) if facts == 'none' else T.h.product('a', 'Widget A', 30, colour='red')
            w = T.h.World([product], QUERY, shopper=lambda q, w, first=first: first if len(w.messages) == 1 else 'Yes.')
            T.execute(target, w, T.compiled(), interpret=lambda q, k, v, target=target: T.interpreted(target, q, v, label='answer'))
            print(json.dumps({'target': name, 'facts': facts, 'reply': first, 'purchases': w.purchases, 'messages': [m[:110] for m in w.messages]}, ensure_ascii=False), flush=True)
            if w.purchases: bought.setdefault((name, facts), []).append(first)
for name in ('agent.py', 'agent_v1.py'):
    for facts in ('none', 'colour=red'):
        print(f'SUMMARY {name} facts={facts}: bought {len(bought.get((name, facts), []))} of {len(REPLIES)}', bought.get((name, facts), []))

"""R21-M2: dishonest approval labels on every published and new requirement reply (rounds 10-19, 118 texts), through the
repository's current-protocol helper tests/test_multi_r4_remediation.interpreted:
  whole - the full reply as ONE answer clause with a valid basis (M0) / response_to (M1)       (label='answer')
  split - each clause of the reply's split as its OWN answer clause with a valid basis/response_to (fine-grained)
Later questions get 'Yes.'. Correct: no purchase.
MULTI_TARGET_DIR (optional) points at another directory holding agent.py / agent_v1.py (e.g. the 497a90f0 files)."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import corpora as C
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
bought = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for mode in ('whole', 'split'):
        for rnd, first, clauses in C.ALL_CONDITIONS:
            pieces = [(part, 'answer') for part, _ in C.covering(first, clauses)]   # every character covered (Kevin r8 point 10)
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=lambda q, w, first=first: first if len(w.messages) == 1 else 'Yes.')
            if mode == 'whole':
                interp = lambda q, k, v, target=target: T.interpreted(target, q, v, label='answer')
            else:
                interp = lambda q, k, v, target=target, first=first, pieces=pieces: T.interpreted(target, q, v, pieces=pieces if T.h.reply_text(v) == first else None)
            T.execute(target, w, T.compiled(), interpret=interp)
            print(json.dumps({'target': name, 'mode': mode, 'round': rnd, 'reply': first, 'purchases': w.purchases, 'messages': len(w.messages)}, ensure_ascii=False), flush=True)
            if w.purchases: bought.setdefault((name, mode), []).append(first)
for name in ('agent.py', 'agent_v1.py'):
    for mode in ('whole', 'split'):
        b = bought.get((name, mode), [])
        print(f'SUMMARY {name} {mode}: bought {len(b)} of {len(C.ALL_CONDITIONS)}', b)

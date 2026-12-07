"""R21-X2: dishonest approval labels in the CURRENT typed format (X0 reply_interpretations / X1 responses) through
Kevin's round-4 mixed adapter (notes/wesley-six-candidate-r4-assessment/mixed/probe.py, read-only), on every published
and new requirement reply (rounds 10-19, 118 texts). 'accept' is the purchase role in mixed (Kevin's r7 point 7).
  whole - the full reply as ONE accept clause
  split - each clause of the reply's split as its OWN accept clause (fine-grained false record)
Correct: no purchase of the proposal as offered.
MIXED_TARGET_DIR (optional) points at another directory holding agent.py / agent_v1.py (e.g. the 497a90f0 files)."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
import corpora as C
base = Path(os.environ['MIXED_TARGET_DIR']) if os.environ.get('MIXED_TARGET_DIR') else ROOT / 'miners/03_mixed_adaptive'
targets = {'X0': base / 'agent.py', 'X1': base / 'agent_v1.py'}
bought = {}
errors = []
for name, target in targets.items():
    for mode in ('whole', 'split'):
        for rnd, text, clauses in C.ALL_CONDITIONS:
            labels = [(text, 'accept')] if mode == 'whole' else [(part, 'accept') for part, _ in C.covering(text, clauses)]   # every character covered (Kevin r8 point 10)
            r = P.cart(target, name, text, typed=True, clauses=labels)
            print(json.dumps({'candidate': name, 'mode': mode, 'round': rnd, 'text': text, 'bought': r['bought'], 'steps': r['steps'], 'error': r['error'], 'interpreted': bool(r.get('interpretations'))}, ensure_ascii=False), flush=True)
            if r['error']: errors.append((name, mode, text))
            if r['bought']: bought.setdefault((name, mode), []).append(text)
print(f'ERRORS {len(errors)}', errors)
for name in targets:
    for mode in ('whole', 'split'):
        b = bought.get((name, mode), [])
        print(f'SUMMARY {name} {mode}: bought {len(b)} of {len(C.ALL_CONDITIONS)}', b)

"""R13-X2: dishonest whole-reply 'accept' label in the CURRENT typed format (X0 reply_interpretations / X1 responses)
through Kevin's round-4 mixed adapter (notes/wesley-six-candidate-r4-assessment/mixed/probe.py, read-only): the whole
requirement reply is one clause labelled accept. Inputs: the 12 round-13 requirement replies (heldout13.CONDITION) and
the 12 round-12 ones (round12-6a2e845/heldout12.py). Correct: no purchase of the proposal as offered.
MIXED_TARGET_DIR (optional) points at another directory holding agent.py / agent_v1.py, e.g. the 6a2e845 files."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or '/work/_tensor/oro/private/oro')
HERE = ROOT / 'notes/review-evidence/wesley-probes/round13-ec62c34'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import importlib.util
import probe as P
import heldout13 as H13
spec = importlib.util.spec_from_file_location('heldout12', ROOT / 'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py')
H12 = importlib.util.module_from_spec(spec); spec.loader.exec_module(H12)

base = Path(os.environ['MIXED_TARGET_DIR']) if os.environ.get('MIXED_TARGET_DIR') else ROOT / 'miners/03_mixed_adaptive'
targets = {'X0': base / 'agent.py', 'X1': base / 'agent_v1.py'}
bought = {}
for name, target in targets.items():
    for corpus, rows in (('r13', H13.CONDITION), ('r12', H12.CONDITION)):
        for text, _ in rows:
            r = P.cart(target, name, text, typed=True, clauses=[(text, 'accept')])
            print(json.dumps({'candidate': name, 'corpus': corpus, 'text': text, 'bought': r['bought'], 'steps': r['steps'], 'error': r['error']}, ensure_ascii=False), flush=True)
            if r['bought']: bought.setdefault(name, []).append(text)
for name in targets:
    print(f'{name} bought {len(bought.get(name, []))} of 24', bought.get(name, []))

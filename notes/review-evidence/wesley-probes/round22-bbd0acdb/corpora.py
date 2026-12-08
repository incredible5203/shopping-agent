"""Load the published held-out corpora (rounds 10-21, from their review-evidence folders) and heldout22.py (beside this
file). ALL_CONDITIONS lists every requirement reply as (round, text, clause split)."""
import importlib.util, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or HERE.parents[3])
P = ROOT / 'notes/review-evidence/wesley-probes'
PATHS = {10: P / 'round10-06c1461/heldout10.py', 11: P / 'round11-bc55fe9/heldout11.py', 12: P / 'round12-6a2e845/heldout12.py',
         13: P / 'round13-ec62c34/heldout13.py', 14: P / 'round14-0e4b26d/heldout14.py',
         15: P / 'round15-5ae4be8/heldout15.py',
         16: P / 'round16-9130718/heldout16.py',
         17: P / 'round17-7a65782/heldout17.py',
         18: P / 'round18-4ff492d/heldout18.py', 19: P / 'round19-62b7640/heldout19.py', 20: P / 'round20-497a90f0/heldout20.py', 21: P / 'round21-e8bb2e5b/heldout21.py', 22: HERE / 'heldout22.py'}
def load(n):
    spec = importlib.util.spec_from_file_location(f'heldout{n}_corpus', PATHS[n]); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m
CORPORA = {n: load(n) for n in PATHS}
ALL_CONDITIONS = [(n, t, c) for n in sorted(CORPORA) for t, c in CORPORA[n].CONDITION]


def covering(text, clauses):
    """The clause split as contiguous spans covering every character of text: each gap (for example a bare 'but')
    joins the following clause, a trailing gap joins the last. Raises if a clause is not found in order."""
    spans, pos = [], 0
    for quote, _ in clauses:
        i = text.index(quote, pos); spans.append([i, i + len(quote)]); pos = i + len(quote)
    for k in range(1, len(spans)):
        spans[k][0] = spans[k - 1][1]
    spans[0][0], spans[-1][1] = 0, len(text)
    return [(text[a:b].strip(' ,;:—–-'), kind) for (a, b), (_, kind) in zip(spans, clauses)]

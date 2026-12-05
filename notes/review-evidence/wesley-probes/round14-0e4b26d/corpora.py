"""Load the published held-out corpora (rounds 10-13, from their review-evidence folders) and heldout14.py (beside this
file). ALL_CONDITIONS lists every requirement reply as (round, text, clause split)."""
import importlib.util, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or HERE.parents[3])
P = ROOT / 'notes/review-evidence/wesley-probes'
PATHS = {10: P / 'round10-06c1461/heldout10.py', 11: P / 'round11-bc55fe9/heldout11.py',
         12: P / 'round12-6a2e845/heldout12.py', 13: P / 'round13-ec62c34/heldout13.py', 14: HERE / 'heldout14.py'}
def load(n):
    spec = importlib.util.spec_from_file_location(f'heldout{n}_corpus', PATHS[n]); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m
CORPORA = {n: load(n) for n in PATHS}
ALL_CONDITIONS = [(n, t, c) for n in sorted(CORPORA) for t, c in CORPORA[n].CONDITION]

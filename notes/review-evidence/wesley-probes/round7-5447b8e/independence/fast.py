"""Structural comparison of the six candidates with round 4's structure.py helpers, skipping its quadratic near-function step.
Read-only. Repository root: ORO_PRIVATE_ROOT, or five levels above this file."""
import ast, itertools, difflib, os
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
P = str(ROOT / 'notes/review-evidence/wesley-probes/round4-1211214/independence/structure.py')
src = open(P).read().split('\ndata = {}')[0]
ns = {}
exec(compile(src, P, 'exec'), ns)
R = str(ROOT / 'miners')
files = {'S0': f'{R}/01_single_precision/agent.py', 'S1': f'{R}/01_single_precision/agent_v1.py', 'M0': f'{R}/02_multi_optimizer/agent.py', 'M1': f'{R}/02_multi_optimizer/agent_v1.py', 'X0': f'{R}/03_mixed_adaptive/agent.py', 'X1': f'{R}/03_mixed_adaptive/agent_v1.py'}
data = {}
for k, p in files.items():
    tree = ast.parse(open(p).read())
    norm = ns['Normalize']().visit(ast.parse(ast.unparse(tree)))
    fns = {d: n for n, _, d, _ in ns['functions'](tree)}
    data[k] = (ns['shingles'](ns['tokens'](norm)), fns, ns['long_strings'](tree))
for a, b in itertools.combinations(files, 2):
    sa, sb = data[a][0], data[b][0]; i = len(sa & sb)
    shared = sorted(data[a][1][d] for d in data[a][1].keys() & data[b][1].keys())
    pa, pb = data[a][2], data[b][2]
    ps = round(difflib.SequenceMatcher(None, pa, pb, autojunk=False).quick_ratio(), 3) if pa and pb else None
    print(f'{a}/{b}: containment {i/len(sa):.3f}/{i/len(sb):.3f} jaccard {i/len(sa|sb):.3f} identical_fns {len(shared)} {shared[:7]} prompt_char_overlap {ps}')

"""Containment of each candidate's normalised-AST 12-node shingles in archived winner sources. Parses with ast only;
nothing under winners/ is imported or executed. Repository root: ORO_PRIVATE_ROOT, or five levels above this file."""
import ast, glob, hashlib, os
from pathlib import Path
K = 12
class N(ast.NodeTransformer):
    def visit_Name(s, n): return ast.copy_location(ast.Name(id='_', ctx=n.ctx), n)
    def visit_arg(s, n): n.arg, n.annotation = '_', None; return n
    def visit_Attribute(s, n): s.generic_visit(n); n.attr = '_'; return n
    def visit_Constant(s, n): return ast.copy_location(ast.Constant(value='C'), n)
    def visit_FunctionDef(s, n): s.generic_visit(n); n.name, n.returns, n.decorator_list = '_', None, []; return n
    visit_AsyncFunctionDef = visit_FunctionDef
    def visit_ClassDef(s, n): s.generic_visit(n); n.name, n.decorator_list = '_', []; return n
def sh(p):
    try: t = N().visit(ast.parse(open(p, encoding='utf-8', errors='replace').read()))
    except SyntaxError: return None
    q = [type(x).__name__ for x in ast.walk(t)]
    return {hashlib.blake2b(' '.join(q[i:i+K]).encode(), digest_size=8).hexdigest() for i in range(max(0, len(q)-K+1))}
R = str(Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5]))
new = {k: sh(f'{R}/miners/{d}/{f}') for k, d, f in (('S0','01_single_precision','agent.py'),('S1','01_single_precision','agent_v1.py'),('M0','02_multi_optimizer','agent.py'),('M1','02_multi_optimizer','agent_v1.py'),('X0','03_mixed_adaptive','agent.py'),('X1','03_mixed_adaptive','agent_v1.py'))}
paths = sorted(glob.glob(f'{R}/winners/agents/*/agent.py') + glob.glob(f'{R}/winners/research/raw-leaders/*/agent.py'))
best = {k: [] for k in new}
for p in paths:
    o = sh(p)
    if o:
        for k, v in new.items(): best[k].append((round(len(v & o)/len(v), 3), p.split('/')[-2][:13]))
print('scanned', len(paths))
for k in new: print(k, sorted(best[k], reverse=True)[:2])

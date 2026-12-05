"""Identical string constants of 60+ characters shared within each family pair (review signal only)."""
import ast, sys
from pathlib import Path
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
def consts(p):
    t = ast.parse(Path(p).read_text())
    return {n.value for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) >= 60}
for fam in ('01_single_precision', '02_multi_optimizer', '03_mixed_adaptive'):
    a = consts(ROOT / 'miners' / fam / 'agent.py'); b = consts(ROOT / 'miners' / fam / 'agent_v1.py')
    s = sorted(a & b)
    print(f'{fam}: {len(s)} shared')
    for x in s: print('   ', repr(x[:100]))

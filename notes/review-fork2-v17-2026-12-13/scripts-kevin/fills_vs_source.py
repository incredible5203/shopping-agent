"""Kevin's check of the v17 reviews: are DF's functions identical to the source's by syntax tree?

The source (`control/agent_v8.py`) and the agents are parsed as text with `ast`; nothing is executed.
Usage (repository root): python3 -I -B fills_vs_source.py SOURCE AGENT [AGENT ...]
"""
import ast
import sys

NAMES = ('fill_at_decline', 'fill_short_cart', 'fill_empty_cart', 'cart_stated_fits', 'cart_holding', 'stated_fit',
         'affordable_pick', 'whole_cart', 'finish', 'rebuild_cart', 'first_affordable', 'unruled', 'ranked_fits')


def defs(path):
    tree = ast.parse(open(path, encoding='utf-8').read())
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in NAMES:
            out.setdefault(node.name, ast.dump(node, annotate_fields=False, include_attributes=False))
    return out


src = defs(sys.argv[1])
for path in sys.argv[2:]:
    mine = defs(path)
    print(path.rsplit('/', 1)[-1])
    for n in NAMES:
        state = ('absent in both' if n not in mine and n not in src else 'fork only' if n not in src else
                 'removed (source has it)' if n not in mine else 'identical' if mine[n] == src[n] else 'differs')
        print(f'  {n:<18} {state}')

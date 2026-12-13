# The v16 -> v17 source diff and the AST comparison of the DF-touched functions with the source (read as text).
# Run from the repository root: bash diff_v16_v17.sh
cd forks/fork_2 || exit 1
sha256sum agent_v16.py agent_v17.py agent.py dist/agent.py
diff agent_v16.py agent_v17.py | grep -c '^[<>]'
python3 -I - <<'PY'
import ast
def funcs(p):
    out = {}
    for n in ast.walk(ast.parse(open(p).read())):
        if isinstance(n, ast.FunctionDef):
            out.setdefault(n.name, ast.unparse(n))
    return out
f, s = funcs('agent_v17.py'), funcs('control/agent_v8.py')
for n in ['fill_at_decline', 'fill_short_cart', 'fill_empty_cart', 'cart_stated_fits', 'cart_holding', 'whole_cart', 'finish',
          'decline_hold', 'rebuild_cart', 'sound_end', 'cart_sound', 'proven_picks', 'ranked_fits', 'first_affordable', 'unruled']:
    a, b = s.get(n), f.get(n)
    print(f'{n:18s}', 'absent in v17' if not b else 'fork-only' if not a else 'source-identical' if a == b else 'differs from the source')
PY

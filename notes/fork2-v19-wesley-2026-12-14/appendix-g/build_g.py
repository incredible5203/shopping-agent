"""Change G, prepared and not part of fork_2 v19: an invented example of a key run together in the plan prompt.

`PLAN` illustrates "two words run together" with `closuretype`, which is a key of the store's catalogues (finding F6
of the v18 review; f6-root-cause.md). This replaces it in both places by `hingetype`, which is a key or a word of
keys in none of the catalogues read (the qualifying replica's, the practice pack's key names, the keys seen in the
bodies of races 49 to 52). The other example, `lenght`, stays.

The input is read as text and nothing of it is run. `PLAN` must be one line and each old text must occur in it
exactly once. The result is compared with the input by its syntax tree: `PLAN` is the only statement that differs
and no function differs.

usage: python3 -I -B build_g.py IN OUT
"""
import ast
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
EDITS = [
    ('"closure type" for closuretype;', '"hinge type" for hingetype;'),
    ('{"closuretype": "closure type", "lenght": "length"}', '{"hingetype": "hinge type", "lenght": "length"}'),
]


def parts(text):
    funcs, rest = {}, {}
    for index, node in enumerate(ast.parse(text).body):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            funcs[node.name] = ast.dump(node, include_attributes=False)
        else:
            name = ast.unparse(node.targets[0]) if isinstance(node, ast.Assign) else f'{type(node).__name__}{index}'
            rest[name] = ast.dump(node, include_attributes=False)
    return funcs, rest


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    text = source.read_text(encoding='utf-8')
    plan = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PLAN')
    assert plan.lineno == plan.end_lineno, 'PLAN is expected on one line'
    lines = text.split('\n')
    line = lines[plan.lineno - 1]
    for old, new in EDITS:
        assert line.count(old) == 1, (old, line.count(old))
        line = line.replace(old, new)
    lines[plan.lineno - 1] = line
    result = '\n'.join(lines)
    assert 'closuretype' not in result and 'closure type' not in result
    compile(result, 'with_g', 'exec')
    (fa, ra), (fb, rb) = parts(text), parts(result)
    assert fa == fb, 'a function or class differs'
    assert sorted(ra) == sorted(rb) and [k for k in ra if ra[k] != rb[k]] == ['PLAN'], 'a statement other than PLAN differs'
    out.write_text(result, encoding='utf-8')
    data = out.read_bytes()
    print(f'{out.name}: {source.name} with PLAN\'s example of a key run together replaced in two places; nothing else differs')
    print(f'   bytes {len(data)}; SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()

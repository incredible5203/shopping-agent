"""Rebuild the post-review checkout candidate from the immutable paid source."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PAID = '24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d'
BASE = 'cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8'
F = Path('forks/fork_3')
SHARED = ('cap_modes', 'widen_singly', 'title_key', 'shop_rows', 'opened_shop', 'buyable')


def factor(src):
    tree = ast.parse(src)
    constants = {}
    methods = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods[node.name] = {m.name: m for m in node.body if isinstance(m, ast.FunctionDef)}
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            lhs, rhs = node.targets[0], node.value
            pairs = zip(lhs.elts, rhs.elts, strict=True) if isinstance(lhs, ast.Tuple) and isinstance(
                rhs, ast.Tuple) else [(lhs, rhs)]
            for k, v in pairs:
                if isinstance(k, ast.Name):
                    constants[k.id] = v
    aliases = dict(re.findall(r'^(_km_\w+) = (_\w+)$', src, re.M))
    lines = src.splitlines(keepends=True)
    for name in SHARED:
        a, b = [methods[c][name] for c in ('Cairn', 'KmAsk')]
        for node in ast.walk(b):
            if not isinstance(node, ast.Name):
                continue
            assert node.id not in ('super', '__class__')
            if node.id in aliases:
                assert isinstance(node.ctx, ast.Load)
                node.id = aliases[node.id]
            if node.id.startswith('KM_'):
                key = node.id[3:]
                assert isinstance(node.ctx, ast.Load)
                assert ast.dump(constants[key]) == ast.dump(constants[node.id])
                assert isinstance(ast.literal_eval(constants[key]), (str, int, float, tuple))
                for n in (key, node.id):
                    assert sum(isinstance(t, ast.Name) and t.id == n and isinstance(t.ctx, ast.Store)
                               for t in ast.walk(tree)) == 1, n
                node.id = key
        assert ast.dump(a) == ast.dump(b) and not a.decorator_list, name
        lines[b.lineno - 1:b.end_lineno] = [''] * (b.end_lineno - b.lineno + 1)
    end = "'spoken', 'compare_target'):"
    assert src.count(end) == 1
    return ''.join(lines).replace(end, end[:-2] + ', ' + repr(SHARED)[1:] + ':')


def report(stage, src):
    data = src.encode()
    print(stage, len(data), sha256(data).hexdigest(), flush=True)
    assert len(data) < 900000
    compile(src, stage, 'exec')
    return src


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--factor-only', action='store_true')
    args = parser.parse_args()
    assert args.output.resolve() not in {p.resolve() for p in F.glob('agent_v*.py')}
    data = subprocess.check_output(['git', 'show', PAID + ':' + str(F / 'agent.py')])
    assert sha256(data).hexdigest() == BASE
    src = report('factored', factor(data.decode()))
    if not args.factor_only:
        import demand
        import receipts
        import approval
        for mod in (demand, receipts, approval):
            src = report(mod.__name__, mod.patch(src))
    args.output.write_bytes(src.encode())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()

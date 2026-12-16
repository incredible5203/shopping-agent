"""Build the approved checkout change on the exact frozen v7 B source."""
import argparse
import ast
import hashlib
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FORK = HERE.parents[1]
BASE = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
SHARED = ('cart_mark', 'single_target', 'call_mark', 'query_is_new', 'home_label',
          'records_of_item', 'spoken', 'compare_target')


def replace(s, old, new, n=1):
    assert s.count(old) == n, (old, n, s.count(old))
    return s.replace(old, new)


def report(stage, src):
    data = src.encode('utf-8')
    print(stage, len(data), hashlib.sha256(data).hexdigest())
    assert len(data) < 900000
    compile(src, stage, 'exec')


def factor(src):
    aliases = dict(re.findall(r'^(_km_\w+) = (_\w+)$', src, re.M))
    assert len(aliases) == 15
    root = ast.parse(src)
    classes = {c.name: {m.name: m for m in c.body if isinstance(m, ast.FunctionDef)}
               for c in root.body if isinstance(c, ast.ClassDef)}
    lines = src.splitlines(keepends=True)
    for name in SHARED:
        a, b = [classes[cls][name] for cls in ('Cairn', 'KmAsk')]
        for node in ast.walk(b):
            if isinstance(node, ast.Name) and node.id in aliases:
                assert isinstance(node.ctx, ast.Load)
                node.id = aliases[node.id]
        assert ast.dump(a) == ast.dump(b) and not a.decorator_list
        assert not any(isinstance(n, ast.Name) and n.id in {'super', '__class__'} for n in ast.walk(a))
        lines[b.lineno - 1:b.end_lineno] = [''] * (b.end_lineno - b.lineno + 1)
    result = replace(''.join(lines), "'sold_out', 'compare_room'):", "'sold_out', 'compare_room', " + repr(SHARED)[1:] + ':')
    assert len(result.encode()) == 891541
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--parity', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Assertions required')
    source = (FORK / 'agent_v7.py').read_bytes()
    assert hashlib.sha256(source).hexdigest() == BASE
    src = factor(source.decode())
    report('factored', src)
    if not args.parity:
        import order_patch
        import cart_patch
        for stage, patch in [('demand', order_patch.demand), ('cart', cart_patch.patch),
                             ('authorization', order_patch.authorize)]:
            src = patch(src)
            report(stage, src)
    assert args.output.resolve() not in {p.resolve() for p in FORK.glob('agent_v*.py')}
    args.output.write_bytes(src.encode('utf-8'))


if __name__ == '__main__':
    main()

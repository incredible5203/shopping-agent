"""Rebuild the post-refusal checkout candidate in an isolated file."""
import argparse
import ast
import hashlib
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PLAN = runpy.run_path(str(HERE.parent / 'v8-recovery-plan/check_plan.py'))
ROOT = Path('forks/fork_3')
STAGES = ['neutral', 'dispatch', 'stock', 'price', 'schedule', 'refine']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def share(data):
    helpers = PLAN['compare_helpers'](data)
    plan = PLAN['read_at']('9f410e2ef', ROOT / 'analysis/v8-recovery-plan/checks.json')
    import json
    assert helpers == json.loads(plan)['helper_candidates']
    lines = data.decode('utf-8').splitlines(keepends=True)
    tree = ast.parse(data)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    replaced = {h['name'] for h in helpers}
    assert len(replaced) == len(helpers)
    for h in helpers:
        key, other = h['counterpart'], h['name']
        a, b = functions[key], functions[other]
        assert a.lineno < b.lineno and not b.decorator_list
        assert not any(isinstance(n, ast.Name) and n.id in (other, key, '__class__', 'super')
                       for n in ast.walk(b))
        assert not any(isinstance(n, ast.Name) and n.id in (key, other)
                       and isinstance(n.ctx, (ast.Store, ast.Del)) for n in ast.walk(tree))
        assert sum(isinstance(n, ast.FunctionDef) and n.name in (other, key) for n in tree.body) == 2
        lines[b.lineno - 1:b.end_lineno] = [f'{other} = {key}\n'] + [''] * (b.end_lineno - b.lineno)
    result = ''.join(lines)
    assert len(data) - len(result.encode()) == 7581
    return result


def verify(stage, source):
    data = source.encode('utf-8')
    compile(source, stage, 'exec')
    print(stage, len(data), digest(data), flush=True)
    assert len(data) < 900000, len(data)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--stage', choices=STAGES, default=STAGES[-1])
    args = parser.parse_args()
    protected = {p.resolve() for p in ROOT.glob('agent*.py')} | {(ROOT / 'dist/agent.py').resolve()}
    assert args.output.resolve() not in protected
    data = subprocess.check_output(['git', 'show', PLAN['BASE'] + ':' + str(ROOT / 'agent.py')])
    assert digest(data) == PLAN['EXPECTED']
    src = verify('neutral', share(data))
    for stage in STAGES[1:STAGES.index(args.stage)+1]:
        if stage == 'dispatch':
            import transport
            src = verify('transport', transport.patch(src))
        src = verify(stage, __import__(stage).patch(src))
    args.output.write_bytes(src.encode())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()

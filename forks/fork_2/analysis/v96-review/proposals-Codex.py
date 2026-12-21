"""Reconstruct the recorded trials and cross independent cart rules with receipt and buyer controls."""
from pathlib import Path
import ast, json, runpy, symtable, sys
from functools import lru_cache

A = Path(__file__).resolve().parent
J = A.parent / 'v97-plan'
V = A.parent / 'v95-review'
P = runpy.run_path(str(J / 'decision-Codex.py'))
L = runpy.run_path(str(V / 'transfer-Codex.py'))
T, H = P['T'], L['H']
meta, read, sha, pack = T['meta'], T['read'], H['sha'], H['pack']

def small(source):
    scopes = [symtable.symtable(source, 'trial.py', 'exec')]
    for scope in scopes:
        scopes.extend(scope.get_children())
        assert '_n' not in scope.get_identifiers()
        if 'len' in scope.get_identifiers():
            ref = scope.lookup('len')
            assert ref.is_global() and not (ref.is_assigned() or ref.is_imported())
    mark = '_ga=getattr\n'
    new = T['once'](source.replace('len(', '_n('), mark, mark + '_n=len\n')
    assert new.replace('_n=len\n', '').replace('_n(', 'len(') == source
    tree = ast.parse(new)
    tree.body.remove(next(node for node in tree.body if isinstance(node, ast.Assign)
                          and ast.unparse(node) == '_n = len'))
    total = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == '_n':
            assert isinstance(node.ctx, ast.Load)
            node.id = 'len'
            total += 1
    assert total == source.count('len(') and ast.dump(tree) == ast.dump(ast.parse(source))
    return new

@lru_cache(None)
def build():
    previous, _ = L['build']()
    old = previous['compact96']
    edit = previous['forward']
    original = previous['base96']
    assert meta(edit) == read(V / 'transfer-Codex.json')['programs']['forward']
    planned = P['extend'](P['fields'](T['source']('guarded')))
    assert meta(planned) == read(J / 'joint-Codex.json')['program']
    before, after = old.splitlines(True), edit.splitlines(True)
    # Transfer the unique three substitutions by content. The new proposal adds one line.
    assert len(after) == len(before) + 1
    middle = [i for i in range(len(before)) if before[i] != after[i]]
    i, j, k = middle[:3]
    assert before[k:] == after[k+1:]
    joint = planned
    for left, right in [(before[i], after[i]), (before[j], after[j]), (before[k], after[k]+before[k])]:
        joint = T['once'](joint, left, right)
    assert len(joint.encode()) >= 900000
    sources = dict(base96=original, edit=edit, window=planned, compact=small(planned), combined=small(joint))
    for value in sources.values():
        assert len(value.encode()) < 900000
        compile(value, 'trial.py', 'exec')
    return sources, meta(joint)

def prepare(q):
    sources, oversize = build()
    (q / 'arms').mkdir(parents=True, exist_ok=True)
    for name, value in sources.items():
        p = q / 'arms' / (name+'.py')
        if not p.exists():
            p.write_text(value)
        assert p.read_text() == value
    return {'programs': {n: meta(t) for n, t in sources.items()}, 'uncompacted': oversize}

if __name__ == '__main__':
    print(json.dumps(prepare(Path(sys.argv[1])), indent=2))

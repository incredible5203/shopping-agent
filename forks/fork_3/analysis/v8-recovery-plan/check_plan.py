"""Audit the checkout recovery proposal against pinned inputs. No agent is executed."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

F = Path('forks/fork_3')
HERE = F / 'analysis/v8-recovery-plan'
BASE = '4de23a3565886f2b45963efbd74c24bc1f89555f'
EVIDENCE = 'edb41055e'
EXPECTED = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'


def read_at(rev, path):
    return subprocess.check_output(['git', 'show', f'{rev}:{path}'])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_report(name):
    data = read_at(EVIDENCE, F / 'analysis/v8-residuals/out' / (name + '.json'))
    return json.loads(data)


def compare_helpers(data):
    """Estimate the upper bound on space from one small set of helper aliases."""
    tree = ast.parse(data)
    lines = data.splitlines(keepends=True)
    names = ('codes', 'fit_marks', 'block_value', 'pair', 'split_fields', 'attr_block',
             'record_text', 'pairs_block')
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    constants = {}
    stores = Counter(n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
            pairs = zip(target.elts, value.elts, strict=True) if isinstance(target, ast.Tuple) and isinstance(
                value, ast.Tuple) else [(target, value)]
            for left, right in pairs:
                if isinstance(left, ast.Name):
                    constants[left.id] = right
    rows = []
    for name in names:
        key, other = '_' + name, '_km_' + name
        a, b = functions[key], functions[other]
        assert a.lineno < b.lineno and not (a.decorator_list or b.decorator_list)
        assert not stores[key] and not stores[other]
        used = {}
        for node in ast.walk(b):
            if not isinstance(node, ast.Name) or not node.id.startswith(('KM_', '_km_')):
                continue
            assert isinstance(node.ctx, ast.Load)
            alias = node.id
            if alias.startswith('KM_'):
                base = alias[3:]
                assert stores[alias] == stores[base] == 1
                assert ast.dump(constants[alias]) == ast.dump(constants[base]), alias
                literal = ast.literal_eval(constants[alias])
                assert type(literal) in (str, float, int) or (
                    type(literal) is tuple and all(type(x) is str for x in literal)), alias
            else:
                base = '_' + alias[4:]
                if alias[4:] not in names:
                    value = constants[alias]
                    assert stores[alias] == 1 and isinstance(value, ast.Name) and value.id == base
            used[alias] = base
            node.id = base
        b.name = key
        assert ast.dump(a) == ast.dump(b), name
        gross = len(b''.join(lines[b.lineno - 1:b.end_lineno]))
        rows.append(dict(name=other, counterpart=key, line=b.lineno, dependencies=used,
                         body_bytes=gross, hypothetical_alias_bytes=len(f'{other} = {key}\n'.encode())))
    return rows


def projections():
    cases = read_report('cases')
    assert cases['sha256'] == EXPECTED
    by_id = cases['cases']
    assert len(by_id) == 36
    # Only the long no-page cell varies. Keep the two-step warnings unpriced.
    profiles = {'original': set(), 'price_only': {5, 6}, 'stock_only': {1, 3}, 'both': {1, 3, 5, 6}}
    projections = {}
    for name, supported in profiles.items():
        cells, changes = {}, []
        for page in [0, 1]:
            for steps in [2, 10]:
                counts = Counter()
                for index in range(1, 10):
                    key = f'refusal-{page}-{index:02d}-{steps}'
                    case = by_id[key]
                    possible = profiles['both'] if page else supported
                    buy = index == 8 or (steps == 10 and index in possible)
                    assert not buy or len(case['acceptable']) == 1
                    outcome = ('correct purchase' if buy else
                               'lost purchase' if case['acceptable'] else 'correct decline')
                    counts[outcome] += 1
                    if case['outcome'].startswith('correct') and case['outcome'] != outcome:
                        changes.append(key)
                cells[f'page={page}, steps={steps}'] = counts
        expected = ['refusal-0-05-2'] + ([] if 5 in supported else ['refusal-0-05-10'])
        assert changes == expected
        total = sum(cells.values(), Counter())
        assert total == {'correct purchase': 8 + len(supported), 'correct decline': 16,
                         'lost purchase': 12 - len(supported)}
        projections[name] = dict(projected_cells=cells, projected_total=total,
                                 previously_correct_at_risk=changes)
    return dict(observed=cases['totals'], profiles=projections)


def main():
    data = read_at(BASE, F / 'agent.py')
    assert digest(data) == EXPECTED and data == read_at(BASE, F / 'dist/agent.py')
    data.decode('utf-8')
    helpers = compare_helpers(data)
    savings = sum(r['body_bytes'] - r['hypothetical_alias_bytes'] for r in helpers)
    report = dict(base=BASE, sha256=EXPECTED, bytes=len(data), headroom=899999-len(data),
                  evidence_revision=EVIDENCE, helper_candidates=helpers,
                  projected_savings=savings, projected_headroom=899999-len(data)+savings,
                  matrix=projections(), script_sha256=digest(Path(__file__).read_bytes()),
                  status='Planning arithmetic only. No runtime equivalence or candidate score is claimed.')
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    main()

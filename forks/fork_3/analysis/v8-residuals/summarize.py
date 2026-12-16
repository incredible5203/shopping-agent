"""Cross-check the refusal and checkout-event reports. Run from private/oro."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
F = Path('forks/fork_3')
PUBLIC = Path('winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py')
REPAIR = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def methods(path):
    # Parse the original as data only. Compare functions in the same scope.
    functions = {}
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.FunctionDef):
            functions[node.name] = node
        if isinstance(node, ast.ClassDef) and node.name == 'Cairn':
            for child in node.body:
                if isinstance(child, ast.FunctionDef):
                    functions['Cairn.' + child.name] = child
    for function in functions.values():
        if ast.get_docstring(function) is not None:
            function.body.pop(0)
    return functions


def main():
    report = read(OUT / 'manifest.json')
    for key, expected in report['inputs'].items():
        assert digest(Path(key)) == expected
    for key, expected in report['reports'].items():
        assert digest(OUT / (key + '.json')) == expected
    assert digest(HERE / 'refusals.py') == report['script']
    assert digest(F / 'agent.py') == digest(F / 'dist/agent.py') == REPAIR
    assert digest(PUBLIC) == '85dc68342e607b389f90685a5d3fa10a155f230eadfd0094b2455f639269ca4e'
    original, repaired = methods(PUBLIC), methods(F / 'agent.py')
    shared = {}
    for k in ('_v18_page_out', '_v18_refusal_read', '_v18_explained', '_v18_wrap_out', '_v16_budget_reason',
              'Cairn.unread_lines', 'Cairn.reread_offers', 'Cairn.take_note'):
        assert ast.dump(original[k]) == ast.dump(repaired[k])
        shared[k] = dict(public=original[k].lineno, repair=repaired[k].lineno)

    cases = read(OUT / 'cases.json')
    assert cases['sha256'] == REPAIR
    groups = {}
    for page in [False, True]:
        for steps in [2, 10]:
            rows = [r for r in cases['cases'].values() if (r['page'], r['steps']) == (page, steps)]
            assert len(rows) == 9
            groups[f'page={page}, steps={steps}'] = Counter(r['outcome'] for r in rows)

    ce = read(OUT / 'ce_replay.json')
    assert ce['candidate_sha256'] == REPAIR and ce['script_sha256'] == digest(HERE / 'ce_replay.py')
    totals = {arm: {k: sum(cell[arm][k] for cell in ce['summary'].values())
                    for k in ('episodes', 'identical', 'scored', 'matched', 'requests')}
              for arm in ['native', 'candidate']}
    assert totals['native']['identical'] == totals['native']['episodes'] == 104
    assert totals['candidate']['scored'] == totals['candidate']['identical'] == 103
    assert (totals['candidate']['matched'], totals['candidate']['requests']) == (1756, 1757)
    assert len(ce['differences']) == 1 and ce['differences'][0]['stop'] == 'unused replies'
    sold = [x for x in ce['stock_cases'] if x['candidate_repurchase']]
    facts = [x['candidate_evidence'] for x in sold]
    tasks = {x['id'].split('/')[-1] for x in sold}
    assert len(sold) == 14 and len(tasks) == 8
    assert all(x['detail_reads'] == x['stock_ok_true'] > 0 and x['id_in_refusal'] is False
               and x['full_name_in_refusal'] is False for x in facts)
    reads = sum(x['detail_reads'] for x in facts)
    assert reads == 24
    totals.update(repurchase_histories=len(sold), distinct_baskets=len(tasks), post_refusal_reads=reads)

    kl_path = F / 'analysis/v8-build/out/paid/kl.json'
    interface_path = F / 'analysis/v8-repair/out/interfaces.json'
    kl = read(kl_path)['episodes']
    failed = Counter(g['verdict'] for episode in kl.values() for g in episode['goals'] if g['verdict'] != 'correct')
    assert failed == {'needs_not_found': 6, 'request_not_met': 8}
    assert all(g['units'] == g['wanted'] and not g['over_cents'] for r in kl.values() for g in r['goals'])
    checks = read(interface_path)
    assert checks['engine_sha256']['v8'] == REPAIR
    features = checks['arms']['supplemental_read_only_search']['features_per_version']
    interface = {k: {m: x[m] for m in ['wrong_order', 'stop', 'process_misses']}
                 for k, x in features.items() if x['wrong_order'] or x['stop'] or x['process_misses']}
    assert sum(x['wrong_order'] for x in interface.values()) == 62
    inputs = [PUBLIC, kl_path, interface_path, Path('tests/r20_replica_world.py')]
    summary = dict(sha256=REPAIR, identical_ast_without_docstrings=shared, groups=groups,
                   event_playback=totals, paid_kl_failed_goals=failed, interface_search=interface,
                   other_inputs={str(k): digest(k) for k in inputs},
                   reports={p.name: digest(p) for p in sorted(OUT.glob('*.json')) if p.name != 'summary.json'},
                   scripts={p.name: digest(p) for p in sorted(HERE.glob('*.py'))})
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    print(cases['totals'], totals)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    main()

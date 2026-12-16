"""Cross-check the archived KL scores, capped calls and actual purchases without running agents."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

BASE = Path('forks/fork_3/analysis/v8-build/out')
RAW = Path('../../local-runs/anthony-2026-12-16')
REVIEW = Path(__file__).resolve().parents[1]
USD = Decimal('0.000001')


def check(path, expected):
    assert sha256(path.read_bytes()).hexdigest() == expected, str(path)


def rows(path):
    for line in path.read_text().splitlines():
        yield json.loads(line, parse_float=Decimal)


def main():
    report = json.loads((BASE / 'paid/kl.json').read_text(), parse_float=Decimal)
    evidence = json.loads((BASE / 'final/offline.json').read_text())
    for name, digest in evidence['evidence'].items():
        check(BASE / 'final' / name, digest)
    assert evidence['sha256'] == report['sha256']
    check(BASE / 'paid/plan.json', report['plan'])
    coverage, grades, totals = set(), Counter(), Counter()
    spend = Decimal()
    for cell, scores in report['cells'].items():
        old = RAW / 'f3v7b/f3v7-j5' / (cell + '-f3v7-s0')
        folder = RAW / 'f3v8/paid' / (cell + '-f3v8-s0')
        check(old / 'episodes.jsonl', scores['baseline_episodes_sha256'])
        check(old / 'calls.jsonl', scores['baseline_calls_sha256'])
        check(folder / 'episodes.jsonl', scores['episodes_sha256'])
        check(folder / 'calls.jsonl', scores['calls_sha256'])
        original = {x['task']: x['verdict']['correct'] for x in rows(old / 'episodes.jsonl')}
        by_task, paid, capped = Counter(), Decimal(), Counter()
        for call in rows(folder / 'calls.jsonl'):
            if call.get('capped'):
                assert not {'response', 'status', 'cost'}.intersection(call)
                capped[call['episode']] += 1
            else:
                assert call['status'] == 200 and call['cost_reported']
                by_task[call['episode']] += 1
                paid += call['cost']
        assert scores['usd'] == paid.quantize(USD)
        spend += paid
        wins = 0
        for e in rows(folder / 'episodes.jsonl'):
            key = cell + '/' + e['task']
            assert key not in coverage and not e['error'] and not e['hung']
            coverage.add(key)
            meta = report['episodes'][key]
            assert by_task.pop(e['episode']) == e['inference_calls']
            assert meta['baseline'] == original.pop(e['task'])
            assert meta['candidate'] == e['verdict']['correct']
            assert len(e['orders']) == 1 and not e['declines']
            order = e['orders'][0]
            assert order['charged'] == meta['charged'] == sum(g['cents'] for g in meta['goals'])
            lines = {r['id']: r['how_many'] for r in order['lines']}
            assert len(lines) == len(order['lines']) == len(meta['goals'])
            assert lines == {k: v for g in meta['goals'] for k, v in g['lines'].items()}
            details = e['verdict']['details'][0]
            assert details['complete'] == meta['candidate'] and not details['extra_lines']
            for part, goal in zip(details['parts'], meta['goals'], strict=True):
                assert part['task'] == goal['task'] and part['category'] == goal['verdict']
                assert part['units'] == part['units_asked'] == goal['wanted'] == sum(goal['lines'].values())
                assert goal['cents'] <= goal['budget'] and len(goal['lines']) == 1
                totals.update(goals=1, units=part['units'])
                grades[part['category']] += 1
            wins += int(meta['candidate'])
            if capped[e['episode']]:
                assert meta['candidate'] and meta['baseline'] and capped[e['episode']] == 2
        assert wins == scores['candidate'] and not by_task and not original
        totals.update(baskets=scores['total'], wins=wins, refusals=sum(capped.values()))
    assert set(report['episodes']) == coverage and spend.quantize(USD) == report['summary']['spend']
    print('KL', dict(totals), dict(grades), 'USD', spend.quantize(USD))
    new = json.loads((REVIEW / 'out/checkout.json').read_text())
    assert new['artifacts']['v8'] == report['sha256']
    regressed = {k: v['v8'] for k, v in new['cases'].items()
                 if v['v7']['outcome'] == 'ok' and v['v8']['outcome'] != 'ok'}
    classes = Counter()
    for case in regressed.values():
        order, target = case['order'], case['target']
        if not order:
            classes['declined'] += 1
        elif any(q > target.get(i, 0) for i, q in order.items()):
            classes['excess'] += 1
        else:
            assert set(target) - set(order)
            classes['incomplete'] += 1
    assert sum(classes.values()) == new['changes']['regression']
    print('New test cases', len(new['cases']), new['changes'], dict(classes))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()

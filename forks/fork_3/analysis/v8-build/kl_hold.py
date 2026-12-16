"""Diagnose the held KL phase. No network. Cannot authorize any later phase.

The original runner and strict reader reject KL3 because the harness refused
two requests. Audit only admitted calls for billing. Preserve both refused
requests in the separate attempted-request playback and in the hold record.
"""
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paid_read as pr
from paid import SHA, SOURCE, HARNESSES, read, digest

HELD = 't-b47de9595e+t-b834e3e526+t-dea5de2a48'


def kl3(args, review):
    run = 'KL3-f3v8-s0'
    d = args.root / run
    info, plan = read(d / 'summary.json'), read(d / 'plan.json')
    assert all(plan[k] == info[k] for k in ('build', 'artifacts', 'limit_usd', 'per_episode_calls', 'dry'))
    assert info['build'] == args.build and info['artifacts'] == {'X0': [str(SOURCE), SHA]}
    assert digest(d / 'artifacts' / ('X0-' + SHA[:8] + '.py')) == SHA
    assert info['per_episode_calls'] == 120 and info['limit_usd'] == .60 and not info['dry']
    assert info['refused_by_limit'] == 2 and plan['workers'] == 3
    slot = info['slots']['X0']
    assert not slot['hung'] and not slot['errors'] and slot['episodes'] == 9
    tasks = {'+'.join(parts) for parts in pr.ledger.rb.long_baskets(3)}
    assert sorted(plan['jobs']) == sorted(['X0', t] for t in tasks)
    episodes = list(pr.audit.rows(d / 'episodes.jsonl'))
    assert {e['task'] for e in episodes} == tasks and len(episodes) == len(tasks)
    for folder in ('worlds', 'events'):
        assert {f.name for f in (d / folder).glob('*.json')} == {f'X0-{t}.json' for t in tasks}
    billed, refused, spent = defaultdict(list), [], 0
    for i, row in enumerate(pr.audit.rows(d / 'calls.jsonl'), 1):
        ep = row['episode']
        if row.get('capped'):
            assert ep == 'X0:' + HELD and row['call'] == len(billed[ep]) == 12
            assert not {'response', 'status', 'cost', 'elapsed'}.intersection(row)
            assert row['model'] == row['request']['model'] == 'anthropic/claude-haiku-5.5'
            # Same conservative Haiku reservation as the pinned paid_eval.py.
            size = len(json.dumps(row['request'], ensure_ascii=False).encode())
            estimate = size / 3 * 1.5e-6 + int(row['request'].get('max_tokens') or 4096) * 7.5e-6
            refused.append(dict(task=HELD, log_row=i, admitted_before=row['call'], bytes=size,
                                reserve_usd=round(estimate, 8), preceding_reported_usd=round(spent, 9)))
            continue
        assert row['model'] in pr.MODELS and row['request'] and row['response'] and row['status'] == 200
        assert row['cost_reported'] and row['cost'] >= 0
        billed[ep].append(row)
        spent += row['cost']
    assert len(refused) == 2 and sum(map(len, billed.values())) == info['calls'] == 108
    assert set(billed) == {e['episode'] for e in episodes}
    assert info['spent_usd'] == round(spent, 6) <= .60
    assert spent + max(r['reserve_usd'] for r in refused) < .60
    counts, records = Counter(), []
    for e in episodes:
        calls = billed[e['episode']]
        grade, ground = pr.audit.check_episode(d, 'f3v8', 'KL3', e, calls, counts, review)
        row = pr.review_order(d, 'KL3', e, grade, ground, calls, None)
        if row['safety']:
            review.append('KL3 ' + row['task'] + ' ' + ', '.join(row['safety']))
        records.append(row)
    assert sum(r['passed'] for r in records) == slot['correct']
    assert not counts['above']
    files = sorted(p for p in d.rglob('*') if p.is_file() and p.suffix in ('.json', '.jsonl', '.py'))
    return dict(run=run, build=args.build, sha256=SHA, workers=3, spend=info['spent_usd'], episodes=records,
                inputs={str(p.relative_to(d)): digest(p) for p in files}, audit=[dict(counts=counts,
                       admitted=info['calls'], budget_refusals=refused, diagnostic_only=True)])


def main(root):
    plan = read(root / 'plan.json')
    args = SimpleNamespace(phase='kl', root=root, build=plan['build'], sha256=SHA)
    args.workers = pr.validate_plan(args)
    assert plan['reader'] == digest(Path(pr.__file__))
    assert plan['harnesses'] == {str(p): digest(p) for p in HARNESSES}
    original, review = [], ['KL3 had two model requests refused by the cell budget. Diagnostic only.']
    base = pr.read_arm(args, False, original)
    candidate = [pr.check(root, 'f3v8', 'KL2', args.build, SHA, None, review, 3), kl3(args, review)]
    summary = pr.summarize('kl', base, candidate, review)
    assert not summary['bars']['KL'] and summary['review']
    report = dict(phase='kl', build=args.build, sha256=SHA, plan=digest(root / 'plan.json'),
                  summary=summary, baseline=base, candidate=candidate, baseline_review=original,
                  instruments={p.name: digest(p) for p in map(Path, (pr.audit.__file__, pr.ledger.__file__,
                                                                     pr.__file__, __file__))})
    (root / 'kl-held.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(summary)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(Path(sys.argv[1]).resolve())

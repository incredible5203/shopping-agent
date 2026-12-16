"""Write a compact paired record for a completed phase. No model or network access."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paid import SHA, HERE, read, digest, PHASES


def index(runs):
    return {(r['cell'], r['task']): r for run in runs for r in run['episodes']}


def compact(root, phase):
    source = root / ('kl-held.json' if phase == 'kl' else phase + '.json')
    plan = read(root / 'plan.json')
    report = read(source)
    decisions = read(root / (phase + '-decisions.json'))
    assert report['sha256'] == decisions['sha256'] == plan['sha256'] == SHA
    assert report['build'] == decisions['build'] == plan['build']
    assert report['plan'] == digest(root / 'plan.json') and decisions['source_report'] == digest(source)
    assert report['phase'] == decisions['phase'] == phase
    base = index(report['baseline'])
    new = index(report['candidate'])
    assert base.keys() == new.keys()
    summary = report['summary']
    record = dict(phase=phase, build=plan['build'], sha256=SHA, plan=report['plan'],
                  paired_report=digest(source), instruments=report['instruments'],
                  summary=summary, baseline_review=report['baseline_review'], decisions=decisions,
                  cells={}, episodes={}, losses={}, units={}, exceptions=[])
    record['instruments'].update({name: digest(HERE / name) for name in
                                  ('paid_record.py', 'paid_decisions.py', 'paid_trace.py')})
    if phase == 'kl':
        assert summary['review'] and not summary['bars']['KL']
        record['disposition'] = 'HOLD. Diagnostic only. The runner and strict reader rejected KL3.'
    if phase != 'ce':
        traced = read(root / (phase + '-trace.json'))
        assert traced['build'] == plan['build'] and traced['sha256'] == SHA and traced['phase'] == phase
        assert traced['totals']['native'] == summary['paired']
        assert traced['script_sha256'] == record['instruments']['paid_trace.py']
        assert traced['totals']['admitted'] == decisions['counts']['model_calls']
        assert traced['totals']['refused'] == decisions['counts']['budget_refusals']
        record['refused_attempts'] = {c['cell'] + '/' + e['task']: e['refused']
                                      for c in traced['cells'] for e in c['episodes'] if e['refused']}
        record['replay'] = {k: v for k, v in traced.items() if k != 'cells'}
        record['replay']['sha256_report'] = digest(root / (phase + '-trace.json'))
        for cell in traced['cells']:
            for row in cell['episodes']:
                k = cell['cell'], row['task']
                assert row['v8'] == new[k]['passed'] and row['original_b'] == base[k]['passed']
                if row['lost'] or not row['same_outcome_and_store']:
                    record['losses']['/'.join(k)] = row
        assert all('/'.join(k) in record['losses'] for k in summary['losses'])
    counts = Counter()
    for b, c in zip(report['baseline'], report['candidate']):
        cell = c['run'].split('-')[0]
        assert cell in PHASES[phase] and cell == b['run'].split('-')[0]
        record['cells'][cell] = dict(total=len(c['episodes']), baseline=sum(r['passed'] for r in b['episodes']),
                                     candidate=sum(r['passed'] for r in c['episodes']), usd=c['spend'],
                                     audit=c['audit'], calls_sha256=c['inputs']['calls.jsonl'],
                                     baseline_build=b['build'], baseline_sha256=b['sha256'],
                                     baseline_calls_sha256=b['inputs']['calls.jsonl'],
                                     baseline_episodes_sha256=b['inputs']['episodes.jsonl'],
                                     episodes_sha256=c['inputs']['episodes.jsonl'])
        for row in sorted(c['episodes'], key=lambda x: x['task']):
            t = row['task']
            key = cell + '/' + t
            old = base[cell, t]
            meta = dict(baseline=old['passed'], candidate=row['passed'], category=row['category'],
                        ordered=row['ordered'], charged=row['charged'], cost_usd=row['cost_usd'])
            wpath = 'worlds/X0-' + t + '.json'
            assert c['inputs'][wpath] == digest(root / c['run'] / wpath)
            world = read(root / c['run'] / wpath)
            verdicts = {v['task']: v['category'] for v in (world.get('basket_verdict') or {}).get('parts', [])}
            if row['event']:
                meta.update(event=row['event'], baseline_event=old['event'])
            for g in row['goals']:
                counts['exact_units'] += int(g['wanted'] == g['units'])
                counts['missing_units'] += max(0, g['wanted'] - g['units'])
                counts['excess_units'] += g['over_units']
                counts['multiple_listings'] += int(len(g['lines']) > 1)
                counts['listed_price_above_goal_budget'] += int(bool(g['over_cents']))
                if g['over_cents'] or g['over_units'] or g['units'] != g['wanted'] or len(g['lines']) != 1:
                    record['exceptions'].append(dict(id=key, goal=g))
            if phase == 'kl':
                if row['passed'] != old['passed'] or any(g['over_units'] for g in old['goals']):
                    meta['baseline_goals'] = old['goals']
                meta['goals'] = [dict(g, verdict=verdicts.get(g['task'], 'no item verdict')) for g in row['goals']]
            if phase == 'kl' or not row['passed'] or old['passed'] != row['passed'] or row['event'] or row['safety']:
                record['episodes'][key] = meta
            counts['unrelated_listings'] += sum(len(x) for x in row['extra'].values())
    record['units'] = counts
    assert set(record['cells']) == set(PHASES[phase])
    return record


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    root, phase = Path(sys.argv[1]), sys.argv[2]
    output = HERE / 'out/paid'
    output.mkdir(exist_ok=True)
    data = compact(root, phase)
    (output / 'plan.json').write_bytes((root / 'plan.json').read_bytes())
    (output / (phase + '.json')).write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')
    print(phase, data['units'], data['summary']['bars'], data['summary']['review'], data['decisions']['flags'])

"""Compare the original and ticket clocks without reusing unmatched replies.

Run from the private repository. Arguments are P2, checkout, original P2
source, corrected source, candidate source and its expected SHA-256.
Only sanitized episode-level outcomes are emitted.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
import os
from pathlib import Path
import runpy

PLAN = Path(__file__).resolve().parents[1] / 'v22-plan'
LIB = runpy.run_path(str(PLAN / 'followup-replay-Codex.py'))
digest, run, offline = LIB['digest'], LIB['replay'], LIB['offline']


def tickets(rows, events):
    sets = [e['model'] for e in events if e.get('kind') == 'calls']
    if len(sets) != 1 or len(sets[0]) != len(rows):
        return None
    records = sets[0]
    matches = []
    for row in rows:
        usage = (row.get('response') or {}).get('usage') or {}
        match = [i for i, t in enumerate(records)
                 if t['model'] == row['model'] and t.get('in') == usage.get('prompt_tokens')
                 and t.get('out') == usage.get('completion_tokens')
                 and abs(t['seconds'] - row['elapsed']) <= 0.1]
        if len(match) != 1 or match[0] in matches:
            return None
        matches.append(match[0])
    return [records[i]['at'] + records[i]['seconds'] for i in matches]


def compare(engine, native, disk, rows, episode):
    offline.configure_world(engine, disk)
    ref, actions = run(engine, native, rows, episode)
    if not ref.get('same') or actions != disk['calls']:
        return dict(status='native_mismatch', request=ref.get('first_change'))
    result, current = run(engine, 'working', rows, episode)
    diff = offline.first_action_difference(actions, current)
    if 'first_change' in result:
        assert result['first_change'] == result['matched_calls'] + 1
        status = 'stopped_on_model_request'
    else:
        status = 'equal' if result.get('same') and not diff else 'different_ending'
    row = dict(status=status, request=result.get('first_change'), steps=len(current))
    if diff:
        row.update(at=diff['at'], before=(diff['before'] or {}).get('name'), after=(diff['after'] or {}).get('name'))
    return row


def replay_job(job):
    directory, cohort, prior, paths = job
    os.environ['REPLICA_SHOPPER_SEED'] = directory.name.rsplit('-s', 1)[1]
    normal = runpy.run_path(str(LIB['HELPER']))
    normal['PATHS'].update(paths)
    timing = LIB['timed_helper'](paths)
    native, episodes, calls, hashes, summary = offline.load_run(directory, normal['br'].replay.load_calls)
    assert digest(paths[native]) == summary['artifacts']['X0'][1]
    assert set(prior) == {e['task'] for e in episodes} and len(episodes) == len(prior)
    results = []
    for ep in sorted(episodes, key=lambda x: x['task']):
        task = ep['task']
        world, events = (directory / part / f'X0-{task}.json' for part in ('worlds', 'events'))
        hashes.update({world: digest(world), events: digest(events)})
        disk = json.loads(world.read_text())
        assert disk['task'] == task and not disk['harness_errors'] and disk['orders'] == ep['orders']
        assert disk['declines'] == ep['declines'] and not ep.get('hung') and not ep.get('error')
        rows = calls[task]
        assert len(rows) == ep['inference_calls'] and all(row.get('status') is not None for row in rows)
        scaled = compare(normal, native, disk, rows, ep)
        values = tickets(rows, json.loads(events.read_text()))
        timed = dict(status='unverified_ticket')
        if values:
            timing['run'].__globals__['completed_at'] = values
            timed = compare(timing, native, disk, rows, ep)
        expected = prior[task]
        assert expected['prior_complete'] == bool(ep['orders'] and ep['verdict']['correct'])
        results.append(dict(cohort=cohort, run=directory.name, task=task,
                            prior_complete=expected['prior_complete'], prior_charge=expected['prior_charge'],
                            prior_correct_decline=expected['prior_correct_decline'],
                            v22_scaled=expected['status'], scaled=scaled, ticket=timed))
    assert all(digest(p) == h for p, h in hashes.items())
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('p2', 'checkout', 'failed', 'corrected', 'working'):
        parser.add_argument(name, type=Path)
    parser.add_argument('sha256')
    parser.add_argument('--workers', type=int, default=5)
    args = parser.parse_args()
    paths = {'failed-v22': args.failed, 'corrected-v22': args.corrected, 'working': args.working}
    pins = {args.failed: offline.FAILED_V22_SHA, args.corrected: offline.CORRECTED_V22_SHA,
            args.working: args.sha256,
            LIB['MANIFEST']: '0072a690a5c4953b01cbda1759eb12e0ca1efa2cf06401ab297f02ac7ac51a48',
            LIB['HELPER']: '8e3c8c7c2f359cf37441a2d734d8973389c51d1efdcf124fd8e1769486c4a0b4'}
    assert all(digest(p) == sha for p, sha in pins.items())
    baseline = list(map(json.loads, LIB['MANIFEST'].read_text().splitlines()))
    jobs = []
    for cohort, directory in [('immediate', args.checkout), ('failed_v22', args.p2)]:
        members = [r for r in baseline if r['cohort'] == cohort]
        for name in sorted({r['run'] for r in members}):
            jobs.append((directory / name, cohort, {r['task']: r for r in members if r['run'] == name}, paths))
    with ProcessPoolExecutor(args.workers) as pool:
        rows = [r for group in pool.map(replay_job, jobs) for r in group]
    assert len(rows) == len({(r['cohort'], r['run'], r['task']) for r in rows}) == 176
    assert all(digest(p) == sha for p, sha in pins.items())
    print(json.dumps(dict(candidate_sha256=args.sha256, roles={k: digest(v) for k, v in paths.items()})))
    for row in rows:
        print(json.dumps(row, separators=(',', ':')))
    for cohort in ('immediate', 'failed_v22'):
        for clock in ('scaled', 'ticket'):
            selected = [r for r in rows if r['cohort'] == cohort]
            print(json.dumps(dict(cohort=cohort, clock=clock, totals=Counter(r[clock]['status'] for r in selected),
                                  prior_complete=Counter(r[clock]['status'] for r in selected if r['prior_complete']),
                                  prior_declines=Counter(r[clock]['status'] for r in selected if r['prior_correct_decline']))))


if __name__ == '__main__':
    main()

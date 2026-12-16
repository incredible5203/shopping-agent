"""Replay archived checkout events and KL histories, offline only.

Run from private/oro with assertions enabled.
python3 -I -B forks/fork_3/analysis/v8-recovery/archived.py CANDIDATE.py HASH OUT.json

A completed diagnostic may have changes or unmatched requests. Check the
reported differences and holds. No playback result clears the paid KL hold.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import FunctionType

FORK = Path('forks/fork_3')
OLD = FORK / 'analysis'
CE = OLD / 'v8-residuals/ce_replay.py'
KL = OLD / 'v8-repair/replay_kl.py'
BASE = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
BUILD = '4de23a3565886f2b45963efbd74c24bc1f89555f'
INPUTS = {
    CE: '0f8cd847efd8e2ea2b434ac0f3147ac8e5dbb96276b4c4bfbf0807b8ceca4e2c',
    KL: '523e7e61970daf42196402b829dd1ae949f250feb4d10ea40b483bddfb713487',
    CE.parent / 'out/ce_replay.json': 'c6fd9cb52751eeea9fb2a5ec44a051c8c1d20bc34b829ece0bf2a7b738e057bb',
    KL.parent / 'out/kl_replay.json': '03d4be040f942a165ad0350bf59519b50ce61ebb658d895d5d6ca67770f195ef',
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def observe(p, key, task, calls, episode, recording, native):
    """Retain the original CE grading logic. Capture the prefix even on a model mismatch."""
    ce = p['_ce']
    try:
        row = ce['outcome'](p, key, task, calls, episode, recording, native)
    except Exception as exc:
        if native:
            raise
        return dict(id=key + '/' + task, stop='playback error', error=repr(exc)[:300],
                    matched=0, requests=len(calls), actions=[])
    return attach(row, p['world'])


def attach(row, world):
    # Include the observed prefix and its digest for the known unscored history.
    row['actions'] = world.calls
    row['trace'] = fingerprint([world.calls, world.results, world.canonical_calls,
                                world.canonical_observations, world.orders, world.declines])
    row['orders'] = len(world.orders)
    row['declines'] = len(world.declines)
    row['ground'] = (world.checkout_event or {}).get('ground')
    if world.harness_errors:
        row['error'] = str(world.harness_errors)[:300]
        row['stop'] = 'harness error'
    if row['stop']:
        row['correct'] = None
    else:
        row['ending'] = dict(orders=world.orders, declines=world.declines)
        row['missing_ending'] = row['orders'] + row['declines'] != 1
    return row


def ce_cell(job):
    key, source, expected = job
    ce = runpy.run_path(str(CE))

    def player(path, sha, version):
        p = ce['player'](path, sha, version)
        p['_ce'] = ce
        return p

    # Supply a per-run module namespace. Leave the historical reader and all
    # native artifact, task-set and ledger digest checks in place.
    fn = ce['play_cell']
    local = dict(fn.__globals__, player=player, outcome=observe, V8=expected)
    return FunctionType(fn.__code__, local)((key, source))


def kl_cells(job):
    _, source, expected = job
    kl = runpy.run_path(str(KL))
    report, hashes = kl['verify_inputs']()
    native = source is None
    if native:
        source = kl['PAID'] / 'KL2-f3v8-s0/artifacts' / f"X0-{kl['V8'][:8]}.py"
        expected = kl['V8']
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        try:
            p = kl['player'](source, expected, 7)
            rows = []
            for key, episode in kl['ledgers'](p, report).items():
                try:
                    row = kl['compare'](p, key, episode)
                except Exception as exc:
                    if native:
                        raise
                    rows.append(dict(id=key, stop='playback error', error=repr(exc)[:300],
                                     matched=0, requests=len(episode[-1]), actions=[]))
                    continue
                if native:
                    assert row['identical'], row
                row.update(same=row['identical'], correct=row['replay_correct'], requests=row['attempts'],
                           action_count=row.pop('actions'))
                rows.append(attach(row, p['world']))
            assert kl['verify_inputs']() == (report, hashes)
            return rows
        finally:
            tempfile.tempdir = None


def summary(rows):
    graded = [r for r in rows if not r['stop']]
    return dict(episodes=len(rows), scored=len(graded), unscored=len(rows) - len(graded),
                requests=sum(r['requests'] for r in rows), matched=sum(r['matched'] for r in rows),
                matched_refusals=sum(r.get('matched_refusals', 0) for r in rows),
                errors=sum('error' in r for r in rows), identical_to_native=sum(r['same'] for r in graded),
                correct=sum(r['correct'] for r in graded), orders=sum(r['orders'] for r in graded),
                declines=sum(r['declines'] for r in graded), missing_endings=sum(r['missing_ending'] for r in graded),
                stock=sum(bool(r.get('sold')) for r in graded), repurchases=sum(bool(r.get('repurchased')) for r in graded))


def compare(base, candidate):
    assert [r['id'] for r in base] == [r['id'] for r in candidate]
    deltas = Counter()
    changes = []
    for a, b in zip(base, candidate, strict=True):
        assert a['requests'] == b['requests']
        if a['stop'] or b['stop']:
            deltas['unscored_both' if a['stop'] and b['stop'] else
                   'newly_unscored' if b['stop'] else 'newly_scored'] += 1
            if a.get('correct') and b['stop']:
                deltas['prior_pass_unscored'] += 1
        else:
            deltas['compared'] += 1
            deltas[{(1, 1): 'retained', (1, 0): 'lost', (0, 1): 'gained', (0, 0): 'both_failed'}[
                a['correct'], b['correct']]] += 1
            stock = bool(a.get('sold')), bool(b.get('sold'))
            if any(stock):
                deltas[{(1, 1): 'stock_both', (1, 0): 'stock_reference_only',
                        (0, 1): 'stock_candidate_only'}[stock]] += 1
            if a.get('repurchased') != b.get('repurchased'):
                deltas['new_repurchase' if b.get('repurchased') else 'removed_repurchase'] += 1
        if a == b:
            deltas['equal_including_prefix'] += 1
            continue
        left, right = a['actions'], b['actions']
        shared = next((i for i, (x, y) in enumerate(zip(left, right)) if x != y), min(len(left), len(right)))
        def detail(row):
            return {k: v for k, v in row.items() if k != 'actions'}
        changes.append(dict(id=a['id'], common_store_actions=shared,
                            reference_suffix=left[shared:], candidate_suffix=right[shared:],
                            reference=detail(a), candidate=detail(b)))
    return dict(counts=dict(deltas), changes=changes)


def validate(runs, ce, kl):
    expected = ce['read'](CE.parent / 'out/ce_replay.json')
    for key in ce['HASHES']:
        for label in ('native', 'repair'):
            rows = runs[label][key]
            prior = expected['summary'][key]['native' if label == 'native' else 'candidate']
            assert ce['summarize'](rows) == prior, (label, key)
    rows = [r for k in ce['HASHES'] for r in runs['repair'][k] if r['stop']]
    assert [{k: r[k] for k in ('id', 'matched', 'requests', 'stop')} for r in rows] == expected['differences']
    prior = kl['read'](KL.parent / 'out/kl_replay.json')
    for label in ('native', 'repair'):
        rows = [dict(r, actions=r['action_count']) for r in runs[label]['KL']]
        assert kl['summarize'](rows) == prior['reference']
    for key in runs['native']:
        assert all(r['same'] and not r['stop'] and not r['missing_ending'] for r in runs['native'][key])


def run(args, folder):
    assert args.output.suffix == '.json' and not args.output.exists(), 'Choose a new JSON destination'
    data = args.candidate.read_bytes()
    assert sha256(data).hexdigest() == args.sha256 and len(data) < 900000
    for path, want in INPUTS.items():
        assert digest(path) == want, path
    ce, kl = runpy.run_path(str(CE)), runpy.run_path(str(KL))
    report, hashes = kl['verify_inputs']()
    assert not args.output.resolve().is_relative_to(kl['PAID'])
    prior = folder / 'repair.py'
    prior.write_bytes(subprocess.check_output(['git', 'show', BUILD + ':' + str(FORK / 'agent.py')]))
    assert digest(prior) == ce['V8'] == BASE
    candidate = folder / 'candidate.py'
    candidate.write_bytes(data)
    runs = {}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for label, src, sha in [('native', None, None), ('repair', prior, BASE), ('candidate', candidate, args.sha256)]:
            jobs = {k: pool.submit(ce_cell, (k, src, sha)) for k in ce['HASHES']}
            jobs['KL'] = pool.submit(kl_cells, ('KL', src, sha))
            runs[label] = {k: f.result() for k, f in jobs.items()}
            for group in ('CE', 'KL'):
                rows = [r for k, cell in runs[label].items() if (k == 'KL') == (group == 'KL') for r in cell]
                print(label, group, summary(rows), flush=True)
    validate(runs, ce, kl)
    result = dict(candidate_sha256=args.sha256, repair_sha256=BASE, script_sha256=digest(Path(__file__)),
                  diagnostic_only=True, phase_pass_eligible=False, kl_disposition=report['disposition'],
                  inputs={str(k): v for k, v in INPUTS.items()}, ce_cells=ce['HASHES'], kl_cells=hashes,
                  summary={}, cells={}, unscored=[], errors=[])
    for group in ('CE', 'KL'):
        rows = {label: [r for key, cell in cells.items() if (key == 'KL') == (group == 'KL') for r in cell]
                for label, cells in runs.items()}
        assert len({r['id'] for r in rows['native']}) == len(rows['native']) == (22 if group == 'KL' else 104)
        result['summary'][group] = {label: summary(items) for label, items in rows.items()}
        for label in ('repair', 'native'):
            result['summary'][group]['vs_' + label] = compare(rows[label], rows['candidate'])
        for r in rows['candidate']:
            if r['stop']:
                result['unscored'].append({k: r[k] for k in ('id', 'stop', 'matched', 'requests')})
            if 'error' in r:
                result['errors'].append(dict(id=r['id'], error=r['error']))
    for key in [*ce['HASHES'], *kl['CELLS']]:
        by_role = {label: run[key] if key in run else [r for r in run['KL'] if r['id'].startswith(key + '/')]
                   for label, run in runs.items()}
        result['cells'][key] = {label: summary(items) for label, items in by_role.items()}
        result['cells'][key]['vs_repair'] = compare(by_role['repair'], by_role['candidate'])['counts']
    result['equal_to_repair'] = all(not v['vs_repair']['changes'] for v in result['summary'].values())
    assert digest(args.candidate) == args.sha256
    assert kl['verify_inputs']() == (report, hashes)
    if args.sha256 == BASE:
        assert result['equal_to_repair']
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open('x') as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')
    print('Evidence', args.output, digest(args.output), 'equal_to_repair', result['equal_to_repair'])
    return int(bool(result['errors']))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('output', type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        sys.exit(run(parser.parse_args(), Path(tmp)))

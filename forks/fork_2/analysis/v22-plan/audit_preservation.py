"""Audit the v22 cart update against unchanged tests and prior complete purchases.

Offline only. Run from the private repository. Use a new output directory,
the completed checkout-wave directory, the original v22 P2 directory and
the original build's strict 130-episode comparison file. The two diagnostic
copies change only review input generation. Neither is a delivery artifact.
"""

import argparse
import hashlib
import json
import os
import re
import runpy
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE))
from p2_judge import goal_outcomes
import recorded_replay as offline

BASE = 'dd58245f9b2c64b7d0f6b6294d4cd23176d07a40'
CANDIDATE = '97b8f55bf8f6d4c6b6ab2734ea135dc9e0207d07'
OLD = '14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'
NEW = '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e'
ORIGINAL = '485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0'
CHECKS = {'basket': 83, 'checkout': 41, 'checkout_holdout': 7, 'refusal_store': 10,
          'refresh_correction': 30, 'spending_correction': 24, 'review_correction': 26}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blob(revision, name):
    return subprocess.check_output(['git', 'show', f'{revision}:forks/fork_2/{name}'], cwd=REPO)


def sources(out):
    old, new = blob(BASE, 'agent.py'), blob(CANDIDATE, 'agent.py')
    assert (digest(old), digest(new)) == (OLD, NEW)
    assert new == blob(CANDIDATE, 'dist/agent.py')
    base, current = old.decode(), new.decode()
    wording = current.replace('with matching listing and stock evidence for item',
                              'and stating nothing against item').replace(
        'other read listings with matching evidence for item {number}',
        'other read listings of item {number} that no record rules out')
    assert sum(a != b for a, b in zip(current.splitlines(), wording.splitlines(), strict=True)) == 2

    def renderer(source):
        begin = source.index('    def verdict_listings(')
        return source[begin:source.index('    def short_record(', begin)]

    diagnostic = current.replace(renderer(current), renderer(base))
    text = {'paid': base, 'candidate': current, 'old_wording': wording, 'old_renderer': diagnostic}
    paths = {}
    for label, src in text.items():
        paths[label] = out / (label + '.py')
        paths[label].write_text(src)
    return paths


def run(cmd, log):
    with log.open('w') as stream:
        return subprocess.run([sys.executable, '-I', '-B', *cmd], cwd=REPO, stdout=stream, check=False).returncode


def original_checks(out, sources, p2):
    # All seven unique files, including the two modified suites, come from the old build.
    checks = out / 'checks'
    checks.mkdir()
    (out / 'analysis').symlink_to(HERE.parent, target_is_directory=True)
    assert (HERE.parent / 'v21-instruments/fixture_store.py').read_bytes() == blob(
        BASE, 'analysis/v21-instruments/fixture_store.py')
    for name in CHECKS:
        path = checks / f'v22_{name}.py'
        path.write_bytes(blob(BASE, 'checks/' + path.name))
    summary = {}
    for name in CHECKS:
        path = checks / f'v22_{name}.py'
        args = {'review_correction': [p2], 'spending_correction': ['--paid-evidence', p2]}.get(name, [])
        summary[name] = {}
        for label in ('paid', 'candidate'):
            log = out / f'{label}-{name}.out'
            code = run([path, sources[label], *args], log)
            lines = log.read_text().splitlines()
            failed = [x for x in lines if x.startswith(('BAD ', 'FAIL '))]
            passed = sum(x.startswith(('ok ', 'PASS ')) for x in lines)
            assert passed + len(failed) == CHECKS[name] and code == int(bool(failed)), (name, label, code)
            summary[name][label] = {'passed': passed, 'failed': failed}
    return summary


def replay(out, paths, checkout, label):
    runs = [checkout / 'AE-v22-corrected-s0'] + [checkout / f'KE6-v22-corrected-s{i}' for i in range(4)]
    log = out / (label + '.jsonl')
    args = [HERE / 'recorded_replay.py', '--corrected-v22', paths['paid'], '--arm', 'working',
            '--working', paths[label], '--working-sha256', digest(paths[label].read_bytes()), '--reservations']
    for directory in runs:
        args.extend(['--run', directory])
    code = run(args, log)
    records = list(map(json.loads, log.read_text().splitlines()))
    assert records[-1]['kind'] == 'summary'
    assert code == int(bool(records[-1]['counts'].get('native_mismatch')))
    return log


def coverage(log, count, native_sha, target_sha):
    rows = list(map(json.loads, log.read_text().splitlines()))
    assert rows[0]['sources']['working']['sha256'] == target_sha
    assert rows[-1]['kind'] == 'summary'
    episodes, originals, outcomes = {}, {}, {}
    for r in rows:
        kind = r['kind']
        if kind in ('sources', 'summary', 'run_summary'):
            continue
        directory = Path(r['directory'])
        if kind == 'recording':
            assert rows[0]['sources'][r['native']]['sha256'] == native_sha
            for file, expected in r['log_sha256'].items():
                assert digest((directory / file).read_bytes()) == expected
            plan = json.loads((directory / 'plan.json').read_text())
            batch = list(map(json.loads, (directory / 'episodes.jsonl').read_text().splitlines()))
            assert sorted(plan['jobs']) == sorted([[ep['slot'], ep['task']] for ep in batch])
            for ep in batch:
                assert not ep['hung'] and not ep['error'] and len(ep['orders']) + len(ep['declines']) == 1
                key = (directory.name, ep['task'])
                assert key not in episodes
                episodes[key] = ep
            continue
        key = (directory.name, r['task'])
        if kind in ('native_equal', 'native_mismatch'):
            assert key not in originals
            originals[key] = kind
            if kind == 'native_equal':
                continue
        else:
            assert kind == 'comparison' and originals[key] == 'native_equal'
            assert r['status'] in ('equal', 'different_ending', 'stopped_on_model_request')
        assert key not in outcomes
        outcomes[key] = r
    assert len(episodes) == count and episodes.keys() == originals.keys() == outcomes.keys()
    buckets = defaultdict(Counter)
    complete = []
    for key, ep in episodes.items():
        row = outcomes[key]
        status = row.get('status', row['kind'])
        group = buckets[status]
        ordered = bool(ep['orders'])
        correct = ep['verdict']['correct']
        goals = goal_outcomes(ep, ep['task'].split('+'), ordered)
        group.update(episodes=1, orders=int(ordered), complete=int(ordered and correct),
                     correct_declines=int(bool(ep['declines'] and correct)),
                     prior_correct_goals=sum(v == 'correct' for v in goals.values()),
                     stopped_in_review=int('check_cart' in (row.get('at_change') or [])))
        if ordered and correct:
            complete.append(dict(run=key[0], task=key[1], status=status, first_change=row.get('model_call'),
                                 first_store_difference=(row.get('first_action_difference') or {}).get('at')))
    return dict(by_status=dict(buckets), previous_complete=complete), {
        k: v.get('status', v['kind']) for k, v in outcomes.items()}


def listing_ids(request):
    content = request['messages'][-1]['content']
    _, _, listings = content.partition('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')
    return re.findall(r'^(p-[0-9a-f]+) \(', listings, re.M)


def review_differences(out):
    """Recreate only the first changed request on verified native prefixes."""
    helper = runpy.run_path(str(HERE.parent / 'v21-build/cross_replay_v21.py'), run_name='review_audit')
    helper['PATHS']['working'] = out / 'candidate.py'
    assert offline.sha(helper['PATHS']['working']) == NEW
    records = list(map(json.loads, (out / 'candidate.jsonl').read_text().splitlines()))
    native = {(r['directory'], r['task']) for r in records if r['kind'] == 'native_equal'}
    changes = []
    for row in records:
        if row['kind'] == 'recording':
            folder = Path(row['directory'])
            os.environ['REPLICA_SHOPPER_SEED'] = str(row['seed'])
            _, episodes, calls, _, _ = offline.load_run(folder, helper['br'].replay.load_calls)
        if row.get('status') != 'stopped_on_model_request' or 'check_cart' not in row['at_change']:
            continue
        task = row['task']
        assert row['directory'] == str(folder) and (str(folder), task) in native
        saved = folder / 'worlds' / f'X0-{task}.json'
        assert offline.sha(saved) == row['world_sha256']
        offline.configure_world(helper, json.loads(saved.read_text()))
        expected = next(ep for ep in episodes if ep['task'] == task)
        result, actions = helper['run']('working', calls[task], expected, capture_next_request=True)
        assert result['first_change'] == row['model_call'] and result['matched_calls'] == row['model_call'] - 1
        before = listing_ids(calls[task][row['model_call'] - 1]['request'])
        after = listing_ids(result['next_request'])
        removed = [i for i in before if i not in after]
        bought = [line['id'] for order in expected['orders'] for line in order['lines']]
        changes.append(dict(run=folder.name, task=task, changed_call=row['model_call'], store_steps=len(actions),
                            before=before, after=after, removed=removed, removed_and_later_ordered=sorted(
                                set(removed) & set(bought)), complete=bool(bought and expected['verdict']['correct'])))
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('checkout', 'p2', 'replay130', 'out'):
        parser.add_argument('--' + arg, required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir()
    paths = sources(out)
    result = {'source_sha256': {k: digest(v.read_bytes()) for k, v in paths.items()}}
    result['original_checks'] = original_checks(out, paths, args.p2.resolve())
    result['prior_130'], _ = coverage(args.replay130, 130, ORIGINAL, NEW)
    states = {}
    for label in ('candidate', 'old_wording', 'old_renderer'):
        log = replay(out, paths, args.checkout.resolve(), label)
        result[label], states[label] = coverage(log, 46, OLD, result['source_sha256'][label])
        print(label, result[label]['by_status'], flush=True)
    paired = Counter(tuple(states[arm][key] for arm in states) for key in states['candidate'])
    result['candidate_wording_renderer'] = [{'statuses': k, 'episodes': n} for k, n in sorted(paired.items())]
    result['review_differences'] = review_differences(out)
    (out / 'summary.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()

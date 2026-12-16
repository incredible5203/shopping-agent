"""Register and audit cart-repair runs offline. No launcher or network requests.

Historical mode replays local store calls only. A future candidate must be
registered with --register FULL_COMMIT SHA256. The digest of that independent
manifest is required for subsequent --wave checks. No report authorizes spend.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cart_judge_repair as judge
import checkout_correction_matrix as jobs
import checkout_correction_judge as paired
from audit_paid_wave import audit, amount, jsonl
from p2_judge import read, load_run

ROOT = Path(__file__).resolve().parents[4]
BASELINES = Path(__file__).with_name('cart-repair-baselines.json')
SOURCE = 'forks/fork_2/agent.py'
MODELS = ['anthropic/claude-haiku-5.5', 'anthropic/claude-sonnet-5.5']
PHASES = ('checkout', 'remaining')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def references():
    baseline = read(BASELINES)
    index = ROOT / baseline['archive_index']
    require(jobs.sha(index) == baseline['archive_index_sha256'], 'archive index changed')
    exposure = read(index)
    require(jobs.sha(jobs.MATRIX) == baseline['matrix_sha256'] == exposure['matrix_sha256'], 'matrix changed')
    for path, digest in baseline['replica_sha256'].items():
        require(jobs.sha(ROOT / path) == digest, f'replica changed at {path}')
    return baseline, jobs.load_matrix(), exposure['references']


def registration(commit, digest):
    baseline, matrix, refs = references()
    disallowed = {baseline['held_sha256'], refs['immediate']['artifact_sha256'],
                  matrix['failed_v22']['sha256'], matrix['frozen_g']['sha256']}
    require(re.fullmatch('[0-9a-f]{40}', commit) and re.fullmatch('[0-9a-f]{64}', digest)
            and digest not in disallowed, 'require a new, fully pinned repair')
    candidate = (commit, SOURCE, digest)
    waves = [jobs.correction_plan(matrix, phase, *candidate) for phase in PHASES]
    return dict(schema=baseline['schema'], baselines_sha256=jobs.sha(BASELINES), build=commit, path=SOURCE,
                sha256=digest, models=MODELS, waves=waves)


def verify_artifact(manifest):
    expected = registration(manifest['build'], manifest['sha256'])
    require(manifest == expected, 'candidate or registration changed')
    jobs.verify_candidate(manifest['build'], SOURCE, manifest['sha256'])
    raw = subprocess.check_output(['git', 'show', manifest['build'] + ':forks/fork_2/dist/agent.py'], cwd=ROOT)
    require(hashlib.sha256(raw).hexdigest() == manifest['sha256'], 'distribution differs from registered source')


def verify_plans(manifest, plans, *, stage=False):
    expected = manifest['waves'][:1] if stage else manifest['waves']
    # The wrapper adds scheduling metadata after registering the exact ordered jobs.
    registered = []
    for raw in plans:
        plan = dict(raw)
        if 'start' in plan:
            require(datetime.fromisoformat(plan.pop('start')).tzinfo is not None, 'missing launch timezone')
        parallel = plan.pop('parallel_runs', 1)
        require(type(parallel) is int and 1 <= parallel <= len(plan['jobs']), 'invalid parallel run count')
        registered.append(plan)
    require(registered == expected, 'wrong candidate, stage, scope or job order')
    entries = [(job['name'], 'X0', task) for plan in plans for job in plan['jobs'] for task in job['tasks']]
    require(len(set(entries)) == len(entries) == (46 if stage else 130), 'incomplete or duplicated jobs')
    require(len({x[0] for x in entries}) == (5 if stage else 19), 'incorrect run count')
    return set(entries)


def verify_calls(episodes, calls, summary, job):
    ids = [('X0', task) for task in job['tasks']]
    require([(e['slot'], e['task']) for e in episodes] == ids and len(set(ids)) == len(ids),
            'episode identities, order or coverage differ')
    require(summary['calls'] == len(calls) and not summary['refused_by_limit'], 'incomplete or capped calls')
    observed = Counter()
    costs = Counter()
    for row in calls:
        episode, request = row['episode'], row['request']
        observed[episode] += 1
        require(row['call'] == observed[episode] <= job['episode_call_cap']
                and row.get('status') == 200 and not row.get('capped') and not row.get('transport_error')
                and row.get('cost_reported') is True and isinstance(row.get('response'), dict)
                and isinstance(row['response'].get('choices'), list) and row['response']['choices']
                and isinstance(request, dict) and request.get('model') in MODELS
                and row.get('model') == request['model'] and request.get('temperature') == 0
                and request.get('reasoning') in (None, {'effort': 'low'}), 'missing or inconsistent paid call')
        costs[episode] += amount(row['cost'])
    require(set(observed) == {'X0:' + task for _, task in ids}, 'missing or extra episode call stream')
    for ep in episodes:
        episode = 'X0:' + ep['task']
        require(not ep['error'] and not ep['hung'] and ep['episode'] == episode
                and observed[episode] == ep['inference_calls']
                and abs(amount(ep['cost_usd']) - costs[episode]) <= Decimal('0.000001'),
                f'{episode}: incomplete run, call or cost mismatch')
    require(abs(sum(costs.values()) - amount(summary['spent_usd'])) <= Decimal('0.000001'),
            'recorded spend differs from calls')


def inspect_run(directory, job, sha, *, candidate=False):
    if candidate:
        jobs.verify_runner_plan(directory, job)
    summary, episodes = load_run(directory, sha, job['episodes'])
    names = {f'X0-{t}.json' for t in job['tasks']}
    for folder in ('events', 'worlds'):
        require({f.name for f in (directory / folder).glob('*.json')} == names,
                f'{directory}: missing or extra {folder}')
    calls, partial = jsonl(directory / 'calls.jsonl')
    require(not partial and not jsonl(directory / 'episodes.jsonl')[1], f'{directory}: partial log')
    verify_calls(episodes, calls, summary, job)
    rows = [judge.episode(directory, job, ep) for ep in episodes]
    if candidate:
        require(all(row['ordered'] != row['declined'] for row in rows), 'incomplete terminal evidence')
    return rows


def archive(root, matrix, refs, job, arm):
    if arm != 'immediate':
        path = jobs.archived_run(matrix, root, job, arm)
        if path is None:
            return None
        return path, matrix[arm]['sha256']
    ref = refs[arm]
    record = next((row for row in ref['jobs'] if (row['cell'], row['seed']) == (job['cell'], job['seed'])), None)
    if record is None:
        return None
    directory = root / record['path']
    require(jobs.archive_fingerprint(directory) == record['archive_sha256'], 'immediate archive changed')
    jobs.verify_runner_plan(directory, dict(job, build=ref['build'], path=ref['path'], sha256=ref['artifact_sha256']))
    return directory, ref['artifact_sha256']


def historical(root):
    baseline, matrix, refs = references()
    native = matrix['failed_v22']
    all_jobs = [j for phase in PHASES for j in jobs.correction_jobs(
        matrix, phase, native['build'], native['path'], native['sha256'])]
    report = {}
    for arm, ref in refs.items():
        rows = []
        runs = 0
        for job in all_jobs:
            match = archive(root, matrix, refs, job, arm)
            if match:
                directory, sha = match
                rows.extend(inspect_run(directory, job, sha))
                runs += 1
        totals = paired.counts(rows)
        entry = dict(episodes=len(rows), runs=runs, orders=sum(r['ordered'] for r in rows),
                     complete=totals['complete_orders'], correct_goals=totals['goals']['correct'],
                     goals=sum(totals['goals'].values()), declines=totals['declined'],
                     correct_declines=totals['correct_single_declines'])
        unfinished = len(rows) - entry['orders'] - entry['declines']
        if unfinished:
            entry['unfinished'] = unfinished
        require(entry == ref['recorded'], f'{arm}: mismatched prior outcomes {entry}')
        report[arm] = entry
        if arm == 'immediate':
            holds = [r['checkout_audit'] for r in rows]
            findings = dict(
                false_price_holds_by_episode=sorted(len(a['verified_false_holds']) for a in holds
                                                    if a['verified_false_holds']),
                first_unproved_price_steps=sorted(h['step'] for a in holds for h in a['review_required']
                                                 if h.get('reason') == 'unproved refresh'),
                unsupported_objective_holds=sum(bool(v['issues']) for a in holds for v in a['vetoes']),
                complete_basket_charges=sorted(r['charged'] for r in rows if r['complete'] and '+' in r['task']))
            require(findings == baseline['expected_immediate'], f'wrong legacy hold attribution {findings}')
            report['immediate_findings'] = findings
    return report


def accepted(report, *, stage=False):
    return (report['complete_matrix'] == (not stage) and report['scope'] == ('checkout' if stage else 'full')
            and not report['issues'] and not report['quality_review_required']
            and not report['results']['review_required'] and not report['results']['bars_failed'])


def results(rows):
    totals = paired.counts(rows)
    mechanisms = ('price', 'stock', 'budget up', 'budget down', 'drop',
                  'structured_review', 'broken_cart', 'standing_refusal')
    totals['unmeasured'] = [m for m in mechanisms if not totals['opportunities'].get(m)]
    return totals


def evaluate(root, manifest, waves, prior_usd, competing, *, stage=False):
    """Return a review report. Quality flags cannot be cleared by a clean runner exit."""
    verify_artifact(manifest)
    baseline, matrix, refs = references()
    plans = [read(w / 'wave-plan.json') for w in waves]
    expected = verify_plans(manifest, plans, stage=stage)
    require(prior_usd >= amount(baseline['last_settled_usd']), 'stale opening ledger')
    cap = sum(amount(p['planned_limit_usd']) for p in plans)
    require(prior_usd + competing + cap <= amount(baseline['limit_usd']), 'reserved spend exceeds ledger')
    issues, quality, directories, seen, rows, summaries = [], [], [], set(), [], []
    paired_rows = defaultdict(list)
    for folder, plan in zip(waves, plans):
        costs = audit(folder)
        status = read(folder / 'wave-summary.json')
        require(not costs['partial_status_row'] and not status['unstarted'] and not status['blocking_runs']
                and amount(status['spend_reported_usd']) == costs['provider_reported_usd']
                and status['phase'] == plan['phase'] and status['runs_finished'] == status['runs_planned'] == len(plan['jobs'])
                and all(r['state'] == 'complete' and not r['issues'] for r in costs['runs']), 'incomplete or failed wave')
        start = len(rows)
        group = []
        for job in plan['jobs']:
            run = folder / job['name']
            group.append(run)
            current = inspect_run(run, job, manifest['sha256'], candidate=True)
            rows.extend(current)
            seen.update((job['name'], 'X0', row['task']) for row in current)
            for arm in refs:
                match = archive(root, matrix, refs, job, arm)
                if match is None:
                    continue
                path, sha = match
                prior = inspect_run(path, job, sha)
                comparison = paired.compare(run, current, path, prior)
                paired_rows[arm].append(dict(run=job['name'], **comparison))
                for change in comparison['changes']:
                    if change['lost_complete']:
                        quality.append(dict(arm=arm, run=job['name'], **change))
        integrity = paired.integrity(manifest['sha256'], group)
        directories.extend(group)
        totals = results(rows[start:])
        if not all(report['passes'] for report in integrity.values()) or totals['bars_failed'] or totals['review_required']:
            issues.append(plan['phase'] + ' failed execution or checkout checks')
        summaries.append(dict(phase=plan['phase'], runs=len(group), costs=costs, results=totals, integrity=integrity))
    require(seen == expected and len(rows) == len(expected), 'missing or duplicated candidate row')
    integrity = paired.integrity(manifest['sha256'], directories)
    if not all(row['passes'] for row in integrity.values()):
        issues.append('combined execution checks failed')
    for arm, ref in refs.items():
        pairs = paired_rows[arm]
        n = sum(p['prior']['episodes'] for p in pairs)
        require(n == (46 if stage else ref['recorded']['episodes']), f'{arm}: paired coverage changed')
        for metric in ('complete_orders', 'correct_goals'):
            old, new = (sum((p[s]['goals'].get('correct', 0) if metric == 'correct_goals' else p[s][metric])
                            for p in pairs) for s in ('prior', 'current'))
            if new < old:
                quality.append(dict(arm=arm, metric=metric, prior=old, current=new))
    return dict(scope='checkout' if stage else 'full', complete_matrix=not stage, build=manifest['build'],
                sha256=manifest['sha256'], opening_usd=prior_usd, competing_usd=competing,
                results=results(rows), issues=issues, quality_review_required=quality,
                comparisons=dict(paired_rows), waves=summaries, integrity=integrity, episodes=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive-root', type=Path, default=ROOT.parent.parent)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--historical', action='store_true')
    action.add_argument('--register', nargs=2, metavar=('FULL_COMMIT', 'SHA256'))
    action.add_argument('--manifest', type=Path)
    parser.add_argument('--manifest-sha256')
    parser.add_argument('--wave', type=Path, action='append', help='checkout first, then remaining')
    parser.add_argument('--stage', action='store_true', help='require exactly the complete first wave')
    parser.add_argument('--opening-usd', type=amount, help='reconciled before all supplied waves')
    parser.add_argument('--competing-usd', type=amount)
    args = parser.parse_args()
    passed = True
    if args.manifest:
        if not args.wave or args.opening_usd is None or args.competing_usd is None:
            parser.error('candidate checks need wave folders, reconciled opening ledger and competing reservations')
        require(jobs.sha(args.manifest) == args.manifest_sha256, 'independent manifest digest mismatch')
        report = evaluate(args.archive_root, read(args.manifest), args.wave, args.opening_usd,
                          args.competing_usd, stage=args.stage)
        passed = accepted(report, stage=args.stage)
        report['automated_checks_passed'] = passed
    elif args.stage or args.wave or args.manifest_sha256:
        parser.error('wave checks require a registered manifest')
    elif args.register:
        report = registration(*args.register)
        verify_artifact(report)
    else:
        report = historical(args.archive_root)
    print(json.dumps(report, indent=2, sort_keys=True, default=str))
    return int(not passed)


if __name__ == '__main__':
    raise SystemExit(main())

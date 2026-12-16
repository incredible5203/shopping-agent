"""Verify complete, pinned recorded_replay.py --arm working logs.

Accept a combined replay or concatenated per-run logs. Exit 2 for incomplete
or inconsistent inputs, 1 for any unresolved or changed outcome, 0 only for
full native and candidate equality. This script never runs an agent.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cart_repair_matrix as matrix
from cart_repair_matrix import jobs, jsonl, require, read, load_run
from p2_judge import goal_outcomes

NATIVE = {'immediate': 'corrected-v22', 'failed_v22': 'failed-v22'}


def catalog(root, cohort):
    _, registry, refs = matrix.references()
    ref = refs[cohort] if cohort == 'immediate' else registry[cohort]
    sha = ref.get('artifact_sha256', ref.get('sha256'))
    runs = {}
    for phase in matrix.PHASES:
        for job in jobs.correction_jobs(registry, phase, ref['build'], ref['path'], sha):
            match = matrix.archive(root, registry, refs, job, cohort)
            if not match:
                continue
            path, digest = match
            summary, batch = load_run(path, sha, job['episodes'])
            calls, partial = jsonl(path / 'calls.jsonl')
            require(digest == sha and not partial and not jsonl(path / 'episodes.jsonl')[1], 'truncated reference')
            matrix.verify_calls(batch, calls, summary, job)
            hashes = {name: jobs.sha(path / name) for name in ('plan.json', 'summary.json', 'episodes.jsonl', 'calls.jsonl')}
            tasks = {}
            for ep in batch:
                task = ep['task']
                world = path / 'worlds' / f'X0-{task}.json'
                record = read(world)
                require(len(ep['orders']) + len(ep['declines']) == 1 and record['orders'] == ep['orders']
                        and record['declines'] == ep['declines'] and record['task'] == task
                        and not record['harness_errors'], 'unverified reference ending')
                tasks[task] = (ep, jobs.sha(world))
            runs[path.name] = dict(build=ref['build'], log_sha256=hashes, case_count=len(batch),
                                   seed=job['seed'], native=NATIVE[cohort], tasks=tasks)
    counts = refs[cohort]['recorded']
    require(len(runs) == counts['runs'] and sum(len(r['tasks']) for r in runs.values()) == counts['episodes'],
            'registered run coverage changed')
    return sha, runs


def classify(row, ep):
    task = ep['task']
    order = ep['orders'][0] if ep['orders'] else None
    outcome = goal_outcomes(ep, task.split('+'), bool(order))
    verdict = ep['verdict']
    status = row.get('status', row['kind'])
    if row['kind'] == 'comparison':
        require(row.get('arm') == 'working' and status in ('equal', 'different_ending', 'stopped_on_model_request'),
                'unsupported or failed comparison')
        expected = ([v['category'] for v in verdict['details'][0]['parts']] or ['declined']
                    if '+' in task else [verdict['category']])
        require(row['native_verdict'] == expected and 0 <= row['matched_model_calls'] <= ep['inference_calls'],
                'wrong native outcome or impossible model count')
        if status == 'stopped_on_model_request':
            require(row['model_call'] == row['matched_model_calls'] + 1 and row['verdict'] is None,
                    'reply reused at changed request')
        else:
            require(row['model_call'] is None and isinstance(row['verdict'], list), 'ending without a verdict')
        if status == 'equal':
            require(row['first_action_difference'] is None and row['matched_model_calls'] == ep['inference_calls']
                    and row['verdict'] == expected, 'false equality claim')
    difference = row['first_action_difference']
    suffix = bool(status == 'stopped_on_model_request' and difference and difference.get('before') is not None
                  and difference.get('after') is None)
    if status == 'native_mismatch':
        store = 'native mismatch'
    elif suffix:
        store = 'unexecuted suffix'
    elif difference:
        store = 'different action or ending'
    else:
        store = 'no observed action difference'
    return dict(task=task, status=status, store=store, prior_complete=bool(order and verdict['correct']),
                prior_correct_decline=bool(not order and verdict['correct']), prior_correct_goals=sum(
                    c == 'correct' for c in outcome.values()), prior_charge=order['charged'] if order else None,
                model_call=row.get('model_call'), first_action_difference=difference,
                prior_goals=outcome, observed_verdict=row.get('verdict'))


def validate(rows, runs, native, native_sha, working_sha):
    opened = False
    current = None
    finished = set()
    outcomes = []
    for row in rows:
        kind = row['kind']
        if kind == 'sources':
            require(not opened and row['sources'][native]['sha256'] == native_sha
                    and row['sources']['working']['sha256'] == working_sha, 'source hash or replay boundary')
            opened, invocation = True, Counter()
            continue
        require(opened, 'missing replay header')
        if kind == 'summary':
            require(current is None and invocation and row['counts'] == dict(invocation), 'inconsistent replay summary')
            opened = False
            continue
        name = Path(row['directory']).name
        if kind == 'recording':
            require(current is None and name in runs and name not in finished, 'unknown or repeated run')
            spec = runs[name]
            require(all(row[k] == v for k, v in spec.items() if k != 'tasks'), 'recording identity or log mismatch')
            current, states, counts = name, {}, Counter()
            continue
        require(current == name, 'unexpected run boundary')
        if kind == 'run_summary':
            require(states.keys() == spec['tasks'].keys() and all(state == 'closed' for state in states.values())
                    and row['counts'] == dict(counts), 'incomplete run or inconsistent summary')
            finished.add(name)
            current = None
            invocation.update(counts)
            continue
        require(kind in ('native_equal', 'native_mismatch', 'comparison'), f'incomplete or invalid replay row {kind}')
        task = row['task']
        ep, digest = spec['tasks'][task]
        require(row['native'] == native and row['seed'] == spec['seed'] and row['world_sha256'] == digest,
                'wrong episode or world hash')
        if kind == 'comparison':
            require(states.get(task) == 'equal', 'candidate comparison without native equality or repeated row')
            counts['working:' + row['status']] += 1
        else:
            require(task not in states, 'repeated native episode')
            counts[kind] += 1
            if kind == 'native_equal':
                require(row['model_calls'] == ep['inference_calls'] and row['actions'] == len(ep['world_calls']),
                        'truncated native replay')
                states[task] = 'equal'
                continue
        states[task] = 'closed'
        outcomes.append(dict(run=name, **classify(row, ep)))
    require(not opened and finished == set(runs), 'missing run or summary')
    by_status, interruptions = defaultdict(Counter), Counter()
    for entry in outcomes:
        totals = by_status[entry['status']]
        totals.update(episodes=1, prior_complete=int(entry['prior_complete']),
                      prior_correct_goals=entry['prior_correct_goals'],
                      prior_correct_declines=int(entry['prior_correct_decline']))
        if entry['status'] == 'stopped_on_model_request':
            interruptions[entry['store']] += 1
    return dict(scope_complete=True, runs=len(finished), episodes=len(outcomes), working_sha256=working_sha,
                status=dict(by_status), interruptions=interruptions, all_equal=set(by_status) == {'equal'},
                successes_needing_review=[r for r in outcomes if r['prior_complete'] and r['status'] != 'equal'],
                changed_endings=[r for r in outcomes if r['status'] == 'different_ending'], episodes_by_run=outcomes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive-root', type=Path, default=matrix.ROOT.parent.parent)
    parser.add_argument('--cohort', required=True, choices=NATIVE)
    parser.add_argument('--working-sha256', required=True)
    parser.add_argument('--report', type=Path)
    parser.add_argument('logs', type=Path, nargs='+')
    args = parser.parse_args()
    try:
        require(re.fullmatch('[a-f0-9]{64}', args.working_sha256), 'missing candidate hash')
        native_sha, runs = catalog(args.archive_root, args.cohort)
        rows = []
        for source in args.logs:
            lines, partial = jsonl(source)
            require(lines and not partial, f'empty or partial log {source}')
            rows.extend(lines)
        result = validate(rows, runs, NATIVE[args.cohort], native_sha, args.working_sha256)
        result.update(cohort=args.cohort, logs=[dict(path=str(p), sha256=jobs.sha(p)) for p in args.logs])
        if args.report:
            with args.report.open('x') as out:
                json.dump(result, out, sort_keys=True, indent=2)
                out.write('\n')
    except (OSError, KeyError, TypeError, IndexError, ValueError) as exc:
        parser.error(str(exc))
    del result['episodes_by_run']
    for name in ('successes_needing_review', 'changed_endings'):
        result[name] = len(result[name])
    print(json.dumps(result, sort_keys=True))
    return int(not result['all_equal'])


if __name__ == '__main__':
    raise SystemExit(main())

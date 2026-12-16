"""Judge archived checkout-correction waves without provider or store calls."""

import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import zip_longest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_paid_wave import audit
from checkout_correction_matrix import archived_run, correction_jobs, load_matrix, verify_correction_plan
from p2_judge import episode_result, load_run, read, summarize


def episode_models(directory):
    calls = defaultdict(list)
    with (directory / 'calls.jsonl').open() as source:
        for line in source:
            row = json.loads(line)
            choices = (row.get('response') or {}).get('choices', []) if isinstance(row.get('response'), dict) else []
            replies = [(choice.get('finish_reason'), (choice.get('message') or {}).get('content'),
                        [tool.get('function') for tool in (choice.get('message') or {}).get('tool_calls') or []])
                       for choice in choices]
            calls[row['episode'][3:]].append((row['request'], row.get('status'), replies))
    return calls


def first_model_difference(before, after):
    for call, (left, right) in enumerate(zip_longest(before, after), 1):
        if left is None or right is None:
            return {'call': call, 'kind': 'length'}
        if left[0] != right[0]:
            keys = sorted(k for k in left[0].keys() | right[0].keys() if left[0].get(k) != right[0].get(k))
            return {'call': call, 'kind': 'request', 'changed_fields': keys}
        if left[1:] != right[1:]:
            return {'call': call, 'kind': 'reply_to_equal_request'}
    return None


def first_store_difference(before, after, task):
    path = f'worlds/X0-{task}.json'
    left, right = read(before / path), read(after / path)
    for step, actions in enumerate(zip_longest(left['canonical_calls'], right['canonical_calls']), 1):
        if actions[0] != actions[1]:
            return {'step': step, 'kind': 'action', 'before': actions[0], 'after': actions[1]}
        if left['canonical_observations'][step - 1] != right['canonical_observations'][step - 1]:
            return {'step': step, 'kind': 'observation'}
    return None


def compare(directory, rows, archive, reference):
    prior = {row['task']: row for row in reference}
    if prior.keys() != {row['task'] for row in rows}:
        raise ValueError(f'{directory}: archive comparison has different task identities')
    old_models, models = episode_models(archive), episode_models(directory)
    changes = []
    for current in rows:
        task = current['task']
        old = prior[task]
        if any(old[key] != current[key] for key in ('goals', 'complete', 'declined')):
            changes.append(dict(task=task, prior_goals=old['goals'], current_goals=current['goals'],
                                lost_complete=bool(old['complete'] and not current['complete']),
                                model=first_model_difference(old_models[task], models[task]),
                                store=first_store_difference(archive, directory, task)))
    return dict(archive=str(archive), prior=summarize(reference), current=summarize(rows), changes=changes)


def read_job(directory, job, sha, *, correction=False, audit_limit_trace=True):
    _, rows = load_run(directory, sha, job['episodes'], float(job['limit_usd']) if correction else None)
    return [episode_result(directory, job['cell'], job['seed'], ep, correction=correction,
                           audit_limit_trace=audit_limit_trace) for ep in rows]


def counts(rows):
    totals = summarize(rows)
    totals['rounded_episode_cost_usd'] = totals.pop('paid_usd')
    opportunities = Counter()
    reviews = []
    for row in rows:
        evidence = row.get('checkout_audit', {})
        opportunities.update(evidence.get('opportunities', {}))
        if evidence.get('review_required') or row['unknown']:
            reviews.append(dict(task=row['task'], holds=evidence.get('review_required', []), unknown=row['unknown']))
    single = [row for row in rows if '+' not in row['task']]
    totals.update(opportunities=dict(opportunities), review_required=reviews,
                  complete_baskets=sum(row['complete'] for row in rows if '+' in row['task']),
                  correct_single_purchases=sum(row['ordered'] and row['category'] == 'correct' for row in single),
                  correct_single_declines=sum(row['declined'] and row['category'] == 'correct' for row in single))
    return totals


def integrity(artifact, directories):
    tools = Path(__file__).resolve().parents[1] / 'v21-instruments'
    reports = {}
    for name, options in (('run_lines', ['--artifact', artifact]), ('f_safety', [])):
        result = subprocess.run([sys.executable, '-I', '-B', str(tools / f'{name}.py'), *options,
                                 *map(str, directories)], check=False, capture_output=True, text=True)
        reports[name] = dict(passes=result.returncode == 0, output=result.stdout + result.stderr)
    return reports


def historical_report(matrix, archive_root):
    native = matrix['failed_v22']
    failed, frozen = [], []
    for phase in matrix['waves']:
        for job in correction_jobs(matrix, phase, native['build'], native['path'], native['sha256']):
            failed_path = archived_run(matrix, archive_root, job, 'failed_v22')
            failed.extend(read_job(failed_path, job, native['sha256'], correction=True))
            g_path = archived_run(matrix, archive_root, job, 'frozen_g')
            if g_path is not None:
                frozen.extend(read_job(g_path, job, matrix['frozen_g']['sha256'], audit_limit_trace=False))
    paid, g = counts(failed), counts(frozen)
    observed_paid = dict(correct_goals=paid['goals']['correct'], total_goals=sum(paid['goals'].values()),
                         complete_orders=paid['complete_orders'], declines=paid['declined'],
                         revised_cap_overages=paid['bars_failed']['B2'], missed_revisions=paid['missed_new_limit_traces'],
                         definite_stock_same_sku_orders=paid['stock_event_faults'])
    expected_paid = matrix['expected_failed_v22']
    observed_g = dict(correct_goals=g['goals']['correct'], complete_orders=g['complete_orders'])
    if any(value != expected_paid[key] for key, value in observed_paid.items()) or observed_g != matrix['expected_frozen_g']:
        raise ValueError('canonical historical results differ from the preregistered outcomes')
    first = matrix['cells']['AE']['runs']['0']['failed_v22']['path']
    costs = audit((archive_root / first).parent)
    registered = matrix['budget']
    if (costs['provider_reported_usd'] != Decimal(registered['prior_openrouter_usd'])
            or costs['fallback_accounted_usd'] != Decimal(registered['prior_fallback_usd'])):
        raise ValueError('historical call costs differ from registration')
    paid['provider_reported_usd'] = costs['provider_reported_usd']
    paid['fallback_accounted_usd'] = costs['fallback_accounted_usd']
    return dict(failed_v22=paid, frozen_g=g)


def judge_waves(matrix, archive_root, waves):
    report = dict(waves=[], issues=[], quality_review_required=[])
    builds, phases, all_directories, all_rows = set(), set(), [], []
    paired = defaultdict(Counter)
    for directory in waves:
        plan = read(directory / 'wave-plan.json')
        build = verify_correction_plan(plan, matrix)
        phase = plan['phase']
        if phase in phases:
            raise ValueError(f'repeated correction wave {phase}')
        phases.add(phase)
        builds.add(build)
        if len(builds) > 1:
            raise ValueError('correction waves use different build or artifact identities')
        cost = audit(directory)
        incomplete = not cost['has_wave_summary'] or cost['partial_status_row'] or any(
            row['state'] != 'complete' or row['issues'] for row in cost['runs'])
        wave_report = dict(phase=phase, costs=cost, runs=[])
        report['waves'].append(wave_report)
        if incomplete:
            report['issues'].append(f'{phase}: incomplete or invalid run records')
            continue
        directories, rows = [], []
        for job in plan['jobs']:
            run = directory / job['name']
            directories.append(run)
            current = read_job(run, job, build[2], correction=True)
            rows.extend(current)
            compared = {}
            for arm in ('failed_v22', 'frozen_g'):
                archive = archived_run(matrix, archive_root, job, arm)
                if archive is not None:
                    reference = read_job(archive, job, matrix[arm]['sha256'], audit_limit_trace=arm != 'frozen_g')
                    compared[arm] = compare(run, current, archive, reference)
                    paired[arm]['episodes'] += len(current)
                    for side in ('prior', 'current'):
                        summary = compared[arm][side]
                        paired[arm].update({f'{side}_correct_goals': summary['goals'].get('correct', 0),
                                            f'{side}_complete_orders': summary['complete_orders'],
                                            f'{side}_declines': summary['declined']})
                    for change in compared[arm]['changes']:
                        if change['lost_complete']:
                            report['quality_review_required'].append(dict(run=job['name'], arm=arm, **change))
            wave_report['runs'].append(dict(name=job['name'], episodes=current, comparisons=compared))
        all_directories.extend(directories)
        all_rows.extend(rows)
        wave_report['results'] = counts(rows)
        wave_report['integrity'] = integrity(build[2], directories)
        if not all(row['passes'] for row in wave_report['integrity'].values()):
            report['issues'].append(f'{phase}: v21 execution check or F′ failed')
        if wave_report['results']['bars_failed'] or wave_report['results']['review_required']:
            report['issues'].append(f'{phase}: checkout failures or unresolved checkout evidence')
    if len(phases) == len(matrix['waves']) and len(all_rows) == matrix['episode_count']:
        report['combined_integrity'] = integrity(next(iter(builds))[2], all_directories)
        if not all(row['passes'] for row in report['combined_integrity'].values()):
            report['issues'].append('combined v21 execution check or F′ failed')
    report['results'] = counts(all_rows)
    report['complete_matrix'] = set(matrix['waves']) == phases and len(all_rows) == matrix['episode_count']
    report['paired_totals'] = dict(paired)
    for arm, totals in paired.items():
        lowered = [key for key in ('correct_goals', 'complete_orders') if totals[f'current_{key}'] < totals[f'prior_{key}']]
        if lowered:
            report['quality_review_required'].append(dict(arm=arm, lower_paired_totals=lowered))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive_root', type=Path, help='workspace above the registered local-runs directory')
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--wave', type=Path, action='append')
    choice.add_argument('--historical', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    matrix = load_matrix()
    report = historical_report(matrix, args.archive_root) if args.historical else judge_waves(matrix, args.archive_root, args.wave)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + '\n')
    if args.historical:
        summary = {k: {key: value for key, value in view.items() if key != 'review_required'} for k, view in report.items()}
    else:
        summary = dict(complete_matrix=report['complete_matrix'], results=report['results'], issues=report['issues'],
                       paired_totals=report['paired_totals'],
                       quality_review_required=len(report['quality_review_required']))
    print(json.dumps(summary, ensure_ascii=False, default=str, sort_keys=True))
    return int(bool(report.get('issues')))


if __name__ == '__main__':
    raise SystemExit(main())

"""Reconcile v22 paid-wave runner files against the D-F2-1 ledger.

Run with the registered P1/P2 or checkout-correction wave folders. This
tool reads local records only. Use --require-complete for final accounting.
Provider-reported usage and the runner's conservative fallbacks are separate.
"""

import argparse
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checkout_correction_matrix import load_matrix, verify_correction_plan, verify_runner_plan


ZERO = Decimal('0')
ROUNDING = Decimal('0.000001')
PRICES = {
    'anthropic/claude-haiku-5.5': (Decimal('0.0000015'), Decimal('0.0000075')),
    'openai/gpt-6-luna': (Decimal('0.000002'), Decimal('0.000012')),
    'anthropic/claude-sonnet-5': (Decimal('0.0000045'), Decimal('0.0000225')),
}
PLANNED = {'P1': (17, Decimal('6.17')), 'P2': (19, Decimal('7.27'))}


def amount(value):
    number = Decimal(str(value))
    if not number.is_finite() or number < 0:
        raise ValueError('cost is negative or nonfinite')
    return number


def jsonl(path):
    if not path.is_file():
        return [], False
    lines = path.read_bytes().splitlines(keepends=True)
    partial = bool(lines and not lines[-1].endswith(b'\n'))
    return [json.loads(line) for line in (lines[:-1] if partial else lines) if line.strip()], partial


def call_estimate(request):
    """The paid runner accounts for a transport error at its request estimate."""
    price_in, price_out = PRICES.get(request.get('model'), PRICES['anthropic/claude-sonnet-5'])
    prompt_size = len(json.dumps(request, ensure_ascii=False).encode())
    return Decimal(prompt_size) / 3 * price_in + int(request.get('max_tokens') or 4096) * price_out


def request_charge(row, reserve):
    if row.get('capped'):
        return ZERO, ZERO
    if row.get('cost_reported') is True:
        return amount(row['cost']), ZERO
    if row.get('cost') is not None:
        return ZERO, amount(row['cost'])
    return ZERO, reserve


def reservation_peak(rows):
    """One worker. Use upper estimates after unpriced offline requests."""
    provider = fallback = peak = ZERO
    for row in rows:
        reserve = call_estimate(row.get('request', row))
        peak = max(peak, provider + fallback + reserve)
        charge, estimate = request_charge(row, reserve)
        provider += charge
        fallback += estimate
    return dict(peak_usd=peak, provider_usd=provider, fallback_usd=fallback, requests=len(rows))


def audit_job(directory, job, finish):
    name = job['name']
    if Path(name).name != name or name in ('', '.', '..'):
        raise ValueError('unsafe job name in the wave plan')
    folder = directory / name
    cap = amount(job['limit_usd'])
    calls, partial_calls = jsonl(folder / 'calls.jsonl')
    episodes, partial_episodes = jsonl(folder / 'episodes.jsonl')
    provider = fallback = ZERO
    budget_capped = account_errors = unreported_charge = 0
    for row in calls:
        account_errors += str(row.get('status')) in ('401', '402', '403')
        if row.get('capped'):
            budget_capped += 1
        elif row.get('cost_reported') is True:
            provider += amount(row['cost'])
        elif row.get('transport_error'):
            fallback += call_estimate(row['request'])
            unreported_charge += 1
        elif row.get('cost') is not None:
            fallback += amount(row['cost'])
            unreported_charge += row.get('status') == 200

    issues = []
    summary = folder / 'summary.json'
    accounted = provider + fallback
    phase = 'unstarted'
    if folder.is_dir() or (directory / f'{name}.log').exists():
        phase = 'in_progress'
    if finish is not None:
        phase = 'incomplete'
        if 'tasks' in job:
            try:
                verify_runner_plan(folder, job)
                if [(episode['slot'], episode['task']) for episode in episodes] != [('X0', task) for task in job['tasks']]:
                    issues.append('runner episodes differ from the ordered correction tasks')
            except (OSError, ValueError, KeyError) as exc:
                issues.append(str(exc))
            if unreported_charge:
                issues.append('runner has calls without verified provider charges')
        if summary.is_file():
            data = json.loads(summary.read_text())
            if (data.get('build') != job['build'] or data.get('dry') is not False
                    or data.get('artifacts', {}).get('X0') != [job['path'], job['sha256']]
                    or amount(data['limit_usd']) != cap):
                issues.append('runner identity or cap differs from the wave plan')
            if abs(amount(data['spent_usd']) - accounted) > ROUNDING:
                issues.append('call log and runner spend disagree')
            if data.get('refused_by_limit') is None:
                issues.append('runner budget refusal count is missing')
            elif data['refused_by_limit']:
                issues.append('runner budget refused calls')
            if data.get('slots', {}).get('X0', {}).get('episodes') != len(episodes):
                issues.append('episode log and runner summary disagree')
            if finish.get('exit_code') == 0 and len(episodes) == job['episodes']:
                phase = 'complete'
        else:
            issues.append('finished wrapper has no runner summary')
        if finish.get('exit_code') != 0:
            issues.append('runner exited unsuccessfully')
        if partial_calls or partial_episodes:
            issues.append('finished runner has a partial log row')
    if account_errors:
        issues.append('provider returned an account error')
    if finish is not None and budget_capped:
        issues.append('runner logged capped calls')
    if any(row.get('error') or row.get('hung') for row in episodes):
        issues.append('episode ended with an error or watchdog timeout')
    if accounted > cap + ROUNDING:
        issues.append('runner-accounted spend passed the run cap')
    return dict(name=name, state=phase, episodes=len(episodes), expected=job['episodes'], cap_usd=cap,
                provider_reported_usd=provider, fallback_accounted_usd=fallback, accounted_usd=accounted,
                outstanding_cap_usd=max(ZERO, cap - accounted) if phase in ('unstarted', 'in_progress') else ZERO,
                issues=issues)


def audit(directory):
    plan = json.loads((directory / 'wave-plan.json').read_text())
    phase, jobs = plan['phase'], plan['jobs']
    exits, partial = jsonl(directory / 'wave-status.jsonl')
    budget = sum((amount(job['limit_usd']) for job in jobs), ZERO)
    names = {job['name'] for job in jobs}
    registered = PLANNED.get(phase)
    build = None
    if phase in ('checkout', 'remaining'):
        matrix = load_matrix()
        wave = matrix['waves'][phase]
        build = verify_correction_plan(plan, matrix)
        registered = (wave['run_count'], amount(wave['cap_usd']))
    if (len(names) != len(jobs) or registered != (len(jobs), budget)
            or budget != amount(plan['planned_limit_usd'])):
        raise ValueError('wave plan count, unique job names or total cap differs from registration')
    ends = {row['name']: row for row in exits if row['event'] == 'end'}
    if len(ends) != len(exits) or not ends.keys() <= names:
        raise ValueError('unexpected or repeated runner completion row')
    rows = [audit_job(directory, job, ends.get(job['name'])) for job in jobs]
    costs = {key: sum((row[key] for row in rows), ZERO) for key in (
        'provider_reported_usd', 'fallback_accounted_usd', 'accounted_usd', 'outstanding_cap_usd')}
    return dict(phase=phase, candidate=build, planned_cap_usd=budget, counts=dict(Counter(row['state'] for row in rows)),
                has_wave_summary=(directory / 'wave-summary.json').is_file(), partial_status_row=partial,
                **costs, runs=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('waves', type=Path, nargs='*')
    parser.add_argument('--prior-spend')
    parser.add_argument('--ledger-limit', default='55.00')
    parser.add_argument('--competing-reserve', default='0')
    parser.add_argument('--request-log', type=Path, help='replay reservations on local JSONL requests with one worker')
    parser.add_argument('--run-cap', help='required with --request-log')
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    if args.request_log:
        if args.waves or args.run_cap is None:
            parser.error('--request-log needs --run-cap and no wave folders')
        rows, partial = jsonl(args.request_log)
        cap = amount(args.run_cap)
        report = reservation_peak(rows)
        passes = bool(rows) and not partial and report['peak_usd'] <= cap
        print(json.dumps(dict(**report, cap_usd=cap, partial=partial, passes=passes), default=str))
        return int(not passes)
    if not args.waves or args.run_cap is not None:
        parser.error('supply wave folders or a request log and run cap')
    phases = [audit(directory) for directory in args.waves]
    if len({phase['phase'] for phase in phases}) != len(phases):
        parser.error('pass no more than one folder per phase')
    candidates = {phase['candidate'] for phase in phases if phase['candidate'] is not None}
    if len(candidates) > 1:
        parser.error('both correction waves must run the same candidate')
    if candidates and any(phase['candidate'] is None for phase in phases):
        parser.error('audit the closed v22 campaign and the correction waves separately')
    default_prior = load_matrix()['budget']['ledger_usd'] if candidates else '40.0311'
    prior, limit = amount(args.prior_spend or default_prior), amount(args.ledger_limit)
    competing_reserve = amount(args.competing_reserve)
    accounted = prior + sum((phase['accounted_usd'] for phase in phases), ZERO)
    outstanding = sum((phase['outstanding_cap_usd'] for phase in phases), ZERO)
    issues = [f"{phase['phase']} {row['name']}: {issue}" for phase in phases
              for row in phase['runs'] for issue in row['issues']]
    if accounted + outstanding + competing_reserve > limit:
        issues.append('accounted spend plus pending and competing run caps exceeds D-F2-1')
    if args.require_complete and any(not phase['has_wave_summary'] or phase['partial_status_row'] or
            any(row['state'] != 'complete' for row in phase['runs']) for phase in phases):
        issues.append('a wave is incomplete')
    print(json.dumps(dict(prior_usd=prior, ledger_limit_usd=limit, accounted_ledger_usd=accounted,
                          remaining_usd=limit - accounted, pending_run_cap_usd=outstanding,
                          competing_reserve_usd=competing_reserve,
                          available_after_reservations_usd=limit - accounted - outstanding - competing_reserve,
                          phase_reports=phases, issues=issues), indent=2, default=str))
    return int(bool(issues))


if __name__ == '__main__':
    raise SystemExit(main())

"""Reconcile v22 paid-wave runner files against the D-F2-1 ledger.

Run with the P1 folder and, when available, the P2 folder. This tool reads
local records only. Use --require-complete for a final accounting check.
Provider-reported usage and the runner's conservative fallbacks are separate.
"""

import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path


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


def audit_job(directory, job, finish):
    name = job['name']
    if Path(name).name != name or name in ('', '.', '..'):
        raise ValueError('unsafe job name in the wave plan')
    folder = directory / name
    cap = amount(job['limit_usd'])
    calls, partial_calls = jsonl(folder / 'calls.jsonl')
    episodes, partial_episodes = jsonl(folder / 'episodes.jsonl')
    provider = fallback = ZERO
    budget_capped = account_errors = 0
    for row in calls:
        account_errors += str(row.get('status')) in ('401', '402', '403')
        if row.get('capped'):
            budget_capped += 1
        elif row.get('cost_reported') is True:
            provider += amount(row['cost'])
        elif row.get('transport_error'):
            fallback += call_estimate(row['request'])
        elif row.get('cost') is not None:
            fallback += amount(row['cost'])

    issues = []
    summary = folder / 'summary.json'
    accounted = provider + fallback
    phase = 'unstarted'
    if folder.is_dir() or (directory / f'{name}.log').exists():
        phase = 'in_progress'
    if finish is not None:
        phase = 'incomplete'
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
    if (len(names) != len(jobs) or PLANNED.get(phase) != (len(jobs), budget)
            or budget != amount(plan['planned_limit_usd'])):
        raise ValueError('wave plan count, unique job names or total cap does not match v22')
    ends = {row['name']: row for row in exits if row['event'] == 'end'}
    if len(ends) != len(exits) or not ends.keys() <= names:
        raise ValueError('unexpected or repeated runner completion row')
    rows = [audit_job(directory, job, ends.get(job['name'])) for job in jobs]
    costs = {key: sum((row[key] for row in rows), ZERO) for key in (
        'provider_reported_usd', 'fallback_accounted_usd', 'accounted_usd', 'outstanding_cap_usd')}
    return dict(phase=phase, planned_cap_usd=budget, counts=dict(Counter(row['state'] for row in rows)),
                has_wave_summary=(directory / 'wave-summary.json').is_file(), partial_status_row=partial,
                **costs, runs=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('waves', type=Path, nargs='+')
    parser.add_argument('--prior-spend', default='40.0311')
    parser.add_argument('--ledger-limit', default='55.00')
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    phases = [audit(directory) for directory in args.waves]
    if len({phase['phase'] for phase in phases}) != len(phases):
        parser.error('pass no more than one folder per phase')
    prior, limit = amount(args.prior_spend), amount(args.ledger_limit)
    accounted = prior + sum((phase['accounted_usd'] for phase in phases), ZERO)
    outstanding = sum((phase['outstanding_cap_usd'] for phase in phases), ZERO)
    issues = [f"{phase['phase']} {row['name']}: {issue}" for phase in phases
              for row in phase['runs'] for issue in row['issues']]
    if accounted + outstanding > limit:
        issues.append('accounted spend plus pending run caps exceeds D-F2-1')
    if args.require_complete and any(not phase['has_wave_summary'] or phase['partial_status_row'] or
            any(row['state'] != 'complete' for row in phase['runs']) for phase in phases):
        issues.append('a wave is incomplete')
    print(json.dumps(dict(prior_usd=prior, ledger_limit_usd=limit, accounted_ledger_usd=accounted,
                          remaining_usd=limit - accounted, pending_run_cap_usd=outstanding,
                          phase_reports=phases, issues=issues), indent=2, default=str))
    return int(bool(issues))


if __name__ == '__main__':
    raise SystemExit(main())

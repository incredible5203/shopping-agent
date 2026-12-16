"""Run the approved v22 paid matrix on committed, hashed inputs."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / 'notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py'
BASELINE = ('8a9f2a9b84e980394b1c07aaea7b01c66a7b7cf0', 'forks/fork_2/agent_v21.py',
            '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08')
Q_PATH = 'forks/fork_2/analysis/v22-plan/arms/q-trial.py'
Q_SHA = 'dfe73fd0ec8ffce3de2fc5e6e96f992d38a85f5929045771cd51ccce08b7a031'
VARIANTS = {
    'K6': 'race48_contract,subject_shopper',
    'KP6': 'race48_contract,subject_shopper,list_names,pacing_half,not_followed,tied_budgets,ask_rule',
    'KL6': 'race48_contract,subject_shopper,no_pacing,not_followed,tied_budgets,ask_rule',
    'KE6': 'race48_contract,subject_shopper,checkout_events',
    'AE': 'subject_shopper,checkout_events',
    'smoke-single': 'subject_shopper',
    'smoke-basket': 'subject_shopper',
}
EPISODES = {'K6': 4, 'KP6': 4, 'KL6': 4, 'KE6': 4, 'AE': 30, 'smoke-single': 30, 'smoke-basket': 6}


def now():
    return datetime.now(timezone.utc).isoformat()


def matrix(args):
    runs = []

    def add(arm, build, cell, seed, limit):
        commit, path, digest = build
        runs.append(dict(name=f'{cell}-{arm}-s{seed}', arm=arm, build=commit, path=path, sha256=digest,
                         cell=cell, seed=seed, limit_usd=limit, episodes=EPISODES[cell], variants=VARIANTS[cell]))

    if args.phase == 'P1':
        for cell in ('KP6', 'KL6'):
            for seed in range(4):
                add('v21', BASELINE, cell, seed, '0.32')
                add('q', (args.q_build, Q_PATH, Q_SHA), cell, seed, '0.32')
        add('v21', BASELINE, 'AE', 0, '1.05')
    else:
        artifact = (args.candidate_build, args.candidate_path, args.candidate_sha)
        add('v22', artifact, 'AE', 0, '1.05')
        add('v22', artifact, 'smoke-single', 0, '0.80')
        add('v22', artifact, 'smoke-basket', 0, '0.30')
        for cell in ('K6', 'KL6', 'KP6', 'KE6'):
            for seed in range(4):
                add('v22', artifact, cell, seed, '0.32')
    return runs


def verify_inputs(runs):
    for build, path, digest in {(r['build'], r['path'], r['sha256']) for r in runs}:
        raw = subprocess.check_output(['git', 'show', f'{build}:{path}'], cwd=ROOT)
        actual = hashlib.sha256(raw).hexdigest()
        if actual != digest or len(raw) >= 900_000:
            raise ValueError(f'wrong artifact identity or size at {build}:{path}')
        compile(raw.decode('utf-8', errors='strict'), path, 'exec')


def read_jsonl(path):
    if not path.is_file():
        return []
    with path.open() as handle:
        return [json.loads(line) for line in handle if line.strip()]


def run_one(job, directory, key_file):
    name = job['name']
    folder = directory / name
    cell = job['cell']
    basket = 6 if cell.endswith('6') else 4 if cell == 'smoke-basket' else 0
    cmd = [sys.executable, '-I', '-B', str(RUNNER), '--out', str(folder), '--slots', 'X0',
           '--build', job['build'], '--path', f"X0={job['path']}", '--artifact', f"X0={job['sha256']}",
           '--key-file', str(key_file), '--limit-usd', job['limit_usd'], '--workers', '1',
           '--per-episode-calls', '160' if basket == 6 else '120']
    if basket:
        cmd += ['--replica-basket', str(basket), '--replica-variants', job['variants']]
    else:
        cmd += ['--store-variants', job['variants']]
    env = os.environ.copy()
    env.pop('REPLICA_PACING_COUNT', None)
    env.pop('REPLICA_MESSAGE_BUDGET', None)
    env['REPLICA_SHOPPER_SEED'] = str(job['seed'])
    print(json.dumps(dict(event='start', name=name, time=now())), flush=True)
    with (directory / f'{name}.log').open('x') as log:
        result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    calls = read_jsonl(folder / 'calls.jsonl')
    episodes = read_jsonl(folder / 'episodes.jsonl')
    summary = folder / 'summary.json'
    info = json.loads(summary.read_text()) if summary.is_file() else {}
    reported = sum((Decimal(str(row.get('cost') or 0)) for row in calls if row.get('cost_reported')), Decimal(0))
    account_errors = sum(str(row.get('status')) in ('401', '402', '403') for row in calls)
    cap_refusals = sum(bool(row.get('capped')) for row in calls)
    unknown_cost = sum(row.get('transport_error') is not None or (row.get('status') == 200 and not row.get('cost_reported'))
                       for row in calls)
    errors = sum(bool(row.get('error') or row.get('hung')) for row in episodes)
    return dict(name=name, time=now(), exit_code=result.returncode, episodes=len(episodes),
                expected=job['episodes'], episode_errors=errors, spend_reported_usd=str(reported),
                summary_spent_usd=info.get('spent_usd'), cap_refusals=cap_refusals, unknown_cost_calls=unknown_cost,
                has_summary=summary.is_file(), account_errors=account_errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('P1', 'P2'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--key-file', type=Path, required=True)
    parser.add_argument('--q-build')
    parser.add_argument('--candidate-build')
    parser.add_argument('--candidate-path', default='forks/fork_2/agent.py')
    parser.add_argument('--candidate-sha')
    parser.add_argument('--parallel-runs', type=int, default=4, choices=range(1, 9))
    args = parser.parse_args()
    if args.phase == 'P1' and not args.q_build:
        parser.error('P1 requires the isolated Q build')
    if args.phase == 'P2' and not (args.candidate_build and args.candidate_sha):
        parser.error('P2 requires an exact candidate commit and hash')
    if not args.key_file.is_file():
        parser.error('the inference key file is unavailable')
    runs = matrix(args)
    verify_inputs(runs)
    total = sum(Decimal(r['limit_usd']) for r in runs)
    assert total == Decimal('6.17' if args.phase == 'P1' else '7.27')
    directory = args.out.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    (directory / 'wave-plan.json').write_text(json.dumps(dict(phase=args.phase, start=now(),
         planned_limit_usd=str(total), parallel_runs=args.parallel_runs, jobs=runs), indent=2) + '\n')
    queued = iter(runs)
    stopped = False
    completed = []
    with ThreadPoolExecutor(max_workers=args.parallel_runs) as pool, (directory / 'wave-status.jsonl').open('x') as log:
        active = {pool.submit(run_one, job, directory, args.key_file): job for _, job in zip(range(args.parallel_runs), queued)}
        while active:
            ended, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in ended:
                job = active.pop(future)
                try:
                    result = future.result()
                except Exception as exc:
                    result = dict(name=job['name'], error=type(exc).__name__)
                completed.append(result)
                if result.get('account_errors') or not result.get('has_summary'):
                    stopped = True
                row = json.dumps(dict(event='end', **result), sort_keys=True)
                print(row, file=log, flush=True)
                print(row, flush=True)
            if not stopped:
                for _, job in zip(range(args.parallel_runs - len(active)), queued):
                    active[pool.submit(run_one, job, directory, args.key_file)] = job
    planned = {r['name'] for r in runs}
    unstarted = sorted(planned - {r['name'] for r in completed})
    totals = dict(phase=args.phase, end=now(), runs_finished=len(completed), runs_planned=len(runs),
                  unstarted=unstarted, spend_reported_usd=str(sum(Decimal(r.get('spend_reported_usd', '0')) for r in completed)),
                  incomplete_or_error=sorted(r['name'] for r in completed if r.get('exit_code') != 0
                      or r.get('episodes') != r.get('expected') or r.get('episode_errors') or r.get('account_errors')
                      or r.get('cap_refusals')))
    (directory / 'wave-summary.json').write_text(json.dumps(totals, indent=2) + '\n')
    print(json.dumps(dict(event='wave_summary', **totals)), flush=True)
    return int(bool(unstarted or totals['incomplete_or_error']))


if __name__ == '__main__':
    raise SystemExit(main())

"""Registered checkout-correction jobs and archived comparison identities."""

import argparse
import hashlib
import json
import subprocess
from decimal import Decimal
from pathlib import Path


MATRIX = Path(__file__).with_name('checkout-correction-matrix.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_matrix():
    with MATRIX.open() as source:
        return json.load(source)


def correction_jobs(matrix, phase, build, path, digest):
    registered = matrix['waves'][phase]
    jobs = []
    for cell, seeds in registered['cells'].items():
        details = matrix['cells'][cell]
        tasks = matrix['task_sets'][details['task_set']]
        for seed in seeds:
            jobs.append(dict(name=f'{cell}-v22-corrected-s{seed}', arm='v22-corrected', build=build,
                             path=path, sha256=digest, cell=cell, seed=seed, limit_usd=details['cap_usd'],
                             episodes=len(tasks), variants=details['variants'], workers=matrix['worker_count'],
                             episode_call_cap=details['episode_call_cap'], tasks=tasks))
    if (len(jobs) != registered['run_count'] or sum(j['episodes'] for j in jobs) != registered['episode_count']
            or sum(Decimal(j['limit_usd']) for j in jobs) != Decimal(registered['cap_usd'])):
        raise ValueError(f'{phase}: registered job count, episode count or cap is inconsistent')
    return jobs


def verify_correction_plan(plan, matrix):
    builds = {(j['build'], j['path'], j['sha256']) for j in plan['jobs']}
    if len(builds) != 1:
        raise ValueError('correction wave must identify one build and artifact')
    build = builds.pop()
    if build[2] in {matrix[arm]['sha256'] for arm in ('failed_v22', 'frozen_g')}:
        raise ValueError('the prior artifacts are archived comparisons')
    registered = correction_jobs(matrix, plan['phase'], *build)
    if plan['jobs'] != registered or plan.get('matrix_sha256') != sha(MATRIX):
        raise ValueError('correction wave plan does not match the registered matrix')
    return build


def correction_plan(matrix, phase, build, path, digest):
    plan = dict(phase=phase, planned_limit_usd=matrix['waves'][phase]['cap_usd'], matrix_sha256=sha(MATRIX),
                jobs=correction_jobs(matrix, phase, build, path, digest))
    verify_correction_plan(plan, matrix)
    return plan


def verify_candidate(build, path, digest):
    root = MATRIX.resolve().parents[4]
    raw = subprocess.check_output(['git', 'show', f'{build}:{path}'], cwd=root)
    if hashlib.sha256(raw).hexdigest() != digest or len(raw) >= 900_000:
        raise ValueError('candidate artifact hash or size differs from registration')
    compile(raw.decode('utf-8', errors='strict'), path, 'exec')


def verify_runner_plan(directory, job):
    runner_plan = json.loads((directory / 'plan.json').read_text())
    if (runner_plan.get('build') != job['build'] or runner_plan.get('dry') is not False
            or runner_plan.get('artifacts') != {'X0': [job['path'], job['sha256']]}
            or Decimal(str(runner_plan['limit_usd'])) != Decimal(job['limit_usd'])
            or runner_plan.get('workers') != job['workers']
            or runner_plan.get('per_episode_calls') != job['episode_call_cap']
            or runner_plan.get('jobs') != [['X0', task] for task in job['tasks']]):
        raise ValueError(f'{directory}: recorded input differs from the correction wave plan')


def archive_fingerprint(directory):
    files = [directory / name for name in ('plan.json', 'summary.json', 'calls.jsonl', 'episodes.jsonl')]
    for subdirectory in ('events', 'worlds'):
        files.extend((directory / subdirectory).glob('*.json'))
    fingerprint = hashlib.sha256()
    for path in sorted(files):
        fingerprint.update(f'{path.relative_to(directory).as_posix()}\t{sha(path)}\n'.encode('utf-8'))
    return fingerprint.hexdigest()


def archived_run(matrix, archive_root, job, arm):
    details = matrix['cells'][job['cell']]
    identity = details['runs'][str(job['seed'])].get(arm)
    if identity is None:
        return None
    directory = archive_root / identity['path']
    if archive_fingerprint(directory) != identity['sha256']:
        raise ValueError(f'{directory}: archived recording fingerprint differs')
    plan = json.loads((directory / 'plan.json').read_text())
    expected_artifact = matrix[arm]
    artifact_path = (expected_artifact['artifact_paths_by_build'][identity['build']] if arm == 'frozen_g'
                     else expected_artifact['path'])
    if (plan.get('build') != identity['build'] or plan.get('dry') is not False
            or plan.get('artifacts') != {'X0': [artifact_path, expected_artifact['sha256']]}
            or plan.get('jobs') != [['X0', task] for task in job['tasks']]
            or plan.get('workers') != job['workers'] or plan.get('per_episode_calls') != job['episode_call_cap']):
        raise ValueError(f'{directory}: archive identity or task order differs')
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive_root', nargs='?', type=Path, help='workspace above the registered local-runs directory')
    parser.add_argument('--plan', choices=('checkout', 'remaining'), help='print an offline wave plan')
    parser.add_argument('--candidate', nargs=3, metavar=('BUILD', 'PATH', 'SHA256'))
    args = parser.parse_args()
    matrix = load_matrix()
    if args.plan:
        if args.archive_root or not args.candidate:
            parser.error('--plan needs --candidate BUILD PATH SHA256 and no archive root')
        plan = correction_plan(matrix, args.plan, *args.candidate)
        verify_candidate(*args.candidate)
        print(json.dumps(plan, indent=2))
        return
    if args.candidate or not args.archive_root:
        parser.error('specify an archive root or use --plan and --candidate')
    model = matrix['failed_v22']
    counts = dict(failed_v22=0, frozen_g=0, failed_v22_episodes=0, frozen_g_episodes=0)
    for phase in matrix['waves']:
        for job in correction_jobs(matrix, phase, model['build'], model['path'], model['sha256']):
            for arm in ('failed_v22', 'frozen_g'):
                if archived_run(matrix, args.archive_root, job, arm) is not None:
                    counts[arm] += 1
                    counts[f'{arm}_episodes'] += job['episodes']
    if (counts['failed_v22'], counts['failed_v22_episodes'], counts['frozen_g_episodes']) != (
            matrix['run_count'], matrix['episode_count'], matrix['paired_g_episode_count']):
        raise ValueError('archive coverage differs from the registered matrix')
    print(json.dumps(counts, sort_keys=True))


if __name__ == '__main__':
    main()

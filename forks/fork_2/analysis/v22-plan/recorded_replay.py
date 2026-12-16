"""Replay v21 F or G and both paid v22 recordings up to a changed model request.

Run with Python in isolated mode. Pass each recorded run directory with --run.
Only episodes whose native source reproduces the recording enter a comparison.
All output is JSONL on stdout. The tool uses no provider or store connection.
"""

import argparse
import copy
import hashlib
import json
import os
import re
import runpy
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_paid_wave import call_estimate, reservation_peak


FORK = Path(__file__).resolve().parents[2]
ROOT = FORK.parents[1]
F_SHA = 'a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b'
G_SHA = '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'
FAILED_V22_SHA = '485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0'
FAILED_V22_BUILD = '5d2577ce5ebd64e27c69894db2d6373f5d6a6d8f'
FAILED_V22_PATH = 'forks/fork_2/agent.py'
CORRECTED_V22_SHA = '14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'
CORRECTED_V22_BUILD = 'dd58245f9b2c64b7d0f6b6294d4cd23176d07a40'
ARMS = {F_SHA: 'F', G_SHA: 'G', FAILED_V22_SHA: 'failed-v22', CORRECTED_V22_SHA: 'corrected-v22'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def emit(**row):
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


def first_difference(left, right):
    for index, (first, second) in enumerate(zip(left, right), 1):
        if first != second:
            return index, first, second
    index = min(len(left), len(right))
    if len(left) != len(right):
        return index + 1, (left[index] if index < len(left) else None), (right[index] if index < len(right) else None)
    return None


def first_action_difference(left, right):
    difference = first_difference(left, right)
    if difference is None:
        return None
    index, before, after = difference
    return {'at': index, 'before': before, 'after': after}


def load_run(directory, load_calls):
    files = {name: directory / name for name in ('plan.json', 'summary.json', 'calls.jsonl', 'episodes.jsonl')}
    hashes = {path: sha(path) for path in files.values()}
    plan = json.loads(files['plan.json'].read_text())
    summary = json.loads(files['summary.json'].read_text())
    if (plan['artifacts'] != summary['artifacts'] or plan['build'] != summary['build']
            or plan['dry'] or summary['dry']):
        raise ValueError(f'{directory}: plan and summary do not identify a recorded run')
    artifact_path, digest = summary['artifacts']['X0']
    native = ARMS.get(digest)
    if native is None:
        raise ValueError(f'{directory}: unsupported recording artifact {digest}')
    if native == 'failed-v22' and (summary['build'], artifact_path) != (FAILED_V22_BUILD, FAILED_V22_PATH):
        raise ValueError(f'{directory}: wrong failed-v22 build or artifact path')
    if native == 'corrected-v22' and (summary['build'], artifact_path) != (CORRECTED_V22_BUILD, FAILED_V22_PATH):
        raise ValueError(f'{directory}: wrong corrected-v22 build or artifact path')
    episodes = [json.loads(line) for line in files['episodes.jsonl'].read_text().splitlines()]
    tasks = [row['task'] for row in episodes]
    if len(set(tasks)) != len(tasks) or any(row['slot'] != 'X0' for row in episodes):
        raise ValueError(f'{directory}: duplicate or unsupported episode rows')
    if not {tuple(pair) for pair in plan['jobs']}.issuperset(('X0', task) for task in tasks):
        raise ValueError(f'{directory}: episode rows disagree with the run plan')
    calls = load_calls(files['calls.jsonl'])
    return native, episodes, calls, hashes, summary


def configure_world(helper, disk_world):
    variants = tuple(disk_world['variants'])
    world_keys = ('variants', 'contract_style', 'max_steps', 'message_limit', 'page_size')

    def checked(world):
        actual = {key: getattr(world, key) for key in world_keys}
        actual['variants'] = list(actual['variants'])
        expected = {key: disk_world[key] for key in world_keys}
        if actual != expected:
            raise ValueError(f"{disk_world['task']}: replica configuration differs: {actual!r}")
        return world

    br = helper['br']
    rw = helper['rw']
    shared = helper['run'].__globals__
    shared['br'] = SimpleNamespace(stub_proxy_client=br.stub_proxy_client, replay=br.replay,
                                    ReplicaBasket=lambda tasks, **_: checked(br.ReplicaBasket(tasks, variants=variants)))
    shared['rw'] = SimpleNamespace(judge=rw.judge,
                                    ReplicaWorld=lambda task, **_: checked(rw.ReplicaWorld(task, variants=variants)))


def replay_run(args, directory, helper, source_hashes):
    native, episodes, calls, hashes, summary = load_run(directory, helper['br'].replay.load_calls)
    if native not in source_hashes:
        raise ValueError(f'{directory}: supply the source path for stage {native}')
    match = re.search(r'-s(\d+)$', directory.name)
    if match is None and args.seed is None:
        raise ValueError(f'{directory}: run directory must end in -s<seed> or use --seed')
    seed = args.seed if args.seed is not None else int(match.group(1))
    if match and seed != int(match.group(1)):
        raise ValueError(f'{directory}: explicit seed disagrees with the run directory')
    os.environ['REPLICA_SHOPPER_SEED'] = str(seed)
    emit(kind='recording', directory=str(directory), seed=seed, native=native, build=summary['build'],
         case_count=len(episodes), log_sha256={path.name: digest for path, digest in hashes.items()})

    targets = [] if args.native_only else [arm for arm in args.arm if arm != native]
    counts = Counter()
    chosen = sorted((row for row in episodes if not args.task or row['task'] in args.task), key=lambda row: row['task'])
    if not chosen:
        raise ValueError(f'{directory}: no matching episode')
    for expected in chosen[:args.limit]:
        task = expected['task']
        if not re.fullmatch(r'[A-Za-z0-9_+\-]+', task):
            raise ValueError(f'{directory}: unsupported task identifier')
        context = {'directory': str(directory), 'task': task, 'native': native, 'seed': seed}
        rows = calls.get(task, [])
        if (expected.get('hung') or expected.get('error') or not rows
                or any(row.get('status') is None or not isinstance(row.get('request'), dict) for row in rows)
                or any(str(row.get('status')) == '200' and not isinstance(row.get('response'), dict) for row in rows)
                or not sum(row.get('elapsed') or 0 for row in rows)):
            counts['truncated'] += 1
            emit(kind='truncated', saved_model_calls=len(rows), **context)
            continue

        world_path = directory / 'worlds' / f'X0-{task}.json'
        if not world_path.is_file():
            counts['missing_native'] += 1
            emit(kind='missing_native', reason='missing world recording', **context)
            continue
        hashes[world_path] = sha(world_path)
        disk_world = json.loads(world_path.read_text())
        context['world_sha256'] = hashes[world_path]
        if disk_world['task'] != task or disk_world.get('harness_errors'):
            counts['missing_native'] += 1
            emit(kind='missing_native', reason='unusable world recording', **context)
            continue

        configure_world(helper, disk_world)
        try:
            native_result, native_calls = helper['run'](native, copy.deepcopy(rows), expected)
        except Exception as exc:
            counts['native_error'] += 1
            emit(kind='native_error', error=type(exc).__name__, detail=str(exc)[:300], **context)
            continue
        action_difference = first_action_difference(disk_world['calls'], native_calls)
        if not native_result.get('same') or action_difference is not None:
            counts['native_mismatch'] += 1
            emit(kind='native_mismatch', model_call=native_result.get('first_change'),
                 changed_fields=native_result.get('changed_fields'), first_action_difference=action_difference,
                 matched_model_calls=native_result['matched_calls'], **context)
            continue
        counts['native_equal'] += 1
        emit(kind='native_equal', model_calls=native_result['matched_calls'], actions=len(native_calls), **context)

        for arm in targets:
            try:
                result, candidate_calls = helper['run'](arm, copy.deepcopy(rows), expected,
                                                        capture_next_request=args.reservations)
            except Exception as exc:
                counts[f'{arm}:error'] += 1
                emit(kind='comparison', arm=arm, status='error', error=type(exc).__name__, detail=str(exc)[:300], **context)
                continue
            difference = first_action_difference(native_calls, candidate_calls)
            if result.get('first_change') is not None:
                verdict = 'stopped_on_model_request'
            elif result.get('same') and difference is None:
                verdict = 'equal'
            else:
                verdict = 'different_ending'
            counts[f'{arm}:{verdict}'] += 1
            reservations = {}
            if args.reservations:
                prefix = reservation_peak(rows[:result['matched_calls']])
                pending = call_estimate(result['next_request']) if 'next_request' in result else None
                peak = prefix['peak_usd']
                if pending is not None:
                    peak = max(peak, prefix['provider_usd'] + prefix['fallback_usd'] + pending)
                reservations['episode_reservation'] = dict(
                    matched_requests=prefix['requests'], provider_prefix_usd=str(prefix['provider_usd']),
                    estimated_prefix_usd=str(prefix['fallback_usd']), next_estimate_usd=str(pending) if pending is not None else None,
                    observed_peak_usd=str(peak), complete=verdict != 'stopped_on_model_request')
            emit(kind='comparison', arm=arm, status=verdict, matched_model_calls=result['matched_calls'],
                 model_call=result.get('first_change'), changed_fields=result.get('changed_fields'),
                 at_change=result.get('at_change'), first_action_difference=difference,
                 first_trace_difference=helper['first_trace_difference'](native_result['trace'], result['trace']),
                 native_verdict=native_result.get('verdict'), verdict=result.get('verdict'), **reservations, **context)

    if any(sha(path) != digest for path, digest in hashes.items()):
        raise ValueError(f'{directory}: a recording changed during replay')
    emit(kind='run_summary', directory=str(directory), counts=dict(counts))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, action='append', required=True)
    parser.add_argument('--stage-f', type=Path, help='path to the v21 stage F source')
    parser.add_argument('--stage-g', type=Path, default=FORK / 'agent_v21.py')
    parser.add_argument('--failed-v22', type=Path, help='path to the original paid v22 source')
    parser.add_argument('--corrected-v22', type=Path, help='path to the paid checkout correction source')
    parser.add_argument('--working', type=Path, default=FORK / 'agent.py')
    parser.add_argument('--working-sha256', help='require this exact working source hash')
    parser.add_argument('--reservations', action='store_true',
                        help='estimate one-worker episode reservations through the first changed request')
    arms = parser.add_mutually_exclusive_group()
    arms.add_argument('--native-only', action='store_true')
    arms.add_argument('--arm', choices=(*ARMS.values(), 'working'), action='append')
    parser.add_argument('--task', action='append')
    parser.add_argument('--seed', type=int, help='for a recording folder without a seed suffix')
    parser.add_argument('--limit', type=int, help='maximum selected episodes per run directory')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('--limit must be positive')
    args.arm = list(dict.fromkeys(args.arm or ('G', 'working')))
    args.run = [path.resolve() for path in args.run]
    inputs = {'F': (args.stage_f, F_SHA), 'G': (args.stage_g, G_SHA),
              'failed-v22': (args.failed_v22, FAILED_V22_SHA),
              'corrected-v22': (args.corrected_v22, CORRECTED_V22_SHA)}
    if not args.native_only and 'working' in args.arm:
        inputs['working'] = (args.working, args.working_sha256)
    paths = {arm: path.resolve() for arm, (path, _) in inputs.items() if path is not None}
    sources = {arm: sha(path) for arm, path in paths.items()}
    for arm, digest in sources.items():
        expected = inputs[arm][1]
        if expected is not None and digest != expected:
            parser.error(f'{arm} source hash differs from {expected}')
    if not args.native_only and not set(args.arm).issubset(sources):
        parser.error('each requested arm must have an explicit or default source path')

    os.chdir(ROOT)
    helper = runpy.run_path(str(FORK / 'analysis/v21-build/cross_replay_v21.py'), run_name='strict_replay')
    helper['PATHS'].update(paths)
    emit(kind='sources', sources={arm: {'path': str(paths[arm]), 'sha256': digest} for arm, digest in sources.items()})
    total = Counter()
    for directory in args.run:
        total.update(replay_run(args, directory, helper, sources))
    if any(sha(path) != sources[arm] for arm, path in paths.items()):
        raise ValueError('a source changed during replay')
    emit(kind='summary', counts=dict(total))
    return int(bool(total['native_mismatch'] or total['native_error'] or not total['native_equal']
                    or any(count for key, count in total.items() if key.endswith(':error'))))


if __name__ == '__main__':
    raise SystemExit(main())

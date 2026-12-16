"""Count stored checkout opportunities under the recorded contracts.

Run from private/oro. --immediate also checks the five later jobs and emits
their fingerprints using the inherited archive algorithm. Only recorded store
actions are reconstructed. No candidate, model call or new rollout is used.
"""
from collections import Counter
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, 'forks/fork_2/analysis/v22-plan')
import checkout_correction_matrix as registration
import p2_judge as judge

matrix = registration.load_matrix()
workspace = Path('../..')
latest = Path('local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout')
build = 'dd58245f9b2c64b7d0f6b6294d4cd23176d07a40'
agent = 'forks/fork_2/agent.py'
digest = '14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'


def summarize(arm):
    stats = Counter()
    coverage = Counter()
    jobs = []
    for phase in matrix['waves']:
        if arm == 'immediate' and phase != 'checkout':
            continue
        for job in registration.correction_jobs(matrix, phase, build, agent, digest):
            if arm == 'immediate':
                directory = workspace / latest / job['name']
                registration.verify_runner_plan(directory, job)
                sha = digest
                jobs.append(dict(path=(latest / job['name']).as_posix(), cell=job['cell'],
                                 seed=job['seed'], episodes=job['episodes'],
                                 archive_sha256=registration.archive_fingerprint(directory)))
            else:
                directory = registration.archived_run(matrix, workspace, job, arm)
                if directory is None:
                    continue
                sha = matrix[arm]['sha256']
            _, batch = judge.load_run(directory, sha, job['episodes'])
            stats['runs'] += 1
            for ep in batch:
                assert len(ep['orders']) + len(ep['declines']) <= 1 and not ep['hung'] and not ep['error']
                parts = ep['task'].split('+')
                goals = judge.goal_outcomes(ep, parts, bool(ep['orders']))
                stats.update(episodes=1, goals=len(goals), correct_goals=sum(v == 'correct' for v in goals.values()))
                if ep['declines']:
                    stats['declines'] += 1
                    stats['correct_declines'] += int(ep['verdict']['correct'])
                    continue
                if not ep['orders']:
                    assert arm == 'frozen_g' and ep['verdict']['category'] == 'did_not_finish'
                    stats['unfinished'] += 1
                    continue
                record = judge.read(directory / 'worlds' / f"X0-{ep['task']}.json")
                assert record['orders'] == ep['orders']
                world, _ = judge.world_for(record, parts, job['seed'])
                assert world.canonical_calls == record['canonical_calls']
                assert world.canonical_observations == record['canonical_observations']
                assert len(world.calls) == len(world.canonical_calls)
                style = world.contract_style
                tools = {t['function']['name'] for t in world.tools}
                assert ('trolley_contents' not in tools) == (style in ('A', 'B'))
                end = ep['orders'][0]['step']
                writes = [i for i in range(1, end) if judge.confirmed_write(world, i)]
                assert writes and end == len(world.calls)
                write = writes[-1]
                separate = any(c['name'] == 'trolley_contents' for c in world.canonical_calls[write:end-1])
                shape = style or 'standard'
                if style:
                    quote = world.observations[write - 1]
                    lines, _, total = judge.RW.RACE48_STYLES[style]['cart_keys']
                    while isinstance(quote, dict) and len(quote) == 1 and lines not in quote:
                        quote = next(iter(quote.values()))
                    assert lines in quote and total in quote
                complete = bool(ep['verdict']['correct'])
                stats.update(orders=1, complete=int(complete))
                coverage[f'{shape} orders'] += 1
                if complete:
                    coverage[f'{shape} complete'] += 1
                    coverage['complete without separate read after last write'] += int(not separate)
                    coverage['complete on last allowed step'] += int(end == record['max_steps'])
                    coverage['complete with no separate read tool'] += int('trolley_contents' not in tools)
    expected = {'immediate': (46, 18, 33), 'frozen_g': (78, 18, 182), 'failed_v22': (130, 39, 253)}
    assert (stats['episodes'], stats['complete'], stats['correct_goals']) == expected[arm], stats
    assert stats['unfinished'] == int(arm == 'frozen_g')
    result = dict(recorded=stats, order_exposure=coverage)
    if jobs:
        assert len(jobs) == 5
        result.update(build=build, path=agent, artifact_sha256=digest, jobs=jobs)
    return result


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--immediate', action='store_true')
args = parser.parse_args()
arms = ['failed_v22', 'frozen_g']
if args.immediate:
    arms.append('immediate')
print(json.dumps(dict(matrix_sha256=registration.sha(registration.MATRIX),
                      references={arm: summarize(arm) for arm in arms}), indent=2, sort_keys=True))

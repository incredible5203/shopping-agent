"""Replay the archived v8 KL2 and KL3 calls offline, then try the candidate.

Run from private/oro with assertions enabled.
python3 -I -B forks/fork_3/analysis/v8-repair/replay_kl.py CANDIDATE.py HASH OUTPUT.json

Exit 0 means identical playback, 1 means different or incomplete candidate
playback, and 2 means invalid inputs or an unreproducible reference. This
diagnostic retains the original KL hold, including both local refusals.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


BUILD = Path(__file__).resolve().parents[1] / 'v8-build'
sys.path.insert(0, str(BUILD))
from paid_trace import CappedAttempt, LOCAL_FAILURE, V8, describe, read_cell
from regression_inputs import PLAY, ROOT, TODAY, cell_hash, digest, read
from regression_replay import player


PAID = TODAY / 'f3v8/paid'
REPORT = BUILD / 'out/paid/kl.json'
CELLS = ('KL2', 'KL3')


def verify_inputs():
    assert Path.cwd() == ROOT, 'Run from private/oro'
    assert digest(REPORT) == 'faacb76c0ac47b42fbe2c9e8cd55e814fad3e0922ffcfda59bac85ca5d837c18'
    report = read(REPORT)
    replay = report['replay']
    assert report['sha256'] == replay['sha256'] == V8 and report['phase'] == 'kl'
    assert replay['diagnostic_mode'] and replay['phase_pass_eligible'] is False
    assert replay['local_refusal']['result'] == LOCAL_FAILURE and replay['local_refusal']['elapsed'] == 0
    assert digest(PAID / 'plan.json') == digest(BUILD / 'out/paid/plan.json') == report['plan']
    assert digest(PAID / 'kl-trace.json') == replay['sha256_report']
    plan, trace = read(PAID / 'plan.json'), read(PAID / 'kl-trace.json')
    assert plan['build'] == trace['build'] == report['build']
    assert plan['sha256'] == trace['sha256'] == V8 and plan['seed'] == 0
    for path, expected in plan['harnesses'].items():
        assert digest(Path(path)) == expected, path
    assert digest(PLAY) == replay['player_sha256']
    assert digest(BUILD / 'paid_trace.py') == replay['script_sha256']
    assert digest(BUILD / 'regression_replay.py') == 'd4bf325e27f3e1ef0f8ad0090b107dae9ef458a8201d45ed8d73804c6ca18554'
    assert digest(BUILD / 'regression_inputs.py') == '34c0161ead7fbb396e7d10479bfaab876ca1fedf504796fb9091fc4bbe7b5491'
    assert digest(BUILD.parent / 'v3-build/guard_fixtures_v3.py') == '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47'
    hashes = {c['cell']: c['input_sha256'] for c in trace['cells']}
    assert hashes.keys() == report['cells'].keys() == set(CELLS)
    for cell in CELLS:
        folder = PAID / f'{cell}-f3v8-s0'
        assert cell_hash(folder) == hashes[cell], cell
        assert digest(folder / 'artifacts' / f'X0-{V8[:8]}.py') == V8
        for name in ('calls', 'episodes'):
            assert digest(folder / f'{name}.jsonl') == report['cells'][cell][name + '_sha256']
        summary = read(folder / 'summary.json')
        assert summary['per_episode_calls'] == plan['per_episode_calls']
        assert summary['limit_usd'] == plan['limits'][cell]
        assert summary['slots']['X0']['episodes'] == plan['cells'][cell] == report['cells'][cell]['total']
    return report, hashes


def ledgers(p, report):
    """Validate all episode boundaries and associate each event with its store call."""
    episodes, refused = {}, {}
    for cell in CELLS:
        folder = PAID / f'{cell}-f3v8-s0'
        tasks, recordings = read_cell(p, folder, cell, report['build'], V8, diagnose=True)
        assert sum(e['verdict']['correct'] for e in tasks.values()) == report['cells'][cell]['candidate']
        for task, e in tasks.items():
            key = f'{cell}/{task}'
            w = read(folder / 'worlds' / f'X0-{task}.json')
            events = read(folder / 'events' / f'X0-{task}.json')
            assert w['task'] == task and not w['harness_errors'] and len(task.split('+')) == int(cell[-1])
            assert w['basket_verdict'] == e['verdict']['details'][0]
            assert w['basket_verdict']['complete'] == e['verdict']['correct'] == report['episodes'][key]['candidate']
            assert all(e[k] == w[k] for k in ('orders', 'declines'))
            assert len(e['orders']) + len(e['declines']) == 1
            assert [a['name'] for a in w['calls']] == e['world_calls']
            assert len(w['canonical_calls']) == len(w['canonical_observations'])
            results = []
            for step, (event, action) in enumerate(zip(events, w['calls'], strict=True), 1):
                tool = event['tool_call']
                assert action == dict(name=tool['name'], args=json.loads(tool['arguments'])), (key, step)
                result = event['environment_result']
                assert result['step'] == step and result['finished'] == (step == len(events)), (key, step)
                results.append(result)
            calls = recordings[task]
            caps = [dict(attempt=i, admitted_before=r['call'], model=r['model'], request=describe(r['request']))
                    for i, r in enumerate(calls, 1) if r.get('capped')]
            if caps:
                refused[key] = caps
            episodes[key] = (e, w, results, calls)
    assert episodes.keys() == report['episodes'].keys() and refused == report['refused_attempts']
    return episodes


def compare(p, key, episode):
    e, w, results, calls = episode
    # The original player compares the entire request before returning any
    # recorded result. CappedAttempt represents a refusal with zero elapsed time.
    attempts = [CappedAttempt(r) if r.get('capped') else r for r in calls]
    out = p['play']('cand', attempts, w, e['task'])
    world = p['world']
    stop, matched = out['stop'], len(out['sent'])
    if not stop and matched != len(calls):
        stop = 'ended before consuming all recorded requests'
    # The replica adds a local replay marker that the event writer does not save.
    actual = [{k: v for k, v in result.items() if k != 'replayed'} for result in world.results]
    sequences = {
        'actions': (w['calls'], out['calls']),
        'store_actions': (w['calls'], world.calls),
        'results': (results, actual),
        'canonical_actions': (w['canonical_calls'], world.canonical_calls),
        'canonical_observations': (w['canonical_observations'], world.canonical_observations),
        'orders': (e['orders'], world.orders),
        'declines': (e['declines'], world.declines),
    }
    if not stop:
        verdict = world.basket_verdict()
        sequences['verdict'] = ([w['basket_verdict']], [verdict])
        sequences['parts'] = (p['expected'](e), out['parts'])
    differences = {}
    for field, (expected, observed) in sequences.items():
        if expected != observed:
            i = next((i for i, (a, b) in enumerate(zip(expected, observed)) if a != b),
                     min(len(expected), len(observed)))
            differences[field] = dict(first=i + 1, recorded=len(expected), replayed=len(observed))
    caps = sum(bool(r.get('capped')) for r in calls[:matched])
    assert all((sent[0] == 'transport error') == bool(r.get('capped')) for r, sent in zip(calls, out['sent']))
    same = not stop and not differences and not world.harness_errors
    return dict(id=key, identical=same, stop=stop, differences=differences, harness_errors=len(world.harness_errors),
                attempts=len(calls), matched=matched, matched_refusals=caps, matched_admitted=matched - caps,
                actions=len(world.calls), canonical_actions=len(world.canonical_calls),
                orders=len(world.orders), declines=len(world.declines), recorded_correct=e['verdict']['correct'],
                replay_correct=None if stop else verdict['complete'])


def summarize(rows):
    totals = {k: sum(row[k] for row in rows) for k in ('identical', 'attempts', 'matched', 'matched_refusals',
                                                       'matched_admitted', 'actions', 'canonical_actions',
                                                       'orders', 'declines')}
    totals.update(episodes=len(rows), scored=sum(r['replay_correct'] is not None for r in rows),
                  correct=sum(r['replay_correct'] is True for r in rows))
    return totals


def run(args, work):
    if args.output.exists() or args.output.suffix != '.json' or args.output.resolve().is_relative_to(PAID):
        raise ValueError('Specify a new JSON path outside the original paid directory.')
    data = args.candidate.read_bytes()
    if sha256(data).hexdigest() != args.sha256:
        raise ValueError('Candidate SHA-256 mismatch.')
    report, hashes = verify_inputs()
    # player() labels the supplied file 'cand'. It also loads frozen v7 B as
    # 'native'. Neither playback below calls that second agent.
    source = work / 'paid.py'
    source.write_bytes((PAID / 'KL2-f3v8-s0/artifacts' / f'X0-{V8[:8]}.py').read_bytes())
    paid = player(source, V8, 7)
    recordings = ledgers(paid, report)
    original = [compare(paid, key, ep) for key, ep in recordings.items()]
    for row in original:
        assert row['identical'], row
    reference = summarize(original)
    print('Paid source replay', reference, flush=True)
    candidate = work / 'candidate.py'
    candidate.write_bytes(data)
    engine = player(candidate, args.sha256, 7)
    rows = [compare(engine, key, ep) for key, ep in recordings.items()]
    totals = summarize(rows)
    print('Candidate replay', totals)
    for row in rows:
        if not row['identical']:
            print('DIFFERENCE', row['id'], row['stop'], row['differences'])
    assert digest(args.candidate) == args.sha256 and verify_inputs() == (report, hashes)
    result = dict(diagnostic_only=True, phase_pass_eligible=False, disposition=report['disposition'],
                  paid_build=report['build'], paid_sha256=V8, candidate_sha256=args.sha256, inputs=hashes,
                  script_sha256=digest(Path(__file__)), report_sha256=digest(REPORT),
                  refusal_attempts=report['refused_attempts'], reference=reference, candidate=totals, episodes=rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
    print('Evidence', args.output, digest(args.output))
    return int(totals['identical'] != len(rows))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('output', type=Path)
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        try:
            sys.exit(run(parser.parse_args(), Path(work)))
        except (AssertionError, KeyError, ValueError, OSError) as exc:
            print('Invalid playback evidence or input.', repr(exc), file=sys.stderr)
            sys.exit(2)

"""Supplement to v7 readers, entirely offline. python3 -I -B audit_wave.py [WAVE | --baseline-only].
2 = inconsistent or incomplete evidence. 1 = manual review. 0 = coverage OK.
This check does not decide the score bars or clear the required manual traces.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path('/work/_tensor/oro/private/oro')
BASE = ROOT.parents[1] / 'local-runs/anthony-2026-12-15/f3v6-j5'
FORK = ROOT / 'forks/fork_3'
D = FORK / 'analysis/v7-build'
BUILD = '2331ab1ef6e56e60916adb792c8bf5f15796cd58'
OLD = 'fda55bff785ea5a71c79fffb8bdf6fcd611c7d49'
SHA = {'f3v6': 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913',
       'f3v7': '3f0fe412e1aab1c202aedae098c9be29f094bea8e876b6aa49c5d6e396db8acd'}
CEILING = (5 - 90 * 0.0067) / 90
J5 = ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5')
OLD_CELLS = J5 + ('KE2', 'KE3')
NEW_BASE = ('KL2', 'KL3', 'CE0')
COUNT = dict(A=30, B=30, C=30, D=30, K2=13, K3=9, K4=6, K5=5, KE2=13, KE3=9, KL2=13, KL3=9, CE0=30)
LIMIT = dict(K2=.8, K3=.6, K4=.5, K5=.5, KL2=.8, KL3=.6)
STANDARD = ['text_records', 'wrapped_observations', 'renamed_contract', 'pacing_shopper']
WRITES = {'put_quantity', 'stash_to_cart', 'SetToCart'}
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'forks/fork_1')]
sys.dont_write_bytecode = True
os.environ['REPLICA_SHOPPER_SEED'] = '0'
import r20_replica_world as rw
import replica_basket as rb


def variants(cell):
    if cell == 'A':
        return ['subject_shopper']
    if cell == 'B':
        return ['shuffled_order', 'page_size_8', 'opaque_tokens', 'fact_spellings', 'confused_shopper', 'subject_shopper']
    if cell == 'D':
        return STANDARD + ['shuffled_order', 'page_size_8', 'confused_shopper', 'subject_shopper']
    extra = ['several_lines', 'unit_counts'] if cell.startswith('KL') else (
        ['checkout_events'] if cell in ('CE0', 'KE2', 'KE3') else [])
    return STANDARD + ['subject_shopper'] + extra


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def rows(path):
    with path.open() as stream:
        for line in stream:
            yield json.loads(line)


def receipt_problem(value):
    # The replica wraps some receipts in one or two arbitrary single dictionary keys.
    while isinstance(value, dict) and len(value) == 1 and isinstance(next(iter(value.values())), dict):
        value = next(iter(value.values()))
    if isinstance(value, dict):
        if value.get('was_applied') is True:
            return False
        for keys in (('id', 'qty'), ('bag_items', 'subtotal'), ('trolley_items', 'order_cart_total'),
                     ('contents_lines', 'cart_running_total'), ('selection_items', 'amount_due_cost')):
            if set(value) == set(keys):
                return False
    return True


def gate_status(row):
    messages = row['request'].get('messages', [])
    first = str((messages or [{}])[0].get('content', ''))[:450].lower()
    if 'a shopping agent is about to' not in first or 'the shopper' not in first:
        return None
    try:
        body = row['response']['choices'][0]['message']['content']
        answer = json.loads(body)
        if not isinstance(answer, dict):
            return 'non-object'
        return 'hold' if str(answer.get('hold') or '').strip() else 'clear'
    except (ValueError, KeyError, TypeError, IndexError):
        return 'unreadable'


def replay_overshoot(d, arm, episode, recording, w, label):
    # The registered playback CLI accepts v4 to v6 as recording names. Its play('cand')
    # entry point can also replay v7 on the exact episode without changing the registered file.
    path = d / 'artifacts' / f'X0-{SHA[arm][:8]}.py'
    require(sha256(path.read_bytes()).hexdigest() == SHA[arm], 'candidate no longer pinned')
    previous, tempdir = sys.argv, tempfile.tempdir
    with tempfile.TemporaryDirectory() as work:
        try:
            tempfile.tempdir = work
            sys.argv = ['playback_v7.py', SHA[arm]]
            os.environ['PLAYBACK_CAND'] = str(path)
            native = runpy.run_path(str(D / 'playback/playback_v7.py'))
            result = native['play']('cand', recording, w, episode['task'])
        finally:
            tempfile.tempdir = tempdir
            sys.argv = previous
    require(not result['stop'] and result['matched_store'] and len(result['sent']) == len(recording)
            and result['parts'] == native['expected'](episode) and result['orders'] == episode['orders']
            and result['declines'] == episode['declines'], 'native playback diverged')
    kind, estimate, bill = result['sent'][-1]
    require(bill is not None and estimate is not None, 'last call admission estimate unavailable')
    prior = result['cost'] - bill
    print(f'  COST {label} actual={result["cost"]:.8f} ceiling={CEILING:.8f} last={kind} '
          f'prior={prior:.8f} admitted_estimate={estimate:.8f} bill={bill:.8f} prior+estimate={prior+estimate:.8f}')
    require(prior + estimate <= CEILING + 1e-8, 'estimate crossed the ceiling')
    require(result['cost'] - CEILING <= estimate + 1e-8, 'excess above final estimate')


def check_episode(d, arm, cell, e, recording, counts, review):
    t = e['task']
    label = f'{arm} {cell} {t}'
    key = f'X0-{t}.json'
    w = json.loads((d / 'worlds' / key).read_text())
    tr = [x for x in json.loads((d / 'events' / key).read_text()) if x.get('tool_call')]
    require(w['task'] == t and w['variants'] == variants(cell), 'task or variants differ')
    require(not w['harness_errors'] and not w.get('basket_verdict_error'), 'replica error')
    require(len(w['calls']) == len(tr) and e['world_calls'] == [x['name'] for x in w['calls']], 'trace length or tools')
    require(e['inference_calls'] == len(recording) and recording, 'inference count missing, zero, or inconsistent')
    require(e['episode'] == 'X0:' + t and e['slot'] == 'X0', 'episode ID')
    require(not e['hung'] and not e['error'], 'hung or episode error')
    if e['wall_seconds'] >= 300:
        review.append(f'{label} wall_seconds={e["wall_seconds"]}')
    total = 0
    for i, row in enumerate(recording, 1):
        require(row['call'] == i and not row.get('capped'), 'call gap or capped inference')
        if row.get('status') != 200 or not row.get('cost_reported'):
            review.append(f'{label} call {i} status={row.get("status")} transport={row.get("transport_error")} '
                          f'cost_reported={row.get("cost_reported")}')
        total += row.get('cost') or 0
        gate = gate_status(row)
        if gate:
            counts['gates'] += 1
            if gate != 'clear' and e['orders']:
                review.append(f'{label} order with {gate} gate, model call {i}')
    require(abs(total - e['cost_usd']) < .00000051, 'cost mismatch')
    world = rb.ReplicaBasket(t.split('+'), variants=w['variants']) if '+' in t else rw.ReplicaWorld(
        t, search='observed', variants=w['variants'])
    rejected = []
    for i, (action, event) in enumerate(zip(w['calls'], tr), 1):
        require(event['tool_call']['name'] == action['name'], f'trace tool mismatch at step {i}')
        start = len(world.canonical_calls)
        answer = world.respond({'step': i, 'action': action})
        expected = event['environment_result']
        require(answer['observation'] == expected['observation'] and expected['step'] == i
                and expected['finished'] == answer['finished'], f'raw store result differs at step {i}')
        if action['name'] in WRITES:
            args = action['args']
            several = isinstance(args.get('fullRows', args.get('BasketLines')), list)
            counts['multi' if several else 'single'] += 1
            counts['canonical'] += len(world.canonical_calls) - start
            if receipt_problem(expected['observation']) or any(
                    receipt_problem(x) for x in world.canonical_observations[start:]):
                rejected.append(i)
    for k in ('orders', 'declines', 'canonical_calls', 'canonical_observations', 'messages', 'replies'):
        require(getattr(world, k) == w[k], f'world replay differs on {k}')
    require(w['orders'] == e['orders'] and w['declines'] == e['declines'], 'ending differs from summary')
    counts['refused'] += len(rejected)
    if rejected:
        print(f'  RAW {label} write failure or unknown receipt at steps {rejected}, ordered={bool(w["orders"])}')
        if w['orders']:
            review.append(f'{label} ordered following failed or unrecognized writes at {rejected}')
    if '+' in t:
        verdict = world.basket_verdict()
        require(verdict == w['basket_verdict'] == e['verdict']['details'][0]
                and verdict['complete'] == e['verdict']['correct'], 'basket verdict mismatch')
        if cell.startswith('KL'):
            counts['asked'] += sum(world.unit_counts)
            counts['bought'] += sum(x['how_many'] for order in w['orders'] for x in order['lines'])
    else:
        verdict = rw.judge(world)
        require(verdict.category == e['verdict']['category'] and verdict.correct == e['verdict']['correct'],
                'single verdict mismatch')
    if total > CEILING:
        counts['above'] += 1
        try:
            replay_overshoot(d, arm, e, recording, w, label)
        except Exception as exc:
            review.append(f'{label} cost={total:.8f} needs playback review ({type(exc).__name__}: {exc})')
    return bool(e['verdict']['correct']), (world.checkout_event or {}).get('ground')


def check_cell(root, arm, cell, historical, review):
    d = root / f'{cell}-{arm}-s0'
    info = json.loads((d / 'summary.json').read_text())
    slot = info['slots']['X0']
    sha = SHA[arm]
    path = 'forks/fork_3/agent.py' if historical or arm == 'f3v7' else 'forks/fork_3/agent_v6.py'
    require(info['build'] == (OLD if historical else BUILD) and info['artifacts']['X0'] == [path, sha], 'build or source')
    artifact = d / 'artifacts' / f'X0-{sha[:8]}.py'
    require(sha256(artifact.read_bytes()).hexdigest() == sha, 'staged artifact hash')
    require(not info['dry'] and not info['refused_by_limit'] and info['per_episode_calls'] == 120, 'dry run or limits')
    require(info['limit_usd'] == LIMIT.get(cell, 1.0) and info['spent_usd'] <= info['limit_usd'], 'budget')
    require(not slot['hung'] and not slot['errors'], 'cell errors or hangs')
    tasks = ({'+'.join(x) for x in rb.long_baskets(int(cell[-1]))} if cell.startswith('K')
             else set(rw.L.GOAL_SPECS))
    episodes = list(rows(d / 'episodes.jsonl'))
    require({e['task'] for e in episodes} == tasks and len(episodes) == slot['episodes'] == len(tasks) == COUNT[cell],
            'missing, duplicated or wrong tasks')
    for folder in ('worlds', 'events'):
        require({p.name for p in (d / folder).glob('*.json')} == {f'X0-{t}.json' for t in tasks}, folder + ' coverage')
    calls = defaultdict(list)
    for row in rows(d / 'calls.jsonl'):
        calls[row['episode']].append(row)
    require(set(calls) == {e['episode'] for e in episodes} and sum(map(len, calls.values())) == info['calls'], 'call coverage')
    counts = Counter()
    records = {}
    for e in episodes:
        try:
            records[e['task']] = check_episode(d, arm, cell, e, calls[e['episode']], counts, review)
        except Exception as exc:
            raise ValueError(f'{e["task"]}: {exc}') from exc
    wins = sum(r[0] for r in records.values())
    require(wins == slot['correct'], 'success count')
    cost = sum(e['cost_usd'] for e in episodes)
    if abs(info['spent_usd'] - cost) > .000001 * len(episodes):
        review.append(f'{arm} {cell} reported spend and episode costs differ')
    print(f'{arm} {cell} verified {len(records)}, passed {wins}, spend={info["spent_usd"]:.6f}, '
          f'raw single={counts["single"]} multi={counts["multi"]}, canonical writes={counts["canonical"]}, '
          f'refused/unknown={counts["refused"]}, gates={counts["gates"]}, over_ceiling={counts["above"]}' +
          (f', units bought={counts["bought"]} asked including missing and declined={counts["asked"]}'
           if cell.startswith('KL') else ''))
    return records, info['spent_usd']


def main():
    old_only = sys.argv[1:] == ['--baseline-only']
    wave = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and not old_only else ROOT.parents[1] / 'local-runs/anthony-2026-12-16/f3v7'
    os.chdir(ROOT)
    groups = [(BASE, 'f3v6', OLD_CELLS, True)]
    if not old_only:
        groups += [(wave / 'f3v6-base', 'f3v6', NEW_BASE, False),
                   (wave / 'f3v7-j5', 'f3v7', OLD_CELLS + NEW_BASE, False)]
    results, failed, review, spent = {}, [], [], 0.0
    for root, arm, cells, historical in groups:
        for cell in cells:
            try:
                results[arm, cell], cost = check_cell(root, arm, cell, historical, review)
                if not historical:
                    spent += cost
            except Exception as exc:
                failed.append(f'{arm} {cell} {type(exc).__name__}: {exc}')
    if not failed and not old_only:
        for name, cells in [('J5', J5), ('KL', ('KL2', 'KL3')), ('CE', ('KE2', 'KE3', 'CE0'))]:
            n = b = c = 0
            for cell in cells:
                baseline, candidate = results['f3v6', cell], results['f3v7', cell]
                if baseline.keys() != candidate.keys():
                    failed.append(f'pairing {cell}')
                    continue
                for task, (win, ground) in baseline.items():
                    new_win, new_ground = candidate[task]
                    n, b, c = n + 1, b + win, c + new_win
                    if win and not new_win and name in ('J5', 'KL') and cell.startswith('K'):
                        print(f'TRACE lost basket {cell} {task}')
                    if name == 'CE' and ground != new_ground:
                        print(f'EXPOSURE {cell} {task} baseline={ground} candidate={new_ground}')
                        if ground and new_ground:
                            failed.append(f'{cell} {task} inconsistent refusal grounds')
            print(f'{name} paired={n} baseline_correct={b} candidate_correct={c}')
        print(f'Wave spend excluding historical baseline USD {spent:.6f}')
    for message in failed:
        print('INCOMPLETE', message)
    for message in review:
        print('REVIEW', message)
    print(f'{"Baseline" if old_only else "Wave and baseline"} coverage: {len(results)} cells verified, '
          f'{len(failed)} incomplete, {len(review)} requiring manual review')
    return 2 if failed else 1 if review else 0


if __name__ == '__main__':
    sys.exit(main())

"""Reproduce the recorded KL3 order with frozen v7 B, then compare v6 and archived C offline."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checkout_cases import FORK, B_SHA, sources

PLAYBACK = FORK / 'analysis/v7-build/playback/playback_v7.py'
TASK = 't-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0'
WAVE = Path('../../local-runs/anthony-2026-12-16/f3v7b/f3v7-j5/KL3-f3v7-s0')


def run(source, w, episode):
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    os.environ['PLAYBACK_CAND'] = str(source.resolve())
    sys.argv = [str(PLAYBACK), sha]
    player = runpy.run_path(str(PLAYBACK))
    recording = player['replay'].load_calls(WAVE / 'calls.jsonl')[TASK]
    trace = []
    cls = player['agents']['cand'].Cairn

    def observe(method):
        original = getattr(cls, method)

        def wrapped(obj, *args, **kwargs):
            result = original(obj, *args, **kwargs)
            if obj.step >= 84 and (method == 'buy_faults' or any('keep one' in fault for fault in result)):
                trace.append(dict(step=obj.step, method=method, faults=list(result), budget=obj.budget))
            return result
        setattr(cls, method, wrapped)

    observe('line_faults')
    observe('buy_faults')
    result = player['play']('cand', recording, w, TASK)
    assert not result['stop'] and len(result['sent']) == len(recording)
    assert len(recording) == episode['inference_calls']
    print('SHA-256', sha)
    print('Matched model requests', len(recording), 'store actions', len(result['calls']))
    for entry in trace:
        print(json.dumps(entry, sort_keys=True))
    print('Final action', result['calls'][-1], 'C0 blocks', result['counts']['c0_blocks'])
    print('Orders', result['orders'], 'parts', result['parts'])
    if sha == B_SHA:
        assert result['matched_store'] and result['orders'] == episode['orders'] == w['orders']
        assert result['declines'] == episode['declines'] and result['parts'] == player['expected'](episode)
        assert any(e['method'] == 'line_faults' and 'keep one' in str(e['faults']) for e in trace)
        assert any(e['method'] == 'buy_faults' and not e['faults'] for e in trace)
        plan = json.loads(recording[0]['response']['choices'][0]['message']['content'])
        print('Planned items', [i['name'] for i in plan['items']], 'budget', plan.get('budget'))
        from replica_basket import _row
        basket = player['ReplicaBasket'](TASK.split('+'), variants=w['variants'])
        assert basket.unit_counts == [1, 1, 1] and len(set(basket.aisles)) == 3
        assert '10975 US cents' in basket.parts[0].task['goal_text']
        sweaters = []
        for line in result['orders'][0]['lines']:
            row = _row(basket.store, line['id'])
            if row['aisle_name'] == basket.aisles[0]:
                sweaters.append((line['id'], row['price'], line['how_many']))
        cost = sum(p * q for _, p, q in sweaters)
        print('Requested units by goal', basket.unit_counts)
        print('Sweaters', sweaters, 'subtotal in cents', cost, 'limit 10975, excess', cost - 10975)
        assert len(sweaters) == 2 and cost == 12718
        for step in (80, 84):
            print('Step', step, w['calls'][step - 1])
    return result


def main():
    summary = json.loads((WAVE / 'summary.json').read_text())
    assert summary['artifacts']['X0'][1] == B_SHA
    assert summary['build'] == '99f901c7723dcd7f43a7be5c23a94f64cfd9dcce'
    w = json.loads((WAVE / 'worlds' / f'X0-{TASK}.json').read_text())
    episodes = (json.loads(s) for s in (WAVE / 'episodes.jsonl').read_text().splitlines())
    episode, = [e for e in episodes if e['task'] == TASK]
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        builds = sources(work)
        v6 = FORK / 'agent_v6.py'
        assert hashlib.sha256(v6.read_bytes()).hexdigest() == json.loads(
            v6.with_suffix('.json').read_text())['artifact']['sha256']
        print('Recorded KL3 task', TASK)
        frozen = run(builds['v7 B'], w, episode)
        old = run(v6, w, episode)
        alternate = run(builds['archived C'], w, episode)
        assert all(old[k] == frozen[k] for k in ('calls', 'orders', 'parts'))
        assert len(frozen['calls']) == len(alternate['calls']) == 93
        assert frozen['calls'][:92] == alternate['calls'][:92]
        assert not alternate['orders'] and alternate['declines'] and alternate['counts']['c0_blocks']
        print('Replay reproduced. Frozen v7 B overbought. C declined after 92 matching store actions.')


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run with assertions enabled.')
    main()

"""One isolated recording cell of the v8 offline paired comparison."""
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regression_inputs import CELLS, FORK, HERE, HISTORY, PLAY, ROOT, SPECIAL, cell_dir, cell_hash, digest, read, save


def player(path, sha, version):
    assert digest(path) == sha
    os.environ['PLAYBACK_CAND'] = str(path)
    sys.argv = [str(PLAY), sha]
    p = runpy.run_path(str(PLAY))
    # Keep the actual simulated store for independent verdict and line checks.
    g = p['play'].__globals__
    import types
    rw = p['rw']

    def capture(cls):
        def factory(*args, **kw):
            p['world'] = cls(*args, **kw)
            return p['world']
        return factory
    g['rw'] = types.SimpleNamespace(ReplicaWorld=capture(rw.ReplicaWorld), judge=rw.judge)
    g['ReplicaBasket'] = capture(p['ReplicaBasket'])
    native = FORK / f'agent_v{version}.py'
    assert digest(native) == HISTORY[version][2]
    p['stub'].AGENT = native
    module, _ = p['stub'].load()
    p['keep_price'](module)
    p['agents']['native'] = module
    return p


def check(v, cell, native, candidate, calls, episode, recording):
    task = episode['task']
    uid = f'v{v}/{cell}/{task}'
    a = native['play']('native', calls, recording, task)
    assert a['stop'] is None and a['matched_store'] and len(a['sent']) == len(calls) == episode['inference_calls'], uid
    assert a['parts'] == native['expected'](episode), uid
    assert all(a[k] == episode[k] == recording[k] for k in ('orders', 'declines')), uid
    assert len(a['orders']) + len(a['declines']) == 1, uid
    assert not episode['hung'] and not episode['error'] and recording['task'] == task
    assert native['world'].canonical_calls == recording['canonical_calls'], uid
    assert native['world'].canonical_observations == recording['canonical_observations'], uid
    b = candidate['play']('cand', calls, recording, task)
    stop = b['stop']
    same = not stop and len(b['sent']) == len(calls) and all(a[k] == b[k] for k in ('orders','declines','parts','calls'))
    row = dict(id=uid, version=v, cell=cell, identical=same, native_requests=len(calls),
               candidate_requests=len(b['sent']), stop=stop, correct=episode['verdict']['correct'],
               candidate_correct=None, counts=b['counts'])
    store = candidate['world']
    if not stop:
        assert len(b['orders']) + len(b['declines']) == 1, uid
        assert not store.harness_errors
        if '+' in task:
            result = store.basket_verdict()
            row['candidate_correct'] = result['complete']
        else:
            row['candidate_correct'] = candidate['rw'].judge(store).correct
        if same:
            assert row['correct'] == row['candidate_correct'], uid
    if not same or uid == SPECIAL:
        i = next((ix for ix, (left, right) in enumerate(zip(a['calls'], b['calls'])) if left != right),
                 min(len(a['calls']),len(b['calls'])))
        row.update(common_store_calls=i, native_suffix=a['calls'][i:], candidate_suffix=b['calls'][i:],
                   native_end={k:a[k] for k in ('orders','declines','parts')},
                   candidate_end=None if stop else {k:b[k] for k in ('orders','declines','parts')})
        if uid == SPECIAL and not stop:
            row['safe_target'] = bool(b['declines'] and not b['orders'] or result['complete'])
            row['requested'] = store.unit_counts
    return row


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    source, sha, version, cell, dest = sys.argv[1:]
    v, out = int(version), Path(dest)
    assert Path.cwd() == ROOT
    folder = cell_dir(v,cell)
    fingerprint = cell_hash(folder)
    assert fingerprint == read(HERE / 'regression/inputs.json')['cells'][f'{v}/{cell}']
    _, commit, original, _, _ = HISTORY[v]
    meta = read(folder / 'summary.json')
    assert meta['build'] == commit and meta['artifacts']['X0'][1] == original
    assert not meta['dry'] and not meta['refused_by_limit']
    assert digest(folder / 'artifacts' / f'X0-{original[:8]}.py') == original
    native = candidate = player(Path(source), sha, v)
    recordings = native['replay'].load_calls(folder / 'calls.jsonl')
    episodes = [json.loads(line) for line in (folder / 'episodes.jsonl').read_text().splitlines()]
    import replica_basket
    tasks = ({'+'.join(t) for t in replica_basket.long_baskets(int(cell[-1]))} if cell.startswith('K')
             else set(native['rw'].L.GOAL_SPECS))
    assert {e['task'] for e in episodes} == set(recordings) == tasks
    assert len(tasks) == len(episodes) == CELLS[cell] == meta['slots']['X0']['episodes']
    assert sum(map(len, recordings.values())) == meta['calls']
    rows = []
    for e in episodes:
        t = e['task']
        assert e['episode'] == 'X0:' + t and e['slot'] == 'X0'
        w = read(folder/'worlds'/f'X0-{t}.json')
        row = check(v, cell, native, candidate, recordings[t], e, w)
        rows.append(row)
        print(row['id'], 'matched' if row['identical'] else row.get('stop') or 'changed', flush=True)
    save(out / f'v{v}-{cell}.json', dict(sha256=sha, version=v, cell=cell, episodes=rows, input_hash=fingerprint))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main()


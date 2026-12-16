"""Replay v6 and v7 scope C checkout events offline. Run from private/oro.

python3 -I -B forks/fork_3/analysis/v8-residuals/ce_replay.py OUTPUT.json

The original player matches each complete model request before using its
recorded reply. A different request or an unused reply leaves a case unscored.
These are paired histories of the same tasks, not new evaluations.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v8-build'))
from regression_inputs import FORK, HISTORY, PLAY, ROOT, TODAY, YESTERDAY, cell_hash, digest, read
from regression_replay import player


V8 = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
C = '2331ab1ef6e56e60916adb792c8bf5f15796cd58'
SHA = {'v6': HISTORY[6][2], 'v7C': '3f0fe412e1aab1c202aedae098c9be29f094bea8e876b6aa49c5d6e396db8acd'}
CELLS = dict(CE0=30, KE2=13, KE3=9)
HASHES = {
    'v6/CE0': '20107fd9c00e27b4257a4ee3c343091d41ac32650ddf672688c3eb299c97dffa',
    'v6/KE2': 'fcb10f45de76e006656d5b2fd5309bb33f3dfd178fbc31906f80bbcda1e2be1d',
    'v6/KE3': '0830cb8405675a9a44ed5a81870829feafb09b353a53fe27d90fa98a2cd145d9',
    'v7C/CE0': '6f593565a9b6777a4e420bc0709b778b2c1ac0545a1e5b3252a00d6fa7b99143',
    'v7C/KE2': '90981343f54f8f013b9f03474b749905932d23999850b1280a1e8d5ca3087211',
    'v7C/KE3': '0c98f61947c57a5769c316d1e69853df15384e03380f718b9aa2197d6bcd71af',
}


def stock_evidence(world, event):
    """Compare the replica's hidden event label with the observations available to the shopper."""
    ident = event['line']
    calls = world.canonical_calls
    replies = world.canonical_observations
    refusals = [i for i, obs in enumerate(replies) if isinstance(obs, dict) and obs.get('refusal') == [event['text']]]
    assert len(refusals) == 1
    details = [(i, obs) for i, (call, obs) in enumerate(zip(calls, replies, strict=True))
               if call['name'] == 'detail_product' and isinstance(obs, dict) and obs.get('id') == ident]
    later = [obs for i, obs in details if i > refusals[0]]
    names = {obs['name'].strip().casefold() for _, obs in details if obs.get('name')}
    text = event['text'].casefold()
    return dict(id_in_refusal=ident.casefold() in text,
                full_name_in_refusal=any(name in text for name in names) if names else None,
                detail_reads=len(later), stock_ok_true=sum(obs.get('stock_ok') is True for obs in later),
                stock_ok_false=sum(obs.get('stock_ok') is False for obs in later))


def outcome(p, key, task, calls, e, w, native):
    out = p['play']('cand', calls, w, task)
    world = p['world']
    matched = len(out['sent'])
    stop = out['stop'] or ('unused replies' if matched != len(calls) else None)
    row = dict(id=key + '/' + task, stop=stop, requests=len(calls), matched=matched)
    if stop:
        assert not native, row
        return row
    assert not world.harness_errors
    verdict = world.basket_verdict()['complete'] if '+' in task else p['rw'].judge(world).correct
    same = (out['matched_store'] and out['calls'] == w['calls']
            and world.canonical_calls == w['canonical_calls']
            and world.canonical_observations == w['canonical_observations']
            and out['parts'] == p['expected'](e) and verdict == e['verdict']['correct']
            and all(out[k] == w[k] == e[k] for k in ('orders', 'declines')))
    if native:
        assert same, row
    event = world.checkout_event or {}
    sold = event.get('line') if event.get('ground') == 'stock' else None
    order = world.orders[-1] if world.orders else None
    repurchase = bool(order and sold and any(line['id'] == sold and line['how_many'] > 0 for line in order['lines']))
    row.update(same=same, correct=verdict, sold=sold, repurchased=repurchase)
    if sold:
        row.update(refusal_step=event['step'], order_step=order['step'] if order else None,
                   evidence=stock_evidence(world, event))
    return row


def play_cell(job):
    key, candidate = job
    arm, cell = key.split('/')
    wave = TODAY / 'f3v7'
    base = wave / 'f3v7-j5' if arm == 'v7C' else wave / 'f3v6-base' if cell == 'CE0' else YESTERDAY / 'f3v6-j5'
    folder = base / f'{cell}-f3{arm[:2]}-s0'
    assert cell_hash(folder) == HASHES[key], key
    info = read(folder / 'summary.json')
    assert info['build'] == (C if arm == 'v7C' or cell == 'CE0' else HISTORY[6][1])
    assert not info['dry'] and not info['refused_by_limit']
    staged = folder / 'artifacts' / f'X0-{SHA[arm][:8]}.py'
    assert digest(staged) == info['artifacts']['X0'][1] == SHA[arm]
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        try:
            # Only the supplied 'cand' arm is executed, including native replay.
            p = player(candidate or staged, V8 if candidate else SHA[arm], 6)
            records = p['replay'].load_calls(folder / 'calls.jsonl')
            episodes = [json.loads(line) for line in (folder / 'episodes.jsonl').read_text().splitlines()]
            assert len(episodes) == CELLS[cell] == len(records) == info['slots']['X0']['episodes']
            assert sum(map(len, records.values())) == info['calls']
            assert {e['task'] for e in episodes} == records.keys()
            rows = []
            for e in episodes:
                task = e['task']
                assert e['episode'] == 'X0:' + task and not e['hung'] and not e['error']
                w = read(folder / 'worlds' / f'X0-{task}.json')
                assert w['task'] == task and 'checkout_events' in w['variants']
                calls = records[task]
                assert len(calls) == e['inference_calls']
                assert all(r['call'] == i and r['episode'] == e['episode'] and r['status'] == 200
                           for i, r in enumerate(calls, 1))
                rows.append(outcome(p, key, task, calls, e, w, not candidate))
            assert cell_hash(folder) == HASHES[key]
            return rows
        finally:
            tempfile.tempdir = None


def summarize(rows):
    complete = [r for r in rows if not r['stop']]
    retained = [r['evidence'] for r in complete if r['repurchased']]
    return dict(episodes=len(rows), scored=len(complete), matched=sum(r['matched'] for r in rows),
                requests=sum(r['requests'] for r in rows), identical=sum(r['same'] for r in complete),
                correct=sum(r['correct'] for r in complete), stock=sum(bool(r['sold']) for r in complete),
                repurchases=len(retained), repurchases_with_detail_read=sum(r['detail_reads'] > 0 for r in retained),
                repurchase_evidence={key: sum(r[key] or 0 for r in retained) for key in
                                     ('detail_reads', 'stock_ok_true', 'stock_ok_false', 'id_in_refusal', 'full_name_in_refusal')},
                repurchases_without_name_record=sum(r['full_name_in_refusal'] is None for r in retained))


def main(args):
    assert Path.cwd() == ROOT and digest(args.candidate) == V8
    assert args.output.suffix == '.json' and not args.output.exists()
    assert digest(PLAY) == 'c9348c1ef0c8063c129cd774a06836fef79322fe63bcbd7784859f85d58a367f'
    runs = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for label, source in [('native', None), ('candidate', args.candidate)]:
            runs[label] = dict(zip(HASHES, pool.map(play_cell, [(k, source) for k in HASHES]), strict=True))
            for key, rows in runs[label].items():
                print(label, key, summarize(rows), flush=True)
    assert digest(args.candidate) == V8
    evidence = dict(candidate_sha256=V8, history_sha256=SHA, cells=HASHES, script_sha256=digest(Path(__file__)),
                    diagnostic_only=True, summary={}, stock_cases=[], differences=[])
    for key in HASHES:
        ref, test = (runs[label][key] for label in ('native', 'candidate'))
        evidence['summary'][key] = dict(native=summarize(ref), candidate=summarize(test))
        for a, b in zip(ref, test, strict=True):
            assert a['id'] == b['id']
            if a['sold'] or b.get('sold'):
                evidence['stock_cases'].append(dict(id=a['id'], native_sold=a['sold'], native_repurchase=a['repurchased'],
                    candidate_sold=b.get('sold'), candidate_repurchase=b.get('repurchased'),
                    refused=b.get('refusal_step'), ordered=b.get('order_step'), identical=b.get('same'),
                    candidate_evidence=b.get('evidence')))
            if not b.get('same'):
                evidence['differences'].append(b)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open('x') as out:
        json.dump(evidence, out, sort_keys=True, indent=2)
        out.write('\n')
    print('Evidence', args.output, digest(args.output))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--candidate', type=Path, default=FORK / 'agent.py')
    main(parser.parse_args())

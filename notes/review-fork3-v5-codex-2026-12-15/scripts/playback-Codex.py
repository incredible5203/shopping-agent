"""Replay both directions between the frozen v4 and v5 builds.

Adapted from the v4 review's playback-Codex.py. Run with PYTHONHASHSEED=0
from private/oro, with argument 4 or 5 selecting the recording set.
"""
from collections import Counter
import copy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

root = Path.cwd()
fork = root / 'forks/fork_3'
source_version = int(sys.argv[1])
assert source_version in (4, 5)
data = root.parents[1] / 'local-runs/anthony-2026-12-15' / f'f3v{source_version}'
sys.path[:0] = [str(root / 'tests'), str(root / 'forks/fork_1')]
import r20_replica_world as rw
import replay
from replica_basket import ReplicaBasket

os.environ['REPLICA_SHOPPER_SEED'] = '0'
spec = importlib.util.spec_from_file_location('offline', fork / 'analysis/v3-build/guard_fixtures_v3.py')
stub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stub)
agents = {}
for v, source, digest in (
        (4, fork / 'agent_v4.py', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'),
        (5, fork / 'agent_v5.py', 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5')):
    assert sha256(source.read_bytes()).hexdigest() == digest
    stub.AGENT = source
    agents[v], proxy = stub.load()
counts = Counter()


class Stop(BaseException):
    pass


def observe(fn, key, classify):
    def wrapped(*args, **kwargs):
        result = fn(*args, **kwargs)
        counts[key + str(classify(result))] += 1
        return result
    return wrapped


m5 = agents[5]
m5._shuns_ok = observe(m5._shuns_ok, 'exclusion_', lambda x: x)
m5.Cairn.cart_took = observe(m5.Cairn.cart_took, 'write_', bool)
m5.Cairn.gate = observe(m5.Cairn.gate, 'gate_', lambda result: result[0])
m5.Cairn.finish = observe(m5.Cairn.finish, 'finish_return_text_', bool)


def keep_price(m):
    fits = m._spend_fits

    def checked(obj, kind, model):
        answer = fits(obj, kind, model)
        if answer:
            m.last_price = (kind, model, m._spend_guess(obj, kind, model))
        return answer

    m._spend_fits = checked


for module in agents.values():
    keep_price(module)


def play(v, recording, w, task):
    m = agents[v]
    # The paid runner loads a fresh engine per episode. Do not retain joins
    # learned from other shoppers when reusing the imported Python module.
    m._FIRST_SPELLING.clear()
    m._km_FIRST_SPELLING.clear()
    counts.clear()
    variants = tuple(w['variants'])
    world = (ReplicaBasket(task.split('+'), variants=variants) if '+' in task
             else rw.ReplicaWorld(task, search='observed', variants=variants))
    now = [1e6]
    sent = []
    calls = []

    def advance(s):
        now[0] += s

    m.last_price = None

    def serve(client, path, body):
        if path.startswith('/environment'):
            if 'actions' in body and 'action' not in body:
                return proxy.Result(None, {'kind': 'upstream', 'status': 422,
                                          'body': '{"error": "invalid_request", "detail": "one action per call"}'})
            calls.append(copy.deepcopy(body['action']))
            return proxy.Result(world.respond(copy.deepcopy(body)))
        i = len(sent)
        if i >= len(recording):
            raise Stop('extra request')
        row = recording[i]
        req = row['request']
        if body != req:
            fields = sorted(k for k in set(req) | set(body) if req.get(k) != body.get(k))
            raise Stop('request ' + str(i+1) + ' fields ' + str(fields))
        if row.get('transport_error'):
            sent.append(('transport error', None, None))
            advance(row['elapsed'])
            return proxy.Result(None, {'kind': 'network', 'status': None,
                                       'body': 'no response (network error or timeout)'})
        if str(row.get('status')) != '200':
            raise Stop('unhandled response')
        kind = m._spend_kind(body['messages'])
        price = m.last_price[2] if m.last_price and m.last_price[:2] == (kind, body['model']) else None
        sent.append((kind, price, row['cost']))
        advance(row['elapsed'])
        return proxy.Result(copy.deepcopy(row['response']))

    proxy.ProxyClient.post_verbose = serve
    tick = lambda: now[0]
    m.time = SimpleNamespace(monotonic=tick, time=tick, perf_counter=tick, sleep=advance)
    ep = m.Cairn(world.episode())
    ep.run()
    if '+' in task:
        verdict = world.basket_verdict()
        parts = [p['category'] for p in verdict['parts']] or ['declined']
    else:
        parts = [rw.judge(world).category]
    return dict(calls=calls, sent=sent, counts=counts.copy(), parts=parts,
                orders=world.orders, declines=world.declines,
                matched_store=world.calls == w['calls'], cost=ep.cost)


def expected(e):
    if '+' in e['task']:
        return [p['category'] for p in e['verdict']['details'][0]['parts']] or ['declined']
    return [e['verdict']['category']]


def check(source):
    episodes = Counter()
    coverage, calls = Counter(), Counter()
    for cell in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        folder = data / f'{cell}-f3v{source}-s0'
        recordings = replay.load_calls(folder / 'calls.jsonl')
        for line in (folder / 'episodes.jsonl').read_text().splitlines():
            e = json.loads(line)
            t = e['task']
            w = json.loads((folder / 'worlds' / f'X0-{t}.json').read_text())
            rec = recordings[t]
            native = play(source, rec, w, t)
            assert len(native['sent']) == len(rec) and native['matched_store'], t
            assert native['orders'] == e['orders'] and native['declines'] == e['declines'], t
            assert native['parts'] == expected(e), t
            episodes['reproduced'] += 1
            if native['cost'] > agents[source].SPEND_CEILING:
                print(cell, t, 'over ceiling', native['cost'], 'last kind/guess/bill', native['sent'][-1])
            try:
                other = play(9 - source, rec, w, t)
            except Stop as exc:
                print(cell, t, 'counterfactual stopped before reusing a different request', exc)
                episodes['stopped'] += 1
                continue
            v5 = native if source == 5 else other
            coverage.update(v5['counts'].keys())
            calls.update(v5['counts'])
            fields = ('calls', 'orders', 'declines', 'parts')
            differences = [k for k in fields if other[k] != native[k]]
            if len(other['sent']) != len(rec):
                differences.append('model calls')
            if differences:
                print(cell, t, 'changes', differences, 'native', native['parts'], 'other', other['parts'])
                episodes['different'] += 1
            else:
                episodes['identical'] += 1
    assert episodes['reproduced'] == 153
    print('recording v' + str(source), dict(episodes))
    print('v5 episodes by branch', dict(sorted(coverage.items())))
    print('v5 calls by branch', dict(sorted(calls.items())))


check(source_version)

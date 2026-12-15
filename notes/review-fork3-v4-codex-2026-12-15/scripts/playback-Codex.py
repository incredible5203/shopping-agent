"""Cross the recorded v3 and v4 runs against both agents in the local replica.

Run from private/oro with the v3 file and the two run roots, optionally --v3 / --v4.
No response is reused for a different request. Run only the two local forks.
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
v3, data3, data4 = map(Path, sys.argv[1:4])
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
        (3, v3, '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'),
        (4, fork / 'agent_v4.py', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed')):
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


m4 = agents[4]
m4._shuns_ok = observe(m4._shuns_ok, 'exclusion_', bool)
m4.Cairn.cart_took = observe(m4.Cairn.cart_took, 'write_', bool)
m4.Cairn.gate = observe(m4.Cairn.gate, 'gate_', lambda result: result[0])
m4.Cairn.finish = observe(m4.Cairn.finish, 'finish_return_text_', bool)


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
    stop = None
    try:
        ep.run()
    except Stop as exc:
        stop = str(exc)
    if stop is not None:
        return dict(stop=stop, calls=calls, sent=sent, counts=counts.copy())
    if '+' in task:
        verdict = world.basket_verdict()
        parts = [p['category'] for p in verdict['parts']] or ['declined']
    else:
        parts = [rw.judge(world).category]
    return dict(stop=None, calls=calls, sent=sent, counts=counts.copy(), parts=parts,
                orders=world.orders, declines=world.declines,
                matched_store=world.calls == w['calls'], cost=ep.cost)


def expected(e):
    if '+' in e['task']:
        return [p['category'] for p in e['verdict']['details'][0]['parts']] or ['declined']
    return [e['verdict']['category']]


def check(root, source):
    totals = Counter()
    coverage = Counter()
    for cell in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        d = root / f'{cell}-f3v{source}-s0'
        recordings = replay.load_calls(d / 'calls.jsonl')
        for line in (d / 'episodes.jsonl').read_text().splitlines():
            e = json.loads(line)
            t = e['task']
            label = (source, cell, t.split('+')[0])
            w = json.loads((d / 'worlds' / f'X0-{t}.json').read_text())
            rec = recordings[t]
            totals['total'] += 1
            native = play(source, rec, w, t)
            if (native['stop'] or len(native['sent']) != len(rec) or native.get('orders') != e['orders']
                    or native.get('declines') != e['declines'] or native.get('parts') != expected(e)
                    or not native.get('matched_store')):
                first = next((i for i, (x, y) in enumerate(zip(native['calls'], w['calls'])) if x != y), None)
                print(label, 'native mismatch', native['stop'], 'model', len(native['sent']), len(rec),
                      'store', len(native['calls']), len(w['calls']), native.get('matched_store'), first)
                raise RuntimeError('Native replay failed')
            totals['native'] += 1
            if native['cost'] > agents[source].SPEND_CEILING:
                print(label, 'over ceiling', native['cost'], 'last kind/guess/bill', native['sent'][-1])
            other = play(7 - source, rec, w, t)
            v4 = native if source == 4 else other
            for key, value in v4['counts'].items():
                coverage[key] += int(value > 0)
            if (other['stop'] or len(other['sent']) != len(rec) or other['calls'] != native['calls']
                    or other.get('orders') != native['orders'] or other.get('declines') != native['declines']
                    or other.get('parts') != native['parts']):
                i = next((j for j, (x, y) in enumerate(zip(native['calls'], other['calls'])) if x != y),
                         min(len(native['calls']), len(other['calls'])))
                print(label, 'different', other['stop'], 'model', len(other['sent']), len(rec),
                      'common store calls', i, 'native', native['parts'], 'cross', other.get('parts'),
                      'v4 branches', dict(v4['counts']))
                assert other['stop'] is None and len(other['sent']) == len(rec)
                print(label, 'v4 actions after common prefix', v4['calls'][i:], 'cost', v4['cost'])
                shuns = m4._shuns_ok
                try:
                    m4._shuns_ok = lambda block, need: None
                    no_b = play(4, rec, w, t)
                finally:
                    m4._shuns_ok = shuns
                print(label, 'v4 with B disabled', no_b.get('parts'), no_b['stop'],
                      'same store actions as v3', no_b['calls'] == (native if source == 3 else other)['calls'])
            else:
                totals['identical'] += 1
    assert totals['native'] == totals['total'] == 153
    print('recording v' + str(source), dict(totals), flush=True)
    print('v4 episode coverage on v' + str(source), dict(sorted(coverage.items())), flush=True)


for v, data in [(3, data3), (4, data4)]:
    if '--v' + str(7-v) in sys.argv:
        continue
    check(data, v)

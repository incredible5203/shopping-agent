"""(v7 build copy: the candidate is forks/fork_3/agent.py, named `cand`; v6 here is the frozen agent_v6.py.)

Kevin's playback method (v4 review; as used for v5 in analysis/v5-build/playback/) for the v6 candidate.

For each recorded J3 + J4 episode of a recorded version (v4 or v5, cells A-D and K2-K5, seed 0): the recording is
first replayed natively through the version that made it (it must reproduce: same model requests, same store calls,
same orders, declines and verdict), then the v6 candidate (forks/fork_3/agent.py) is put into the same recording.
A model request that differs from the recorded one stops the episode ("no response is reused for a different
request"). Every difference is printed with the first diverging store call and both outcomes.

Coverage on the candidate, counted per episode: the exclusion test's verdicts, the receipt check's verdicts (taken,
other, refused, unknown), C0's blocks, the gate's results, and whether an approval duty was seen.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/playback/playback_v6.py CANDIDATE_SHA256 v5=RUN_ROOT [v4=RUN_ROOT] [v6=RUN_ROOT]
PLAYBACK_CELLS=K4,K5 limits the cells; PLAYBACK_CAND=PATH puts another file in the candidate's place (its SHA-256 is still checked). An episode above the ceiling prints its last call's estimate at admission and its bill
(J5's ceiling bar).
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
sys.path[:0] = [str(root / 'tests'), str(root / 'forks/fork_1')]
import r20_replica_world as rw  # noqa: E402
import replay  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402

os.environ['REPLICA_SHOPPER_SEED'] = '0'
cand_sha, specs = sys.argv[1], dict(a.split('=', 1) for a in sys.argv[2:])
spec = importlib.util.spec_from_file_location('offline', fork / 'analysis/v3-build/guard_fixtures_v3.py')
stub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stub)
ONLY = os.environ.get('PLAYBACK_CELLS', '').split(',') if os.environ.get('PLAYBACK_CELLS') else None
SOURCES = {'v4': (fork / 'agent_v4.py', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'),
           'v5': (fork / 'agent_v5.py', 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'),
           'v6': (fork / 'agent_v6.py', 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913'),
           'cand': (Path(os.environ.get('PLAYBACK_CAND') or fork / 'agent.py'), cand_sha)}
agents, proxy = {}, None
for v in sorted(set(specs) | {'cand'}):
    source, digest = SOURCES[v]
    assert sha256(source.read_bytes()).hexdigest() == digest, v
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


m6 = agents['cand']
m6._shuns_ok = observe(m6._shuns_ok, 'exclusion_', lambda r: r)
m6.Cairn.gate = observe(m6.Cairn.gate, 'gate_', lambda result: result[0])
m6.Cairn.buy_faults = observe(m6.Cairn.buy_faults, 'c0_faults_', lambda r: len(r) > 0)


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
    m._FIRST_SPELLING.clear()
    m._km_FIRST_SPELLING.clear()
    counts.clear()
    variants = tuple(w['variants'])
    world = (ReplicaBasket(task.split('+'), variants=variants) if '+' in task
             else rw.ReplicaWorld(task, search='observed', variants=variants))
    now = [1e6]
    sent, calls = [], []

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
            raise Stop('request ' + str(i + 1) + ' fields ' + str(fields))
        if row.get('transport_error'):
            sent.append(('transport error', None, None))
            advance(row['elapsed'])
            return proxy.Result(None, {'kind': 'network', 'status': None, 'body': 'no response (network error or timeout)'})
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
    extra = {'receipt_' + k: n for k, n in (ep.__dict__.get('receipts') or {}).items()}
    extra.update({'c0_blocks': ep.__dict__.get('c0_blocks') or 0, 'approval_duty': int(bool(getattr(ep, 'approval_due', lambda: False)()))})
    if stop is not None:
        return dict(stop=stop, calls=calls, sent=sent, counts=counts.copy() + Counter(extra))
    if '+' in task:
        verdict = world.basket_verdict()
        parts = [p['category'] for p in verdict['parts']] or ['declined']
    else:
        parts = [rw.judge(world).category]
    return dict(stop=None, calls=calls, sent=sent, counts=counts.copy() + Counter(extra), parts=parts,
                orders=world.orders, declines=world.declines, matched_store=world.calls == w['calls'], cost=ep.cost)


def expected(e):
    if '+' in e['task']:
        return [p['category'] for p in e['verdict']['details'][0]['parts']] or ['declined']
    return [e['verdict']['category']]


def check(data, source):
    totals, coverage = Counter(), Counter()
    for cell in ONLY or ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        d = data / f'{cell}-f3{source}-s0'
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
                print(label, 'native mismatch', native['stop'], 'model', len(native['sent']), len(rec),
                      'store', len(native['calls']), len(w['calls']), native.get('matched_store'))
                raise RuntimeError('Native replay failed')
            totals['native'] += 1
            if native['cost'] > agents[source].SPEND_CEILING:
                print(label, 'over the ceiling', native['cost'], 'excess', native['cost'] - agents[source].SPEND_CEILING, 'last call (kind, estimate at admission, bill)', native['sent'][-1])
            cand = play('cand', rec, w, t)
            for key, value in cand['counts'].items():
                coverage[key] += value
                coverage['episodes with ' + key] += int(value > 0)
            if (cand['stop'] or len(cand['sent']) != len(rec) or cand['calls'] != native['calls']
                    or cand.get('orders') != native['orders'] or cand.get('declines') != native['declines']
                    or cand.get('parts') != native['parts']):
                i = next((j for j, (x, y) in enumerate(zip(native['calls'], cand['calls'])) if x != y),
                         min(len(native['calls']), len(cand['calls'])))
                totals['different'] += 1
                totals['different, stopped at a new model request' if cand['stop'] else 'different, played through'] += 1
                print(label, 'different', cand['stop'], 'model', len(cand['sent']), len(rec), 'common store calls', i,
                      'native', native['parts'], 'candidate', cand.get('parts'), 'candidate counts', dict(cand['counts']))
                print(label, '   native after the common prefix', native['calls'][i:i + 4])
                print(label, '   candidate after the common prefix', cand['calls'][i:i + 6], 'cost', cand.get('cost'))
            else:
                totals['identical'] += 1
    print('recordings of', source, dict(totals), flush=True)
    print('candidate coverage on', source, dict(sorted(coverage.items())), flush=True)


for source, data in specs.items():
    check(Path(data), source)

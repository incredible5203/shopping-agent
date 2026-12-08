"""s5 reqdiff: does the delivered M1 v22 (and M0 v21) send the SAME request sequence the recorded run (v19 / v21) sent?
Replay of REAL recorded responses in order; compares each outgoing request with the recorded one."""
import collections, copy, json, sys, hashlib
sys.path.insert(0, '/tmp/oro-private-test-deps')
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L  # noqa

REC = '/work/_tensor/oro/private/oro/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/'
ST = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'stage', '')
ENG = {('M0', 'v21'): ST + 'run1/M0-bbd0acdb.py', ('M1', 'v22'): ST + 'run3_v22/M1-bbd0acdb.py', ('M1', 'v19'): ST + 'run3_v19/M1-b393eeb4.py'}


class Replay(L.HarnessProxy):
    def __init__(self, world, rows):
        super().__init__(world, responder=None, strict_models=True)
        self.rows = list(rows)

    def _inference(self, json_data):
        self.requests.append(copy.deepcopy(json_data))
        if not self.rows:
            return None, {'kind': 'network', 'status': None, 'body': 'no response'}
        return copy.deepcopy(self.rows.pop(0)['response']), None


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


calls = collections.defaultdict(list)
for run in ('run1', 'run2', 'run3'):
    for line in open(REC + run + '/calls.jsonl'):
        r = json.loads(line)
        if r['episode'][:2] in ('M0', 'M1'):
            calls[r['episode']].append(r)
for (slot, ver), path in ENG.items():
    for ep, rows in sorted(calls.items()):
        if not ep.startswith(slot):
            continue
        task = ep.split(':')[1]
        world = L.LiveWorld(task)
        mod = L.load_engine(slot, path=path)
        proxy = Replay(world, rows)
        mod.ProxyClient = lambda **kw: proxy
        ev = []
        mod.run_episode(world.episode(), telemetry=ev)
        diffs = []
        for i, (sent, rec) in enumerate(zip(proxy.requests, rows)):
            rq = rec['request']
            same = {k: sent.get(k) == rq.get(k) for k in ('model', 'max_tokens', 'reasoning', 'response_format')}
            same['system'] = sent['messages'][0] == rq['messages'][0]
            same['user'] = sent['messages'][-1] == rq['messages'][-1]
            if not all(same.values()):
                d = {k: v for k, v in same.items() if not v}
                if not same['user']:
                    a, b = json.loads(sent['messages'][-1]['content']), json.loads(rq['messages'][-1]['content'])
                    d['user_keys_differ'] = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                    d['repair_sent'] = str(a.get('repair'))[:160]
                    d['repair_recorded'] = str(b.get('repair'))[:160]
                diffs.append((i + 1, d))
        stop = [(e.get('stage'), str(e.get('reason'))[:90]) for e in ev if e.get('event') in ('blocked', 'episode')][-1:]
        print('%s %s %s: sent=%d recorded=%d world_calls=%d identical=%s stop=%s' % (slot, ver, task, len(proxy.requests), len(rows), len(world.calls), not diffs and len(proxy.requests) == len(rows), stop))
        for d in diffs:
            print('    call', d)

"""ANTHONY R17: r16 p04_cost re-pointed at CURRENT X0 v20 (r16 measured the submitted X0) and current X1 v18.
Same estimator as r16 p04: prices (USD/1M in/out) from notes/openrouter-model-selection-2026-12-03.md: Haiku 5.5 0.10/0.50
(0.50/2.50 above 100k prompt tokens), GPT-6 Luna 0.10/0.50, Sonnet 5 2.00/10.00. Tokens NOT measured: input = request
bytes/4 (low) or /3 (high); output = scripted reply bytes/3.5 (low) or max(max_tokens, that) (high). The scripted model is
terse and never needs a repair: FLOORS. Shopper-model spend on the same key is NOT included.
Also: reaction to definitive 403/402 exhaustion and to a non-definitive 402 (in-flight reservation) after k calls.
"""
import sys, os, re, json
from types import SimpleNamespace
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livefx as L
from livefx import *
from common import CUR_X0, CUR_X1, ident

PRICE = {'anthropic/claude-haiku-5.5': (0.10, 0.50, 100_000, 0.50, 2.50), 'openai/gpt-6-luna': (0.10, 0.50, 272_000, 0.20, 0.75),
         'anthropic/claude-sonnet-5': (2.00, 10.00, None, None, None)}
def cost(model, tin, tout):
    pi, po, thr, pi2, po2 = PRICE[model]
    if thr and tin > thr:
        pi, po = pi2, po2
    return (tin * pi + tout * po) / 1e6

m0 = load(CUR_X0)
print('## static sizes')
print('curX0', ident(CUR_X0), '_PLANNER bytes=%d _ACTOR bytes=%d SPECIALIST_LIMIT=%d' % (len(m0._PLANNER.encode()), len(m0._ACTOR.encode()), m0.InferenceModelPolicy.SPECIALIST_LIMIT))
if hasattr(m0, '_planner_protocol'):
    for compact in (False, True):
        try:
            print('  _planner_protocol(compact=%s) bytes=%d' % (compact, len(m0._planner_protocol(compact).encode())))
        except Exception as e:
            print('  _planner_protocol signature differs:', type(e).__name__, str(e)[:120])
print('curX1', ident(CUR_X1))

T = tasks()
ORDER = ['t-0040fbe66b', 't-0040fbe66b/nofit', 't-3254025544', 't-dea5de2a48', 't-9bcd8e8a37', 't-b47de9595e', 't-43bc201724', 't-cfa0144fb0', 't-a9bf915ffc']
def measure(label, path, runner, reply, labels=True):
    print('\n## %s: per-episode inference volume (live-shaped worlds, tools C, replies=%s)' % (label, reply))
    tot = {'calls': 0, 'son': 0, 'lo': 0.0, 'hi': 0.0, 'bytes': 0, 'pl': 0}
    for k in ORDER:
        w = LiveWorld(T[k], tools='C', reply=reply)
        r = runner(path, w) if runner is run_x1 else run_x0(path, w, script=X0Script(w, label_replies=labels))
        reqs, outs = r.proxy.requests, r.proxy.out_bytes
        lo = hi = 0.0; oi = 0; maxin = 0
        for q in reqs:
            purpose, model, nbytes, mx = q[0], q[1], q[2], q[3] or 0
            if purpose == 'actor':
                ob = 300
            else:
                ob = outs[oi] if oi < len(outs) else 0; oi += 1
            lo += cost(model, nbytes / 4, ob / 3.5)
            hi += cost(model, nbytes / 3, max(mx, ob / 3.5))
            maxin = max(maxin, nbytes)
        son = sum(1 for q in reqs if 'sonnet' in q[1])
        pl = [q[2] for q in reqs if q[0] == 'planner']
        print('%-20s %-24s steps=%2d calls=%2d sonnet=%d req_bytes total=%7d max=%6d mean=%6d planner mean=%6d est $%.4f-%.4f' % (
            k, w.verdict()[:24], len(w.calls), len(reqs), son, sum(q[2] for q in reqs), maxin, sum(q[2] for q in reqs) // max(1, len(reqs)),
            sum(pl) // max(1, len(pl)), lo, hi))
        tot['calls'] += len(reqs); tot['son'] += son; tot['lo'] += lo; tot['hi'] += hi; tot['bytes'] += sum(q[2] for q in reqs)
    n = len(ORDER)
    print('MEAN per episode: calls=%.1f sonnet=%.1f bytes=%d est $%.4f-%.4f  => 30 episodes: calls=%d sonnet=%d est $%.2f-%.2f (cap $2 per run, shopper model excluded)' % (
        tot['calls'] / n, tot['son'] / n, tot['bytes'] / n, tot['lo'] / n, tot['hi'] / n, 30 * tot['calls'] / n, 30 * tot['son'] / n, 30 * tot['lo'] / n, 30 * tot['hi'] / n))
    return tot['lo'] / n, tot['hi'] / n

measure('curX0', CUR_X0, run_x0, 'live')
measure('curX0', CUR_X0, run_x0, 'control')
measure('curX1', CUR_X1, run_x1, 'live')

print('\n## reaction to exhaustion after call k (router task t-0040fbe66b, tools C)')
BODIES = {'403 key limit exceeded': (403, '{"error":{"code":403,"message":"Key limit exceeded"}}'),
          '402 insufficient credits': (402, '{"error":{"code":402,"message":"Insufficient credits. Add more using https://openrouter.ai/credits"}}'),
          '402 in-flight reservation (NOT definitive)': (402, '{"error":{"code":402,"message":"This request requires a reservation that is in flight; retry shortly"}}')}
class XP0(L.X0Proxy):
    def __init__(self, w, s, status, body, k):
        super().__init__(w, s); self.st, self.bd, self.k = status, body, k
    def post_verbose(self, path, json_data=None, **kw):
        if path != '/environment/call' and len(self.requests) >= self.k:
            self.requests.append(('planner' if not json_data.get('tools') else 'actor', json_data['model'], len(json.dumps(json_data).encode()), json_data.get('max_tokens'), len(self.w.calls)))
            return SimpleNamespace(data=json.loads(self.bd), error={'status': self.st, 'body': self.bd})
        return super().post_verbose(path, json_data, **kw)
class XP1(L.X1Proxy):
    def __init__(self, w, m, status, body, k):
        super().__init__(w, m); self.st, self.bd, self.k = status, body, k
    def post_verbose(self, path, json_data=None):
        if path != '/environment/call' and len(self.requests) >= self.k:
            self.requests.append(('interpreter', json_data['model'], 0, None, len(self.world.calls)))
            return SimpleNamespace(data=json.loads(self.bd), error={'status': self.st, 'body': self.bd})
        return super().post_verbose(path, json_data)
for label, (st, bd) in BODIES.items():
    for k in (0, 3, 8):
        w = LiveWorld(T['t-0040fbe66b'], tools='C'); a = load(CUR_X0); p = XP0(w, X0Script(w), st, bd, k)
        a.ProxyClient = lambda **kw: p; a.time.sleep = lambda s: None; tele = []
        try: a.run_episode(w.episode(), telemetry=tele); exc = ''
        except Exception as e: exc = ' EXC=%s: %s' % (type(e).__name__, str(e)[:100])
        ep = [(e.get('outcome'), e.get('step')) for e in tele if e.get('event') == 'episode']
        print('curX0 %-42s k=%d -> %s steps=%d calls=%d (after error=%d) episode=%s%s' % (label, k, w.verdict(), len(w.calls), len(p.requests), len(p.requests) - k, ep, exc))
        w = LiveWorld(T['t-0040fbe66b'], tools='C'); a = load(CUR_X1); p = XP1(w, X1Model(w), st, bd, k)
        a.ProxyClient = lambda **kw: p; tele = []
        try: a.run_episode(w.episode(), telemetry=tele); exc = ''
        except Exception as e: exc = ' EXC=%s: %s' % (type(e).__name__, str(e)[:100])
        ep = [(e.get('outcome'), e.get('steps')) for e in tele if e.get('event') == 'episode']
        print('curX1 %-42s k=%d -> %s steps=%d calls=%d (after error=%d) episode=%s%s' % (label, k, w.verdict(), len(w.calls), len(p.requests), len(p.requests) - k, ep, exc))

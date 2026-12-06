"""Inference volume per live-shaped episode and what it implies for a 30-episode run under the recorded prices.
Prices (USD per 1M input/output tokens) are those recorded in notes/openrouter-model-selection-2026-12-03.md:
Haiku 5.5 0.10/0.50 (0.50/2.50 above 100k prompt tokens), GPT-6 Luna 0.10/0.50 (0.20/0.75 above 272k), Sonnet 5 2.00/10.00.
Tokens are NOT measured: input tokens = request bytes / {4 (low), 3 (high)}; output tokens = scripted reply bytes / 3.5
(low) or the requested max_tokens (high). The scripted model is terse and never repairs, so call counts are a floor.
Also: static prompt sizes, spend-control code facts, and reaction to a 403 'key limit exceeded' after k calls.
"""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from livefx import *
from common import SUB_X0, CUR_X0, CUR_X1, ident

PRICE = {'anthropic/claude-haiku-5.5': (0.10, 0.50, 100_000, 0.50, 2.50), 'openai/gpt-6-luna': (0.10, 0.50, 272_000, 0.20, 0.75),
         'anthropic/claude-sonnet-5': (2.00, 10.00, None, None, None)}
def cost(model, tin, tout):
    pi, po, thr, pi2, po2 = PRICE[model]
    if thr and tin > thr:
        pi, po = pi2, po2
    return (tin * pi + tout * po) / 1e6

print('## static sizes')
for label, path in (('subX0', SUB_X0), ('curX0', CUR_X0)):
    m = load(path)
    print(label, ident(path), '_PLANNER bytes=%d _ACTOR bytes=%d' % (len(m._PLANNER.encode()), len(m._ACTOR.encode())),
          'SPECIALIST_LIMIT=%d per episode' % m.InferenceModelPolicy.SPECIALIST_LIMIT, 'FAMILY refresh_interval(mixed)=%d' % m.FAMILY_SETTINGS['mixed_adaptive']['refresh_interval'])
m1 = load(CUR_X1)
print('curX1', ident(CUR_X1), 'INSTRUCTIONS bytes=%d' % len(m1.INSTRUCTIONS.encode()), 'SPECIALIST_LIMIT=%d per episode' % m1.InferenceModelPolicy.SPECIALIST_LIMIT)
w = LiveWorld(tasks()['t-0040fbe66b'], tools='C')
print('live-shaped tool list bytes=%d (sent in every X0 planner/actor request and every X1 snapshot)' % len(json.dumps(w.tools).encode()))
for label, path in (('subX0', SUB_X0), ('curX0', CUR_X0), ('curX1', CUR_X1)):
    src = open(path).read()
    uses = [i + 1 for i, l in enumerate(src.splitlines()) if re.search(r'reported_cost_usd|self\.cost\b|models\.cost', l)]
    print('%s lines touching accumulated cost: %s' % (label, uses))

T = tasks()
ORDER = ['t-0040fbe66b', 't-0040fbe66b/nofit', 't-3254025544', 't-dea5de2a48', 't-9bcd8e8a37', 't-b47de9595e', 't-43bc201724', 't-cfa0144fb0', 't-a9bf915ffc']
for label, path, runner in (('subX0', SUB_X0, run_x0), ('curX1', CUR_X1, run_x1)):
    print('\n## %s: per-episode inference volume (live-shaped worlds, tools C, live replies)' % label)
    tot = {'calls': 0, 'son': 0, 'lo': 0.0, 'hi': 0.0, 'bytes': 0}
    for k in ORDER:
        w = LiveWorld(T[k], tools='C')
        r = runner(path, w)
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
        ctx = [e['bytes'] for e in r.tele if e.get('event') == 'context']
        print('%-20s %-24s steps=%2d calls=%2d sonnet=%d req_bytes total=%7d max=%6d mean=%6d out_bytes(planner) mean=%5d  est $%.4f-%.4f%s' % (
            k, w.verdict()[:24], len(w.calls), len(reqs), son, sum(q[2] for q in reqs), maxin, sum(q[2] for q in reqs) // max(1, len(reqs)),
            sum(outs) // max(1, len(outs)), lo, hi, ('  context bytes first/last=%d/%d' % (ctx[0], ctx[-1])) if ctx else ''))
        tot['calls'] += len(reqs); tot['son'] += son; tot['lo'] += lo; tot['hi'] += hi; tot['bytes'] += sum(q[2] for q in reqs)
    n = len(ORDER)
    print('MEAN per episode: calls=%.1f sonnet=%.1f est $%.4f-%.4f  => 30 episodes: calls=%d sonnet=%d est $%.2f-%.2f (cap $2 per run)' % (
        tot['calls'] / n, tot['son'] / n, tot['lo'] / n, tot['hi'] / n, 30 * tot['calls'] / n, 30 * tot['son'] / n, 30 * tot['lo'] / n, 30 * tot['hi'] / n))
    sonnet_only = [cost('anthropic/claude-sonnet-5', b / 4, 2500) for b in (60_000, 90_000)]
    print('Sonnet allowance alone: 2/episode x 30 = 60 calls; at 60-90 KB request and 2,500 output tokens each => $%.2f-$%.2f per run' % (60 * sonnet_only[0], 60 * sonnet_only[1]))

print('\n## live record arithmetic (runs.json): mean cost per reported inference call')
for cost_usd, calls in ((2.113689725, 172), (2.0850983, 191)):
    h = cost('anthropic/claude-haiku-5.5', 25000, 2000); so = cost('anthropic/claude-sonnet-5', 25000, 2500)
    print('  $%.3f / %d calls = $%.4f per call = %.1fx a Haiku call of 25k input + 2k output tokens ($%.4f); a Sonnet call of 25k + 2.5k costs $%.4f. If the rest were such Haiku calls, ~%.0f of the %d calls were Sonnet-sized.' % (
        cost_usd, calls, cost_usd / calls, (cost_usd / calls) / h, h, so, (cost_usd - calls * h) / (so - h), calls))

print('\n## reaction to key exhaustion: proxy answers 403 "key limit exceeded" to every inference call after call k (router task)')
for k in (0, 3, 8):
    w = LiveWorld(T['t-0040fbe66b'], tools='C'); r = run_x0(SUB_X0, w, exhaust_after=k)
    print('subX0 k=%d -> %s steps=%d inference calls=%d (after exhaustion=%d) episode=%s' % (k, w.verdict(), len(w.calls), len(r.proxy.requests), max(0, len(r.proxy.requests) - k), [(e.get('outcome'), e.get('step')) for e in r.tele if e['event'] == 'episode']))
    w = LiveWorld(T['t-0040fbe66b'], tools='C'); r = run_x1(CUR_X1, w, exhaust_after=k)
    print('curX1 k=%d -> %s steps=%d inference calls=%d (after exhaustion=%d) episode=%s' % (k, w.verdict(), len(w.calls), len(r.proxy.requests), max(0, len(r.proxy.requests) - k), [(e.get('outcome'), e.get('steps')) for e in r.tele if e.get('event') == 'episode']))

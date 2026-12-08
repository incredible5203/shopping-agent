"""D1: resources from REAL usage (run3/calls.jsonl) and a measured run estimate for X0 v21 / X1 v20.
(1) real per-call tokens, cost, finish=length and cap headroom by engine, model and purpose;
(2) bytes->prompt-token calibration per model and request shape from the same real calls;
(3) offline end-to-end call mix: every one of the 30 public goals in the r16 LiveWorld with the honest scripted
    responders (no recorded output), request bytes per call;
(4) estimate = call mix x calibrated prompt tokens x measured real output tokens x real per-token prices; shopper
    spend excluded. Scenarios add the measured real first-stage overhead and raised output caps."""
import collections, json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C

rows = C.all_rows()
short = lambda m: m.split('/')[-1]


def purpose(row):
    req = row['request']
    if req.get('tools'):
        return 'actor(tools)'
    return 'json'


print('## R1 real calls (run3) by engine/model/purpose: n | prompt tok sum, mean | out tok sum, mean, max | cap | finish=length | cost sum, mean')
agg = collections.defaultdict(list)
for r in rows:
    if r.get('capped') or not isinstance(r.get('response'), dict) or 'usage' not in r['response']:
        continue
    slot = r['episode'].split(':')[0]
    agg[(slot, short(r['model']), purpose(r))].append(r)
price = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, 0.0])
for key in sorted(agg):
    rs = agg[key]
    pin = [r['response']['usage']['prompt_tokens'] for r in rs]
    out = [r['response']['usage']['completion_tokens'] for r in rs]
    cost = [r['response']['usage']['cost'] for r in rs]
    caps = sorted({r['request'].get('max_tokens') for r in rs})
    nlen = sum(r['response']['choices'][0].get('finish_reason') == 'length' for r in rs)
    if key[0] in ('X0', 'X1'):
        print(f'   {key[0]} {key[1]:<16} {key[2]:<13} n={len(rs):>2} | in {sum(pin):>7} {st.mean(pin):>8.0f} | out {sum(out):>6} {st.mean(out):>6.0f} {max(out):>5} | cap {caps} | length {nlen}/{len(rs)} | ${sum(cost):.4f} ${st.mean(cost):.4f}')
    for r in rs:
        u = r['response']['usage']
        d = u.get('cost_details') or {}
        p = price[short(r['model'])]
        p[0] += u['prompt_tokens']; p[1] += u['completion_tokens']
        p[2] += d.get('upstream_inference_prompt_cost', 0) or 0; p[3] += d.get('upstream_inference_completions_cost', 0) or 0; p[4] += u['cost']
print('\n   per-token prices derived from cost_details (USD per 1M tokens):')
PRICE = {}
for m, (ti, to, ci, co, c) in sorted(price.items()):
    PRICE[m] = (ci / ti * 1e6 if ti else 0, co / to * 1e6 if to else 0)
    print(f'   {m:<16} in ${PRICE[m][0]:.3f}/M out ${PRICE[m][1]:.3f}/M (calls total ${c:.4f})')

print('\n## R2 truncation across all six engines in run3: finish=length by model and cap')
tl = collections.defaultdict(lambda: [0, 0, set()])
for r in rows:
    b = r.get('response') or {}
    if r.get('capped') or not b.get('choices'):
        continue
    t = tl[(r['episode'].split(':')[0], short(r['model']))]
    t[0] += 1; t[1] += b['choices'][0].get('finish_reason') == 'length'; t[2].add(r['request'].get('max_tokens'))
for k in sorted(tl):
    print(f'   {k[0]} {k[1]:<16} length {tl[k][1]}/{tl[k][0]} cap {sorted(tl[k][2])}')
ok_out = collections.defaultdict(list)
for r in rows:
    b = r.get('response') or {}
    if r['episode'][:2] in ('X0', 'X1') and b.get('choices') and b['choices'][0].get('finish_reason') != 'length' and 'usage' in b:
        ok_out[(r['episode'][:2], short(r['model']), purpose(r))].append(b['usage']['completion_tokens'] / r['request']['max_tokens'])
print('   headroom of non-truncated X0/X1 calls (completion/max_tokens):', {f'{k[0]} {k[1]} {k[2]}': f'max {max(v):.0%} mean {st.mean(v):.0%}' for k, v in sorted(ok_out.items())})

print('\n## R3 bytes->prompt-token calibration from the same real calls (request JSON bytes / prompt tokens)')
CAL = {}
cal = collections.defaultdict(list)
for r in rows:
    b = r.get('response') or {}
    if r.get('capped') or 'usage' not in b:
        continue
    cal[(r['episode'][:2], short(r['model']), purpose(r))].append((len(json.dumps(r['request'], ensure_ascii=False).encode()), b['usage']['prompt_tokens']))
for k, v in sorted(cal.items()):
    if k[0] in ('X0', 'X1'):
        ratio = sum(b for b, t in v) / sum(t for b, t in v)
        CAL[k] = ratio
        print(f'   {k[0]} {k[1]:<16} {k[2]:<13} bytes/token {ratio:.2f} (n={len(v)})')


def bpt(slot, model, shape):
    key = (slot, model, 'actor(tools)' if shape == 'tools' else 'json')
    if key in CAL:
        return CAL[key]
    same = [v for k, v in CAL.items() if k[0] == slot and k[1] == model]
    return same[0] if same else st.mean(CAL.values())


OUT = {}
for k, v in agg.items():
    if k[0] in ('X0', 'X1'):
        good = [r['response']['usage']['completion_tokens'] for r in v if r['response']['choices'][0].get('finish_reason') != 'length']
        OUT[k] = st.mean(good) if good else None
print('   measured mean output tokens of non-truncated real calls:', {f'{k[0]} {k[1]} {k[2]}': (round(v) if v else None) for k, v in sorted(OUT.items())})


def out_tokens(slot, model, shape, cap):
    v = OUT.get((slot, model, 'actor(tools)' if shape == 'tools' else 'json'))
    if v is None:  # Sonnet X0: every real call was truncated at the cap
        return cap
    return min(v, cap)


print('\n## R4 offline end-to-end call mix: 30 public goals, r16 LiveWorld, honest scripted responders, delivered bytes')
import b1_x0_chain as B
import b3_x1_chain as X1B
mix = {}
for slot, path in (('X0', C.X0), ('X1', C.X1)):
    eps = []
    for task in sorted(C.r16.GOAL_SPECS):
        if slot == 'X0':
            res = C.run(path, task, lambda w: C.Hybrid(w, [], fallback=B.GatedFallback(w, 'replace', open_=True)), trace=False)
        else:
            res = C.run(path, task, lambda w: C.Hybrid(w, [], fallback=X1B.Gate(w, open_=True)), trace=False)
        calls = [(e['model'], e['shape'], e['bytes'], e['max_tokens']) for e in res.proxy.log]
        eps.append((task, res.verdict.category, calls))
    mix[slot] = eps
    cats = collections.Counter(v for _, v, _ in eps)
    n = [len(c) for _, _, c in eps]
    by = collections.Counter((m, s) for _, _, c in eps for m, s, _, _ in c)
    print(f'   {slot}: verdicts {dict(cats)} | calls/episode mean {st.mean(n):.1f} max {max(n)} | per 30: {dict(by)}')
    byb = collections.defaultdict(list)
    for _, _, c in eps:
        for m, s, b, mt in c:
            byb[(m, s)].append(b)
    print('      request bytes mean/max by model,shape:', {f'{m} {s}': (round(st.mean(v)), max(v)) for (m, s), v in byb.items()})

print('\n## R5 measured-run estimate per 30 episodes (inference only; shopper excluded)')


def episode_cost(slot, calls, sonnet_cap=2500, sonnet_out=None):
    total = 0.0
    sonnet = 0
    for m, s, b, mt in calls:
        pin = b / bpt(slot, m, s)
        cap = mt if m != 'claude-sonnet-5' else sonnet_cap
        out = out_tokens(slot, m, s, cap) if not (m == 'claude-sonnet-5' and sonnet_out) else min(sonnet_out, cap)
        pi, po = PRICE[m]
        total += (pin * pi + out * po) / 1e6
        sonnet += m == 'claude-sonnet-5'
    return total, sonnet


REAL_FIRST = {}
for slot in ('X0', 'X1'):
    per = collections.defaultdict(float)
    for r in rows:
        if r['episode'].startswith(slot) and not r.get('capped') and isinstance(r.get('response'), dict) and 'usage' in r['response']:
            per[r['episode']] += r['response']['usage']['cost']
    REAL_FIRST[slot] = per
    print(f'   real recorded spend per episode {slot}:', {k.split(":")[1]: round(v, 4) for k, v in per.items()})

for slot in ('X0', 'X1'):
    costs = [episode_cost(slot, c) for _, _, c in mix[slot]]
    clean = sum(c for c, _ in costs)
    son = sum(s for _, s in costs)
    print(f'   {slot} clean scripted path (all 30 goals): ${clean:.2f} per run, mean ${clean / 30:.4f}/episode, Sonnet calls {son}')
    for cap, need in ((2500, None), (4000, 4000), (5000, 5000), (8000, 8000)):
        if slot == 'X0':
            c2 = sum(episode_cost(slot, c, sonnet_cap=cap, sonnet_out=need)[0] for _, _, c in mix[slot])
            print(f'      X0 Sonnet cap {cap} (Sonnet output = {need or "measured: cap"}): ${c2:.2f} per run')
    first = REAL_FIRST[slot]
    mean_first = st.mean(first.values()) if slot == 'X1' else st.mean([v for k, v in first.items() if 'fc0b' not in k])
    print(f'   {slot} + measured real first-stage overhead (${mean_first:.4f}/episode, one failed compile round incl. Sonnet): ${clean + 30 * mean_first:.2f} per run')
x0s = [r['response']['usage'] for r in rows if r['episode'].startswith('X0') and short(r['model']) == 'claude-sonnet-5' and isinstance(r.get('response'), dict) and 'usage' in r['response']]
print('   X0 real Sonnet call: prompt %d tokens, cost $%.4f at 2500 output; SPECIALIST_LIMIT=2 per episode' % (st.mean(u['prompt_tokens'] for u in x0s), st.mean(u['cost'] for u in x0s)))

print('\n## R6 X0 sensitivity and SPECIALIST_LIMIT-bounded first-stage overhead')
sc = collections.Counter(sum(m == 'claude-sonnet-5' for m, _, _, _ in c) for _, _, c in mix['X0'])
print('   clean-path Sonnet calls per episode (count of episodes):', dict(sorted(sc.items())))
son_bytes = [b for _, _, c in mix['X0'] for m, s, b, _ in c if m == 'claude-sonnet-5']
son_in = st.mean(son_bytes) / bpt('X0', 'claude-sonnet-5', 'json') * PRICE['claude-sonnet-5'][0] / 1e6
clean = sum(episode_cost('X0', c)[0] for _, _, c in mix['X0'])
non_sonnet = clean - len(son_bytes) * (son_in + 2500 * PRICE['claude-sonnet-5'][1] / 1e6)
for out in (0, 1000, 1350, 2500, 4000, 5000):
    print(f'   Sonnet interpretation output {out:>4} tokens -> clean run ${non_sonnet + len(son_bytes) * (son_in + out * PRICE["claude-sonnet-5"][1] / 1e6):.2f}')
haiku_fail = st.mean(r['response']['usage']['cost'] for r in rows if r['episode'].startswith('X0') and r['call'] == 1 and isinstance(r.get('response'), dict) and 'usage' in r['response'])
sonnet_rep = st.mean(u['cost'] for u in x0s)
haiku_interp = st.mean(b for _, _, c in mix['X0'] for m, s, b, _ in c if m == 'claude-haiku-5.5' and s == 'json') / bpt('X0', 'claude-haiku-5.5', 'json') * PRICE['claude-haiku-5.5'][0] / 1e6 + OUT[('X0', 'claude-haiku-5.5', 'json')] * PRICE['claude-haiku-5.5'][1] / 1e6
extra = sum(haiku_fail + (sonnet_rep if k < 2 else sonnet_rep - (son_in + 2500 * PRICE['claude-sonnet-5'][1] / 1e6) + haiku_interp) for k in (sum(m == 'claude-sonnet-5' for m, _, _, _ in c) for _, _, c in mix['X0']))
print(f'   one real failed first compile per episode (Haiku fail ${haiku_fail:.4f} + Sonnet repair ${sonnet_rep:.4f}, bounded by SPECIALIST_LIMIT=2): +${extra:.2f} -> ${clean + extra:.2f} per run')

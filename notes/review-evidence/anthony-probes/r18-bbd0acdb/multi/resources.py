"""s4 resources: real usage from calls.jsonl (REAL) + offline call mix (SCRIPTED) -> per-episode / per-run estimate."""
import collections, copy, json, sys
sys.path.insert(0, '/tmp/oro-private-test-deps')
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L  # noqa
import test_six_candidate_r16_multi_live_acceptance as T  # noqa
import chain as C  # noqa

REC = C.REC
rows = []
for run in ('run1', 'run2', 'run3'):
    for line in open(REC + run + '/calls.jsonl'):
        r = json.loads(line)
        if r.get('capped'):
            continue
        r['run'] = run
        rows.append(r)

print('== A. REAL usage of every recorded call (all engines), finish=length rate')
agg = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0, 0])
for r in rows:
    slot = r['episode'].split(':')[0]
    resp = r.get('response') or {}
    u = resp.get('usage') or {}
    ch = (resp.get('choices') or [{}])[0]
    k = (slot, r['model'].split('/')[-1], r['request'].get('max_tokens'))
    a = agg[k]
    a[0] += 1; a[1] += u.get('prompt_tokens', 0); a[2] += u.get('completion_tokens', 0); a[3] += float(u.get('cost') or r.get('cost') or 0)
    a[4] += ch.get('finish_reason') == 'length'; a[5] += len(json.dumps(r['request']['messages'], ensure_ascii=False))
print('  slot model max_tokens | calls | in_tok(avg) | out_tok(avg) | cost total / per call | finish=length | prompt chars per in-token')
for k in sorted(agg):
    n, i, o, c, ln, chars = agg[k]
    print('  %s %-18s %5s | %2d | %6.0f | %6.0f | $%.5f / $%.5f | %d/%d | %.2f' % (k[0], k[1], k[2], n, i / n, o / n, c, c / n, ln, n, chars / max(i, 1)))

print('\n== B. per-model token prices fitted from REAL usage (least squares, cost = a*in + b*out)')
price = {}
for model in sorted({r['model'] for r in rows}):
    xs = [((r['response'].get('usage') or {}).get('prompt_tokens', 0), (r['response'].get('usage') or {}).get('completion_tokens', 0), float((r['response'].get('usage') or {}).get('cost') or 0)) for r in rows if r['model'] == model]
    s11 = sum(i * i for i, o, c in xs); s12 = sum(i * o for i, o, c in xs); s22 = sum(o * o for i, o, c in xs)
    b1 = sum(i * c for i, o, c in xs); b2 = sum(o * c for i, o, c in xs)
    det = s11 * s22 - s12 * s12
    a, b = (b1 * s22 - b2 * s12) / det, (s11 * b2 - s12 * b1) / det
    resid = max(abs(a * i + b * o - c) for i, o, c in xs)
    price[model] = (a, b)
    print('  %-28s n=%2d  in=$%.3f/Mtok  out=$%.3f/Mtok  max residual $%.6f' % (model, len(xs), a * 1e6, b * 1e6, resid))

print('\n== C. MULTI compile calls only (REAL): by engine and model')
for slot in ('M0', 'M1'):
    for model in ('anthropic/claude-haiku-5.5', 'openai/gpt-6-luna'):
        xs = [r for r in rows if r['episode'].startswith(slot) and r['model'] == model]
        u = [r['response']['usage'] for r in xs]
        print('  %s %-26s calls=%d in=%s out=%s cost=%s finish=%s' % (slot, model, len(xs), [x['prompt_tokens'] for x in u], [x['completion_tokens'] for x in u],
              ['%.5f' % float(x['cost']) for x in u], [r['response']['choices'][0]['finish_reason'] for r in xs]))
    ep = collections.defaultdict(float)
    for r in rows:
        if r['episode'].startswith(slot):
            ep[r['episode']] += float(r['response']['usage']['cost'])
    print('  %s cost per (failed) episode: %s' % (slot, {k.split(':')[1]: round(v, 5) for k, v in ep.items()}))

print('\n== D. offline call mix (SCRIPTED responders) on the delivered bytes: honest controls and the chain runs that reached a purchase')
multi = [r for r in rows if r['episode'][:2] in ('M0', 'M1') and (r.get('response') or {}).get('usage')]
ratio = {m: sum(len(json.dumps(r['request']['messages'], ensure_ascii=False)) for r in multi if r['model'] == m) /
         sum(r['response']['usage']['prompt_tokens'] for r in multi if r['model'] == m) for m in ('anthropic/claude-haiku-5.5', 'openai/gpt-6-luna')}
print('  chars per prompt token (MULTI compile, REAL):', {k.split('/')[-1]: round(v, 2) for k, v in ratio.items()})


def mix(engine, task, contract):
    world = L.LiveWorld(task)
    module = L.load_engine(engine, path=C.ENG[engine])
    resp = C.Chain(world, engine, contract)
    res = L.run_engine(module, world, resp, watchdog=90)
    out = []
    for p in res.proxy.requests:
        sysm = p['messages'][0]['content']
        purpose = 'compile' if sysm.startswith('Extract') else 'relate' if sysm.startswith('Interpret an actually') else 'interpret'
        chars = len(json.dumps(p['messages'], ensure_ascii=False))
        out.append((purpose, p['model'], p['max_tokens'], chars))
    return res.verdict.as_dict()['category'], len(world.calls), out


def chain_terminal(engine, task, model_tag):
    row = [r for r in C.recorded()[(engine, task)] if model_tag in r['model']][0]
    c = json.loads(row['response']['choices'][0]['message']['content']); w = L.LiveWorld(task)
    for name in C.CHAINS[engine]:
        if C.NORMS[name](c, w, engine):
            res = C.run(engine, task, copy.deepcopy(c))
            if res['verdict'].get('category') == 'correct':
                return c
    return None


samples = []
for engine in ('M0', 'M1'):
    for task in C.GOALS:
        w = L.LiveWorld(task)
        samples.append(('control', engine, task, mix(engine, task, T.honest_contract(w, engine))))
for engine, task, tag in (('M0', 't-0040fbe66b', 'haiku'), ('M0', 't-0040fbe66b', 'luna'), ('M0', 't-20fcb00ff0', 'haiku'), ('M0', 't-20fcb00ff0', 'luna')):
    c = chain_terminal(engine, task, tag)
    if c:
        samples.append(('chain-' + tag, engine, task, mix(engine, task, c)))
per = collections.defaultdict(list)
for kind, engine, task, (cat, wc, calls) in samples:
    purposes = collections.Counter(p for p, m, mt, ch in calls)
    print('  %-12s %s %s verdict=%s world=%d inference=%d %s' % (kind, engine, task, cat, wc, len(calls), dict(purposes)))
    for p, m, mt, ch in calls:
        per[(engine, p, m)].append(ch)
print('\n  request chars per call by engine/purpose/model (SCRIPTED run): mean (min-max)')
for k in sorted(per):
    v = per[k]
    print('   ', k, '%.0f (%d-%d) n=%d' % (sum(v) / len(v), min(v), max(v), len(v)))

print('\n== E. estimate: cost per episode if the first stage passed (shopper spend excluded)')
h, lu = 'anthropic/claude-haiku-5.5', 'openai/gpt-6-luna'
for engine in ('M0', 'M1'):
    comp = [r for r in rows if r['episode'].startswith(engine) and r['model'] == h]
    comp_cost = sum(float(r['response']['usage']['cost']) for r in comp) / len(comp)
    luna = [r for r in rows if r['episode'].startswith(engine) and r['model'] == lu]
    luna_cost = sum(float(r['response']['usage']['cost']) for r in luna) / len(luna)
    rel = per.get((engine, 'relate', h), []) + per.get((engine, 'interpret', h), [])
    n_rel = len(rel) / max(1, len([s for s in samples if s[1] == engine]))
    in_tok = (sum(rel) / len(rel)) / ratio[h] if rel else 0
    a, b = price[h]
    lo, hi = a * in_tok + b * 200, a * in_tok + b * 1200
    for label, extra in (('compile ok first call', 0), ('+1 validator-guided repair (same model)', comp_cost), ('+Luna fallback (current cross-model)', luna_cost)):
        ep_lo = comp_cost + extra + n_rel * lo
        ep_hi = comp_cost + extra + n_rel * hi
        print('  %s %-42s compile=$%.5f relate/interpret calls/ep=%.1f est in_tok=%.0f per-call $%.5f-$%.5f => episode $%.4f-$%.4f, 30 eps $%.3f-$%.3f (cap $2.00)'
              % (engine, label, comp_cost, n_rel, in_tok, lo, hi, ep_lo, ep_hi, 30 * ep_lo, 30 * ep_hi))
    print('  %s repair cost per episode (one same-model compile repair): ~$%.5f ; the current cross-model attempt costs ~$%.5f' % (engine, comp_cost, luna_cost))

"""Part 1D: v11's reply classifiers over every race-49/50 reply (all agents), by template class; and over the replies
to order-stage approval-like messages (any agent), where v11 acts on them (code_gate / gate: HOLD_REPLY, deferred(),
CONFUSED_REPLY -> ask_plain re-ask, YES_REPLY)."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import pickle, re, collections, agents, replies as R
m11 = agents.load('v11'); ep = agents.episode(m11, [('x','',1,[])])
APPROVAL = re.compile(r"shall i (go ahead|place|proceed|order|check ?out|buy|complete)|ok(ay)? (for me )?to (order|proceed|place|buy|check)|"
                      r"before i (place|order|check ?out|buy|complete)|confirm|approv|happy for me to|go ahead|proceed with|place (the|this|your) order|"
                      r"ready to (order|check|buy)|do you want me to (order|buy|place|check)|would you like me to (order|buy|place|check)", re.I)
def hits(a):
    return dict(HOLD=bool(re.search(m11.HOLD_REPLY, a, re.I)), CONF=bool(re.search(m11.CONFUSED_REPLY, a, re.I)),
                DEFER=ep.deferred(a), YES=bool(re.search(m11.YES_REPLY, a, re.I)))
for race in (49, 50):
    eps = pickle.load(open(f'data/qa{race}.pkl', 'rb')); T = R.template_table(eps)
    print(f'===== race {race}')
    # template level
    tcount = collections.Counter(m['a'] for e in eps for m in e['msgs'])
    for k in ('confused', 'pacing', 'nopref', 'ack'):
        ts = [a for a, c in T.items() if c == k]
        if not ts: continue
        vol = sum(tcount[a] for a in ts)
        line = {}
        for h in ('HOLD', 'CONF', 'DEFER', 'YES'):
            tt = [a for a in ts if hits(a)[h]]
            line[h] = f'{len(tt)}/{len(ts)} templates, {sum(tcount[a] for a in tt)}/{vol} replies'
        print(f'  {k:9s}', line)
    for a in [a for a, c in T.items() if c == 'confused' and hits(a)['HOLD']]:
        print('     HOLD-matched confused template:', tcount[a], a[:110], '| CONFUSED_REPLY', hits(a)['CONF'])
    # approval-like messages (any agent)
    ap = [(e['agent'], m['q'], m['a'], m['cart_lines']) for e in eps for m in e['msgs'] if APPROVAL.search(m['q']) and m['cart_lines'] > 0]
    print(f'  approval-like messages with a non-empty cart: {len(ap)} (agents: {dict(collections.Counter(x[0] for x in ap).most_common(6))})')
    cls = collections.Counter()
    for ag, q, a, _ in ap:
        k = R.klass(a, q, T); h = hits(a)
        # v11 code_gate reading of the first reply: confused/deferred -> re-ask; else holds = HOLD or deferred
        if h['CONF'] or h['DEFER']: v = 're-ask (ask_plain)'
        elif h['HOLD']: v = 'hold (basket refused)'
        else: v = 'proceed'
        cls[(k, v)] += 1
    for kv, n in sorted(cls.items(), key=lambda x: -x[1]): print('    reply class / v11 reading:', kv, n)
    ex = collections.Counter(a for ag, q, a, _ in ap if R.klass(a, q, T) not in ('firm',))
    for a, n in ex.most_common(12): print('      ', n, a[:120], hits(a))

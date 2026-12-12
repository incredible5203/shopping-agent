"""(a) Choose/end procedure-message reserve: race-49/50 exposure and cost.
MEASURED: message limits per task (max messages sasu_v8 sent, both runs), field order-stage procedure messages,
request-specific pre-cart procedure messages (agents that execute choose-stage steps), and the share of passing
episodes whose last interview message gave the only reveal of a held need (what one fewer interview message removes).
INFERRED: which tasks a v8 brief would label 'choose'/'end' (brief model not run)."""
import sys, re, collections, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
GEN = re.compile(r"anything else .* must have|tell me only the ones that matter|anything more you need|do you need a particular", re.I)
TOTAL = re.compile(r"\btotal\b|comes to|altogether|cents\b", re.I)
APPROVE = re.compile(r"approv|go ahead|shall i|may i|okay to|ok to|all right to|place (?:the|this|your) order\?|ready to ship|do you approve|confirm", re.I)
def budget(limit, choose, order, end, order_reply, v8):
    """interview messages = limit - reserve - held (keep_messages, msgs_free); v0: reserve=order; v8: choose+max(order,end)"""
    reserve = min(choose + max(order, end), limit) if v8 else min(order, limit)
    again = order > 0 and order_reply
    held = 1 if again and (limit - reserve - 1) >= 2 else 0
    return max(0, limit - reserve - held), reserve, held
def table(path, choose_tasks, sensitivity=()):
    eps = dlg.episodes(path)
    by, vocab, held = dlg.vocab_held(eps)
    lim = {}; post = collections.defaultdict(lambda: collections.defaultdict(list))
    for e in eps:
        if e['missing']: continue
        n = len(e['msgs'])
        if e['agent'] == 'sasu_v8': lim[e['task']] = max(lim.get(e['task'], 0), n)
        for m in e['msgs']:
            if not m['q'] and not m['precart'] and e['agent'] != 'cruz':
                post[e['task']][e['agent']].append(m['text'])
    rows = {}
    for t in by:
        ags = post[t]
        order = len(ags) >= 3
        texts = [x for v in ags.values() for x in v]
        sub = ('total' if sum(bool(TOTAL.search(x)) for x in texts) * 2 > len(texts) else
               'approval' if sum(bool(APPROVE.search(x)) for x in texts) * 2 > len(texts) else 'tell') if order else ''
        ch = t in choose_tasks or t in sensitivity
        L = lim.get(t, 3)
        rep = sub == 'approval'
        v0 = budget(L, 0, int(order), 0, rep, False)
        v8 = budget(L, int(ch), int(order), 0, rep, True)
        rows[t] = dict(limit=L, order=sub, choose=ch, sens=t in sensitivity, v0=v0, v8=v8, delta=v0[0] - v8[0])
    return eps, by, held, rows
def last_unique(eps, held, agents):
    """P(passed and the last interview message gave the only reveal of a held need), by message limit"""
    c = collections.defaultdict(lambda: [0, 0, 0])
    for e in eps:
        if e['missing'] or e['agent'] not in agents: continue
        qs = [m for m in e['msgs'] if m['q'] and m['precart']]
        if not qs: continue
        H = held.get(e['task'], set())
        last = qs[-1]
        others = {p for m in e['msgs'] if m is not last for p in m.get('heard', [])}
        uniq = [p for p in last.get('heard', []) if p in H and p not in others]
        key = (len(e['msgs']))
        c[key][0] += 1; c[key][1] += bool(uniq) and e['passed']; c[key][2] += bool(uniq)
    return c
if __name__ == '__main__':
    R49 = {'t-005607be6e', 't-3927233f70', 't-9916b91430', 't-9f6dc8dd4f', 't-db59b4543a', 't-e237822c3b', 't-187b6ca423'}
    R50 = {'t-3e6ff5fc7f'}
    S50 = {'t-94ee49ff9c', 't-44dd20a1da'}
    for name, path, ch, sens in (('race49', D + 'c49.pkl', R49, ()), ('race50', D + 'c50.pkl', R50, S50)):
        eps, by, held, rows = table(path, ch, sens)
        lims = collections.Counter(r['limit'] for r in rows.values())
        orders = collections.Counter(r['order'] for r in rows.values() if r['order'])
        print(f'== {name}: tasks {len(rows)}; message limits {dict(sorted(lims.items()))}; order-stage procedure tasks {sum(orders.values())} {dict(orders)}')
        print(f'   choose-stage candidates (field-executed): {sorted(ch)}; sensitivity: {sorted(sens)}')
        for t, r in sorted(rows.items()):
            if r['choose'] or r['delta']:
                print(f"   {t} limit {r['limit']} order {r['order'] or '-':8s} choose {'S' if r['sens'] else 'Y'}  v0 interview/reserve/held {r['v0']}  v8 {r['v8']}  delta {r['delta']}")
        d = [r['delta'] for t, r in rows.items() if not r['sens']]
        ds = [r['delta'] for r in rows.values()]
        print(f'   interview messages lost per 90 tasks: {sum(d)} (with sensitivity tasks: {sum(ds)}); tasks exposed {sum(1 for x in d if x)} ({sum(1 for x in ds if x)})')
        for agents in (('sasu_v8',), ('train',), ('ORO8', 'WinWinWin', 'Tidewater', 'sasu_v8')):
            c = last_unique(eps, held, set(agents))
            if not c: continue
            tot = [sum(v[i] for v in c.values()) for i in range(3)]
            print(f'   {"+".join(agents)}: episodes {tot[0]}, last interview msg gave the only held reveal {tot[2]} ({tot[2]/tot[0]:.3f}); of those passed {tot[1]} ({tot[1]/tot[0]:.3f}); by #msgs ' +
                  ', '.join(f'{k}:{v[1]}/{v[0]}' for k, v in sorted(c.items())))
        # exposed-task specific: did sasu's last interview message give a unique held reveal on exposed tasks?
        ex = [t for t, r in rows.items() if r['delta']]
        for t in sorted(ex):
            out = []
            for e in by[t]:
                if e['agent'] in ('sasu_v8', 'train', 'silver'):
                    qs = [m for m in e['msgs'] if m['q'] and m['precart']]
                    last = qs[-1] if qs else None
                    others = {p for m in e['msgs'] if m is not last for p in m.get('heard', [])}
                    u = [p for p in (last or {}).get('heard', []) if p in held[t] and p not in others] if last else []
                    out.append(f"{e['agent']}{e['run']}:{'P' if e['passed'] else 'F'}{'*' if u else ''}")
            print('     ', t, 'held', sorted(held[t]), ' '.join(out))

def candidate_cost(path, tasks, agents=('sasu_v8', 'train', 'ORO8', 'WinWinWin', 'Tidewater', 'Star')):
    """on candidate tasks: episodes, passes, and passes whose last interview message gave the only reveal of a held need
    (the message a choose-stage reserve removes)"""
    eps = dlg.episodes(path); by, vocab, held = dlg.vocab_held(eps)
    c = collections.Counter()
    for t in tasks:
        for e in by.get(t, []):
            if e['agent'] not in agents: continue
            qs = [m for m in e['msgs'] if m['q'] and m['precart']]
            if not qs: continue
            last = qs[-1]
            others = {p for m in e['msgs'] if m is not last for p in m.get('heard', [])}
            u = [p for p in last.get('heard', []) if p in held[t] and p not in others]
            c['episodes'] += 1; c['passed'] += e['passed']; c['passed_with_unique_last_reveal'] += bool(u) and e['passed']
    return c
if __name__ == '__main__':
    C50 = ['t-6c758b487e', 't-a1d5911639', 't-7bcb89785d', 't-70212c00d7', 't-f60df63ace', 't-2ebf95137a', 't-3e6ff5fc7f']
    print('race50 candidates (StaffOnly/cruz + cruz "before I choose" openers):', dict(candidate_cost(D + 'c50.pkl', C50)))
    print('race49 candidates (silver-executed choose steps + cruz):', dict(candidate_cost(D + 'c49.pkl', sorted(['t-005607be6e', 't-3927233f70', 't-9916b91430', 't-9f6dc8dd4f', 't-db59b4543a', 't-e237822c3b', 't-187b6ca423', 't-126df47c1b']))))

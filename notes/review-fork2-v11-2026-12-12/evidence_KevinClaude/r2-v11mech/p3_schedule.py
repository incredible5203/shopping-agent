"""Part 3: question schedules on train v1's race-50 multi-item tasks (49 tasks, 98 train episodes).
Schedules from the code (one item per message; next_ask item order = (found>0, spent, plan order)):
  sasu  : width = list_pair 2, or list_last 3 when msgs_free <= 1 (agent.py:7364-7368)
  v0/v8/v11 : list_now = 1 while len(items) > 1 and coverage_short (msgs_free <= uncovered + 1) (v11:7974-7987,
          AST-identical to v0/v8), else as sasu. v8 = v11 for widths (v8 lead_first returns left[:1] at width 1, and
          A''s other effect is in the model-written plan ranking, not reconstructible).
  v11 + reserve r: msgs_free = M - r (keep_messages v11:2534-2542); r = 1 variant = a choose-stage message; with
          step_ask it may name one more label, read through the gate path (by_value) -> extra-question variant.
Race reply rule: a message reveals at most one held property, the first held label it names, with the field rate for
its (width, position) (round-1 posmodel table, race 50, all agents; re-run into data/r50_held_rerun.pkl).
Label ranking per item is a proxy (the plan is a model output): 'sasu-order' = labels in the order sasu_v8 asked them
(both runs), then train's; 'train-order' = train's first. Held sets = round-1 field-derived (heldS)."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc2-attr')
import pickle, collections, itertools, math
from shop import asked
RC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/'
eps = pickle.load(open(RC + 'rc2-attr/r50.pkl', 'rb'))
H = pickle.load(open(RC + 'r2-v11mech/data/r50_held_rerun.pkl', 'rb'))
heldS, shop_item = H['heldS'], H['shop_item']
multi = pickle.load(open(RC + 'rc1-data/r50_multi.pkl', 'rb'))
icount = pickle.load(open(RC + 'paired50/itemcount.pkl', 'rb'))
def held_for(t, ai):
    si = shop_item.get((t, ai))
    if si is None:
        for (t2, a2), s2 in shop_item.items():
            if t2 == t and a2.rstrip('s') == ai.rstrip('s'):
                si = s2; break
    return heldS.get((t, si), set()) if si else set()
# field reveal rates by (width, position of first held label)
RATE = {(1, 1): 280 / 350, (2, 1): (280 + 38) / (334 + 64), (2, 2): 133 / 208, (3, 1): (113 + 4 + 6) / (141 + 10 + 9),
        (3, 2): 43 / 88, (3, 3): 21 / 64}
def rate(w, k):
    if w >= 4:
        return {1: 0.85, 2: 0.53, 3: 0.41, 4: 0.33}.get(k, 0.13)
    return RATE.get((w, k), 0.0)
def simulate(policy, items, lanes, held, M, reserve=0, extra_gate=None):
    """Exact expectation over reveal outcomes. Returns (expected reveals, expected props named, expected held named,
    widths of the most likely path, probability that every held unit of the task is revealed)."""
    total = sum(len(held[n]) for n in items)
    def pick(used, found, spent, told):
        live = {n: [l for l in lanes[n] if l not in used[n] and l not in told[n]] for n in items}
        live = {n: v for n, v in live.items() if v}
        if not live:
            return None, []
        order = sorted(live, key=lambda n: (found[n] > 0, spent[n], items.index(n)))
        return order[0], live[order[0]]
    def rec(state, prob):
        used, found, spent, told, msg = state
        free = M - msg - reserve
        n, live = pick(used, found, spent, told)
        if free <= 0 or n is None:
            extra = 0.0
            if extra_gate is not None and n is not None:
                l = live[0]
                extra = extra_gate * rate(1, 1) if l in held[n] else 0.0
            return [(prob, 0, 0, 0, [], extra)]
        uncovered = [x for x in items if lanes[x] and spent[x] == 0]
        if policy == 'sasu':
            w = 3 if free <= 1 else 2
        else:
            w = 1 if (len(items) > 1 and uncovered and free <= len(uncovered) + 1) else (3 if free <= 1 else 2)
        labels = live[:w]
        hk = next((i for i, l in enumerate(labels) if l in held[n]), None)
        named_h = sum(1 for l in labels if l in held[n])
        p = rate(len(labels), hk + 1) if hk is not None else 0.0
        outs = []
        for ok, q in ((True, p), (False, 1 - p)):
            if q <= 0:
                continue
            u = {x: set(v) for x, v in used.items()}; f = dict(found); s_ = dict(spent); t = {x: set(v) for x, v in told.items()}
            s_[n] += 1
            if ok:
                f[n] += 1; t[n].add(labels[hk]); u[n].update(labels[:hk + 1])
            else:
                u[n].update(labels)
            for (pp, r, pr, hn, ws, ex) in rec((u, f, s_, t, msg + 1), prob * q):
                outs.append((pp, r + (1 if ok else 0), pr + len(labels), hn + named_h, [len(labels)] + ws, ex))
        return outs
    init = ({n: set() for n in items}, {n: 0 for n in items}, {n: 0 for n in items}, {n: set() for n in items}, 0)
    outs = rec(init, 1.0)
    exp_r = sum(p * (r + ex) for p, r, _, _, _, ex in outs)
    exp_p = sum(p * pr for p, _, pr, _, _, _ in outs)
    exp_h = sum(p * h for p, _, _, h, _, _ in outs)
    # all held heard: interview reveals reach the total, or the extra gate question supplies the last one
    p_all = sum(p * (1.0 if r >= total else (ex if r == total - 1 else 0.0)) for p, r, _, _, _, ex in outs) if total else 0.0
    ws = max(outs, key=lambda o: o[0])[4]
    return exp_r, exp_p, exp_h, ws, p_all
by_task = collections.defaultdict(list)
for e in eps:
    if e['task'] in multi:
        by_task[e['task']].append(e)
rows = []
for t, g in sorted(by_task.items()):
    tr = [e for e in g if e['agent'] == 'train']; sa = [e for e in g if e['agent'] == 'sasu_v8']
    if not tr:
        continue
    def labels_of(E):
        order, lanes = [], collections.defaultdict(list)
        for e in E:
            for m, r in e['pairs']:
                a = asked(m)
                if not a: continue
                props, it = a
                it = it.rstrip('s') if it.rstrip('s') in [x.rstrip('s') for x in order] else it
                key = next((x for x in order if x.rstrip('s') == it.rstrip('s')), it)
                if key not in order: order.append(key)
                for p in props:
                    if p not in lanes[key]: lanes[key].append(p)
        return order, lanes
    o_tr, l_tr = labels_of(tr); o_sa, l_sa = labels_of(sa)
    items = list(o_tr) + [x for x in o_sa if x not in [y.rstrip('s') for y in o_tr] and x not in o_tr]
    n_items = max(icount.get(t, len(items)), 2)
    items = items[:max(n_items, len(o_tr))]
    M = max([len(e['pairs']) for e in tr + sa] + [3])
    M = 3 if M >= 3 else M
    held = {n: held_for(t, n) for n in items}
    for proxy in ('sasu-order', 'train-order'):
        lanes = {}
        for n in items:
            a = l_sa.get(n, []) or next((v for k, v in l_sa.items() if k.rstrip('s') == n.rstrip('s')), [])
            b = l_tr.get(n, []) or next((v for k, v in l_tr.items() if k.rstrip('s') == n.rstrip('s')), [])
            lanes[n] = list(dict.fromkeys((a + b) if proxy == 'sasu-order' else (b + a)))
        for pol, res, xg in (('sasu', 0, None), ('v0=v8=v11 (reserve 0)', 0, None), ('v11 reserve 1', 1, None), ('v11 reserve 1 + step_ask (gate keep 0.70)', 1, 0.70)):
            r, p, h, ws, pa = simulate('sasu' if pol == 'sasu' else 'pd', items, lanes, held, M, res, xg)
            rows.append(dict(task=t, proxy=proxy, policy=pol, n_items=len(items), M=M, held=sum(len(held[n]) for n in items),
                             exp_reveals=r, exp_props=p, exp_held_named=h, widths=tuple(ws), n_train_eps=len(tr), p_all=pa))
pickle.dump(rows, open(RC + 'r2-v11mech/data/p3_rows.pkl', 'wb'))
for proxy in ('sasu-order', 'train-order'):
    print(f'== label ranking proxy: {proxy}')
    for pol in ('sasu', 'v0=v8=v11 (reserve 0)', 'v11 reserve 1', 'v11 reserve 1 + step_ask (gate keep 0.70)'):
        R = [x for x in rows if x['proxy'] == proxy and x['policy'] == pol]
        w = sum(x['n_train_eps'] for x in R)
        er = sum(x['exp_reveals'] * x['n_train_eps'] for x in R); ep_ = sum(x['exp_props'] * x['n_train_eps'] for x in R)
        eh = sum(x['exp_held_named'] * x['n_train_eps'] for x in R); hu = sum(x['held'] * x['n_train_eps'] for x in R)
        wc = collections.Counter(x['widths'] for x in R)
        pa = sum(x['p_all'] * x['n_train_eps'] for x in R)
        print(f'  {pol:42s} tasks {len(R)} eps {w}: props/ep {ep_ / w:.2f}; held units {hu}; held named {eh:.1f}; exp reveals {er:.1f}; exp eps hearing all held {pa:.1f}; widths {wc.most_common(4)}')
# task-level comparison sasu vs v11 (reserve 0), sasu-order proxy
for proxy in ('sasu-order', 'train-order'):
    a = {x['task']: x['exp_reveals'] for x in rows if x['proxy'] == proxy and x['policy'] == 'sasu'}
    b = {x['task']: x['exp_reveals'] for x in rows if x['proxy'] == proxy and x['policy'] == 'v0=v8=v11 (reserve 0)'}
    c = {x['task']: x['exp_reveals'] for x in rows if x['proxy'] == proxy and x['policy'] == 'v11 reserve 1'}
    better = sum(1 for k in a if a[k] > b[k] + 1e-9); worse = sum(1 for k in a if a[k] < b[k] - 1e-9)
    print(f'{proxy}: tasks where sasu schedule expects more reveals than v11 {better}, fewer {worse}, equal {len(a) - better - worse}; per-task mean diff {sum(a[k] - b[k] for k in a) / len(a):.3f}; v11 r1 vs r0 mean diff {sum(c[k] - b[k] for k in a) / len(a):.3f}')

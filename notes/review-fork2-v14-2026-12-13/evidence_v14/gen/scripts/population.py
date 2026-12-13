"""Q3: the population F1 acts on. For every placed order of every harvested agent (one race), the final-checkout
state is rebuilt with the agent's own unspelled+absorb (engine51, as field_silent.py), each run's own heard
requirements are installed, and for every (cart line, heard need of its item) pair silent_on's three parts are
computed: precondition (no same-named / bound key), v13's text test, F1's per-value facts-block test.
An independent check over the stored record says where the value is stated.
Usage (in a replay work dir with needs/parsed/eps pickles): python3 -I population.py RACE OUT.pkl"""
import sys
sys.dont_write_bytecode = True
import collections, os, pickle, re
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
RACE = int(sys.argv[1])
OUT = sys.argv[2]
NE = pickle.load(open(f'needs{RACE}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{RACE}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{RACE}.pkl', 'rb'))
ACC = collections.defaultdict(set)
MAXS = collections.defaultdict(int)
for e in EPS:
    b = e['body']
    if not b:
        continue
    MAXS[b['task_id']] = max(MAXS[b['task_id']], b['step_count'])
    if b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        continue
    if b['passed']:
        ACC[b['task_id']] |= set(E.cart_at(calls, k))
V = None


def init():
    global V
    V = E.Version('v14')


def home(task, item, secs_now):
    secs = NE[task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item:
        return next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
    if len(allsecs) == 1:
        return next(iter(allsecs))
    if len(secs) == 1:
        return secs[0]
    return None


def own(task, calls, upto, order):
    out = collections.defaultdict(list)
    for c in calls[:upto]:
        x = PARSED.get((task, c['reply'])) if c['reply'] else None
        if not x or x['ref']:
            continue
        h = home(task, x['item'], order)
        if h is None:
            continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[h]:
            out[h].append(need)
    return out


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', str(s).lower()).strip()


def where(m, ep, line, need):
    """Independent placement of the need's value in the stored record: which fields hold it (plain substring test
    on normalised text, and the agent's own _near_holds per field)."""
    prop, _, value = need.partition(':')
    value = m._bare_value(value).strip()
    rec = ep.full.get(line) or ep.rows.get(line) or {}
    blk = m._fact_block(rec) or {}
    blk_src = next((k for k, v in rec.items() if isinstance(v, dict) and {a: c for a, c in v.items() if isinstance(c, (str, int, float)) and not isinstance(c, bool)} == blk), None) if blk else None
    out = {'top_near': [], 'top_sub': [], 'blk_near': [], 'blk_sub': [], 'other_dict': [], 'lists': []}
    nv = norm(value)
    for k, v in rec.items():
        if isinstance(v, str):
            if m._near_holds(value, v):
                out['top_near'].append(k)
            if nv and re.search(r'(?<![a-z0-9])' + re.escape(nv) + r'(?![a-z0-9])', norm(v)):
                out['top_sub'].append(k)
        elif isinstance(v, dict) and k != blk_src:
            if any(nv and nv in norm(x) for x in v.values()):
                out['other_dict'].append(k)
        elif isinstance(v, list):
            if any(nv and nv in norm(x) for x in v):
                out['lists'].append(k)
    for k, v in blk.items():
        if m._near_holds(value, str(v)):
            out['blk_near'].append(k)
        if nv and re.search(r'(?<![a-z0-9])' + re.escape(nv) + r'(?![a-z0-9])', norm(v)):
            out['blk_sub'].append(k)
    out['blk_src'] = blk_src
    out['blk_keys'] = sorted(blk)
    out['in_full'] = line in ep.full
    out['top_text_len'] = sum(len(v) for v in rec.values() if isinstance(v, str))
    return out


def work(e):
    b = e['body']
    t = b['task_id']
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        return []
    cart = E.cart_at(calls, k)
    if not cart:
        return []
    m = V.m
    try:
        keys, ep0 = E.keys_for(V, calls, k)
        secs = {line: (E.section_of(ep0, line) or '') for line in cart}
        order = list(dict.fromkeys(secs.values()))
        src = own(t, calls, k, order)
        items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
        if not any(mu for _, _, _, mu in items):
            return []
        ep, store = E.build(V, calls, k, items, keys=keys)
        E.set_cart(ep, cart, 0)
        owned = ep.line_items()
    except Exception as ex:
        return [('ERR', t, str(ex)[:100])]
    rows = []
    for line in cart:
        number = owned.get(line, 0)
        if not number:
            continue
        for owner, need in ep.needs_now():
            if owner != number or ':' not in need:
                continue
            prop, _, value = need.partition(':')
            value = m._bare_value(value).strip()
            try:
                strict = bool(ep.need_holds(line, need, True))
                pp = bool(ep.prop_pairs(line, prop.strip()))
                bp = bool(ep.bound_pairs(line, prop.strip(), value)) if value else False
                rec = ep.full.get(line) or ep.rows.get(line) or {}
                text = ' '.join(str(v) for kk, v in rec.items() if isinstance(v, str))
                text_hit = m._near_holds(value, text) if value else False
                blk_hit = any(m._near_holds(value, str(v)) for v in (m._fact_block(rec) or {}).values()) if value else False
                pre = bool(value) and not pp and not bp
                s13 = pre and not text_hit
                s14 = s13 and not blk_hit
                agent14 = bool(ep.silent_on(line, need))
                w = where(m, ep, line, need)
            except Exception as ex:
                rows.append(('ERR', t, str(ex)[:100]))
                continue
            rows.append(dict(race=RACE, family=b['family'], task=t, agent=e['agent'], run=e['run'], eid=e['eid'],
                             passed=bool(b['passed']), line=line, accepted=line in ACC[t], need=need, strict=strict,
                             pp=pp, bp=bp, pre=pre, text_hit=text_hit, blk_hit=blk_hit, s13=s13, s14=s14,
                             agent14=agent14, where=w))
    return rows


if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    allrows = []
    errs = 0
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            for x in r:
                if isinstance(x, tuple):
                    errs += 1
                else:
                    allrows.append(x)
    pickle.dump(allrows, open(OUT, 'wb'))
    print(f'race {RACE}: placed orders {len(todo)}, (line, heard need) pairs {len(allrows)}, errors {errs}')

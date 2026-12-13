"""Q3/Q4 wider population: every READ listing of a task (all episodes fed into one agent state, v14's own
unspelled+absorb), against every heard need of its section. For each (listing, need): strictly held, silent_on
precondition, v13 text test, F1 block test, and the block key(s) F1 matched, with whether the key shares a word with
the shopper's property. Usage (in a replay work dir): python3 -I listing_pop.py RACE OUT.pkl"""
import sys
sys.dont_write_bytecode = True
import collections, pickle, re
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
RACE = int(sys.argv[1])
OUT = sys.argv[2]
_, PARSED, _ = pickle.load(open(f'parsed{RACE}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{RACE}.pkl', 'rb'))
BYT = collections.defaultdict(list)
for e in EPS:
    if e['body']:
        BYT[e['body']['task_id']].append(e['body'])
NE = pickle.load(open(f'needs{RACE}.pkl', 'rb'))
NEEDS = collections.defaultdict(set)
for (t, r), x in PARSED.items():
    if not x['ref']:
        item = x['item']
        if item is None and t in NE and len(NE[t]['sections'] or []) == 1:
            item = NE[t]['sections'][0].lower()
        NEEDS[t].add((item, f"{x['prop']}: {x['value']}"))
V = None


def init():
    global V
    V = E.Version('v14')


def words(s):
    return {w[:5] for w in re.findall(r'[a-z0-9]+', re.sub(r'([a-z])([A-Z])', r'\1 \2', str(s)).lower()) if len(w) >= 3}


def work(task):
    m = V.m
    bodies = BYT[task]
    allcalls = []
    for b in bodies:
        allcalls += E.calls_of(b)
    ep, _ = V.loom(allcalls, 60)
    pk, sk = E.infer_keys(ep, None) if False else (None, None)
    for b in bodies:
        calls = E.calls_of(b)
        E.feed(ep, calls, len(calls))
    ep.price_key, ep.stock_key = E.infer_keys(ep, None)
    secs = {i: (E.section_of(ep, i) or '').lower() for i in ep.full}
    out = []
    for item, need in sorted(NEEDS[task], key=str):
        sec_ids = [i for i, s in secs.items() if item is None or s == item or s.startswith(item) or item.startswith(s)]
        if item is None and len(set(secs.values())) > 1:
            continue
        ep.items = [m.Item(item or 'x', item or '', 1, [need])]
        ep.__dict__.pop('bindings', None)
        prop, _, value = need.partition(':')
        value = m._bare_value(value).strip()
        for i in sec_ids:
            try:
                strict = bool(ep.need_holds(i, need, True))
                pp = bool(ep.prop_pairs(i, prop.strip()))
                bp = bool(ep.bound_pairs(i, prop.strip(), value)) if value else False
                rec = ep.full.get(i) or {}
                text = ' '.join(str(v) for k, v in rec.items() if isinstance(v, str))
                th = m._near_holds(value, text) if value else False
                blk = m._fact_block(rec) or {}
                keys = [k for k, v in blk.items() if m._near_holds(value, str(v))]
                pre = bool(value) and not pp and not bp
                per_field = [k for k, v in rec.items() if isinstance(v, str) and m._near_holds(value, v)]
                out.append(dict(race=RACE, task=task, family=bodies[0]['family'], line=i, need=need, strict=strict, pre=pre,
                                text_hit=th, blk_keys=keys, s13=pre and not th, s14=pre and not th and not keys,
                                shares=[k for k in keys if words(k) & words(prop)], per_field=per_field))
            except Exception as ex:
                out.append(('ERR', task, str(ex)[:80]))
    return out


if __name__ == '__main__':
    rows = []
    errs = 0
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, sorted(NEEDS), chunksize=1):
            for x in r:
                if isinstance(x, tuple):
                    errs += 1
                else:
                    rows.append(x)
    pickle.dump(rows, open(OUT, 'wb'))
    print(f'race {RACE}: tasks with heard needs {len(NEEDS)}, (read listing, need) pairs {len(rows)}, errors {errs}')

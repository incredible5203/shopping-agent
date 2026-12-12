"""(b) ORO practice world (D44: its 30 tasks read as data only; no world code executed; nothing copied into an agent
or the repository): how fork_2 v12's `ruled_out` checkout veto classifies each task's category listings under the
request-stated requirements.

The pack holds no structured stated-requirement set (task files: request text, shopper configuration, situations;
answer files: per variant the accepted set `lita`, the set meeting the stated requirements `reza`, prices, budget,
whether a decline is right). So the requirement wording comes from:
  - agent:   fork_2's own BRIEF output on that request, recorded in probe01/probe02 (forks/fork_2/eval; the probe
             prompts begin with v12's BRIEF text exactly); 6 tasks, each distinct reading;
  - analyst: this script's reading of the request text, written the way the BRIEF asks (the request's own property
             word, the exact value, "not X" for an exclusion); the other 24 tasks (and all 30 for comparison);
  - genkey:  the analyst reading with the property renamed to the catalogue fact key that most often carries the
             value among the task's `reza` listings (the "generator key name" premise).

State: the agent's own Loom (proxy stubbed, every model call refused), the category's rows and every category record
read (mode A). For each listing of the category: v12's ruled_lines([x], read=True) (ruled_hold and late decline) and
ruled_lines([x], read=False, loose=True) (finish), the clause, and the hold-path swap pick.

Usage: python3 -I practice_veto.py AGENT_PATH SOURCE   (SOURCE: agent | analyst | genkey)
"""
import sys
sys.dont_write_bytecode = True
import os, json, glob, gzip, collections, pickle, re, hashlib
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import harness as H
import clause as C

P = '/work/_tensor/oro/harvest/practice-world-2026-12-11/extracted/'
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
AGENT, SOURCE = sys.argv[1], sys.argv[2]

# analyst reading of each request (name, shelf, musts, pick); see the module text
ANALYST = {
    't-069a67a0c4': ('UHT milk', '', ['packaging: cans'], 'any'),
    't-0bcbf31bfd': ('hoodie or sweatshirt', '', ['material: cotton'], 'any'),
    't-13e82f2c08': ('skirt', '', ['style: wrap'], 'cheapest'),
    't-18396ebe94': ('mules', '', ['heel: wedge'], 'any'),
    't-31121a0ab9': ('skirt', '', ['waist: elasticated waist'], 'any'),
    't-350bf2a022': ('tops', '', ['material: chiffon'], 'cheapest'),
    't-417794db51': ('jeans', '', ['fit: slim'], 'any'),
    't-559c052a99': ('mules', '', ['occasion: wedding'], 'cheapest'),
    't-5a9d1682ae': ('bomber jacket', '', ['style: military'], 'cheapest'),
    't-5ae33c1dde': ('watch', 'casual & fashion watches', ['dial glass: sapphire', 'color family: not multicolor'], 'any'),
    't-6be2dc60b6': ('mules', '', ['occasion: party'], 'any'),
    't-70ef000b3f': ('hoodie or sweatshirt', '', ['style: youth fashion'], 'any'),
    't-82a9890683': ('watch', 'luxury & formal watches', ['color family: green'], 'any'),
    't-86888552db': ('top', '', ['sleeves: long sleeves'], 'any'),
    't-9ab5c575f5': ('pants or jeans', '', ['fit: baggy'], 'any'),
    't-9fc67ee841': ('fall/winter clothing', 'fall/winter clothing', ['pattern: logo', 'collar: not crew neck'], 'any'),
    't-a6d85e34f3': ('trench coat', 'fall/winter clothing', ['style: trench coat', 'closure: double breasted or zipper'], 'any'),
    't-abf1c45838': ('clock', '', ['shape: square'], 'cheapest'),
    't-ae8834d7fe': ('skirt', '', ['style: circle'], 'cheapest'),
    't-b516252b9f': ('fall/winter clothing', 'fall/winter clothing', ['material: knits'], 'any'),
    't-b9e9292a88': ('facial cleanser', '', ['skin benefit: acne care'], 'any'),
    't-b9f98ac0cc': ('top', '', ['type of top: tunik'], 'any'),
    't-c72e42f3a9': ('UHT milk', '', ['origin: Australia'], 'any'),
    't-ca5a4d38dd': ('clock', '', ['clock function: color changing'], 'any'),
    't-ceb23f4007': ('monitor', '', ['resolution: 3440 x 1440'], 'any'),
    't-d1822d360a': ('watch', 'luxury & formal watches', ['case shape: round'], 'any'),
    't-d4e2bc9e66': ('skirt', '', ['style: sweet'], 'any'),
    't-eb5b2c8367': ('monitor', '', ['response time: at least 1 ms'], 'any'),
    't-f097c35169': ('bomber jacket', '', ['closure: zipper'], 'any'),
    't-f3ca299b9f': ('bomber jacket', '', ['sleeves: sleeveless'], 'any'),
}

CAT = {}
for line in open(P + 'world/catalog.jsonl'):
    r = json.loads(line)
    CAT[r['id']] = r


def task_data():
    out = {}
    for f in sorted(glob.glob(P + 'tasks/*.json')):
        t = json.load(open(f))
        a = json.load(open(P + 'answers/' + t['task_id'] + '.json'))['answer']['dova'][0]
        item = a['tufa'][0]
        S, L = set(item['reza']), set(item['lita'])
        c = collections.Counter(CAT[i]['category'] for i in S).most_common(1)[0][0]
        out[t['task_id']] = {'request': t['request_text'], 'S': S, 'L': L, 'budget': a['suhe'], 'qty': item['kudi'],
                             'tele': a['tele'], 'category': c}
    return out


def agent_readings():
    out = collections.defaultdict(list)
    for d in ('probe01-planner-practice-tools-unbound', 'probe02-planner-practice'):
        for line in gzip.open(EVAL + d + '/calls.jsonl.gz'):
            e = json.loads(line)
            if not e['request']['messages'][0]['content'].startswith('You prepare a shopping task'):
                continue
            txt = e['response']['choices'][0]['message']['content']
            b = json.loads(txt[txt.find('{'):txt.rfind('}') + 1])
            key = json.dumps([(i.get('name'), i.get('shelf'), i.get('musts'), i.get('pick')) for i in b.get('items') or []])
            task = e['episode'].split('#')[0]
            if key not in [k for k, _ in out[task]]:
                out[task].append((key, b))
    return {t: [b for _, b in v] for t, v in out.items()}


def norm(v):
    return re.sub(r'\s+', ' ', str(v).strip().lower())


def gen_key(musts, S, c):
    """Rename each must's property to the fact key that most often carries its value (reza listings; for 'not X'
    the category's listings)."""
    out = []
    for m in musts:
        prop, _, value = m.partition(':')
        v = norm(value)
        neg = v.startswith('not ')
        bare = v[4:] if neg else v
        words = [w for w in re.split(r'\s+or\s+', bare) if w]
        pool = [CAT[i] for i in S] if not neg else [r for r in CAT.values() if r['category'] == c]
        cnt = collections.Counter()
        for r in pool:
            for k, x in (r.get('facts') or {}).items():
                if any(w in norm(x) for w in words):
                    cnt[k] += 1
        key = cnt.most_common(1)[0][0] if cnt else prop.strip()
        out.append(f'{key}: {value.strip()}')
    return out


def readings(tasks):
    out = {}
    if SOURCE == 'agent':
        for t, briefs in agent_readings().items():
            out[t] = [(b, 'agent') for b in briefs]
        return out
    for t, (name, shelf, musts, pick) in ANALYST.items():
        d = tasks[t]
        if SOURCE == 'genkey':
            musts = gen_key(musts, d['S'], d['category'])
        b = {'items': [{'name': name, 'shelf': shelf, 'quantity': 1, 'budget': None, 'pick': pick, 'musts': musts}],
             'budget': d['budget'], 'budget_scope': 'total', 'pick': pick, 'lookups': [], 'wishes': []}
        out[t] = [(b, SOURCE)]
    return out


M = CLIENT = None
TOOLS = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                           'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in H.TOOLS]


def init():
    global M, CLIENT
    M, CLIENT = H.load(AGENT)


def build(task, d, brief):
    ids = [i for i, r in CAT.items() if r['category'] == d['category']]
    store = H.Store({i: {'price': CAT[i]['price']} for i in ids})
    CLIENT.handler = store.respond
    ep = M.Loom({'environment': {'policy_view': {'query': d['request'], 'tools': TOOLS, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False
    ep.roles = dict(H.ROLES)
    b = json.loads(json.dumps(brief))
    b['roles'] = dict(H.ROLES)
    b['buy_args'], b['refuse_args'], b['process'] = {}, {'reason': 'Nothing in the store fits the request.'}, []
    ep.brief = b
    ep.items_of_brief(b)
    ep.merge_twins()
    if not ep.items:
        ep.items = [M.Item('the requested product', '', 1, [])]
    ep.read_budget(b)
    ep.price_key, ep.stock_key = 'price', 'in_stock'
    rows = sorted((CAT[i] for i in ids), key=lambda r: (r['price'], r['id']))
    for k in range(0, len(rows), 10):
        ep.absorb({'results': [{kk: vv for kk, vv in r.items() if kk not in ('facts', 'description')} for r in rows[k:k + 10]]})
    for r in rows:
        ep.absorb(dict(r))
    ep.category_key()
    memoize(ep)
    return ep, ids


MEMO = ('named_ids', 'shelf_states', 'shelf_says', 'twin_keys')


def memoize(ep):
    """Speed only: the state is fixed once built, so these shelf-wide helpers return the same value for the same
    arguments. Copies are returned; work() checks a sample against the unmemoized functions."""
    ep._orig = {}
    for name in MEMO:
        f = getattr(ep, name)
        ep._orig[name] = f
        cache = {}

        def g(*a, _f=f, _c=cache):
            if a not in _c:
                _c[a] = _f(*a)
            v = _c[a]
            return list(v) if isinstance(v, list) else set(v) if isinstance(v, set) else v
        setattr(ep, name, g)


def unmemoized(ep):
    for name in MEMO:
        setattr(ep, name, ep._orig[name])


def work(job):
    task, d, brief, source = job
    ep, ids = build(task, d, brief)
    U = {i for i in ids if CAT[i]['in_stock'] and CAT[i]['price'] * d['qty'] <= d['budget']}
    res = []
    for x in ids:
        cat_key = ep.category_key()
        label = str((ep.rows.get(x) or ep.full.get(x) or {}).get(cat_key) or '') if cat_key else ''
        owners = [k for k, it in enumerate(ep.items, 1) if label and ep.owns(it, label)] or [ep.item_number(x)]
        owners = [k for k in owners if k]
        hold = ep.ruled_lines([x], True)
        fin = ep.ruled_lines([x], False, True)
        clause = [list(C.clause_of(ep, x, k, read=True, loose=False, M=M)) for k in owners]
        for k, cl in zip(owners, clause):
            assert bool(cl[0]) == bool(ep.ruled_out(x, k, True)), (task, x)
        cls = ('S' if x in d['S'] else 'U-S' if x in U else 'out')
        res.append({'task': task, 'listing': x, 'class': cls, 'in_L': x in d['L'], 'owners': owners, 'hold': [list(t) for t in hold],
                    'finish': [list(t) for t in fin], 'clause': clause, 'states': [ep.states_needs(x, k) for k in owners],
                    'proven': [ep.line_proven(x, k) for k in owners]})
    # memo check: a fixed sample (every 37th listing) recomputed with the unmemoized helpers must agree
    memoized = {n: getattr(ep, n) for n in MEMO}
    unmemoized(ep)
    for r in res[::37]:
        x = r['listing']
        assert [list(t) for t in ep.ruled_lines([x], True)] == r['hold'], (task, x, 'memo mismatch')
        assert [list(t) for t in ep.ruled_lines([x], False, True)] == r['finish'], (task, x, 'memo mismatch')
    for n, g in memoized.items():
        setattr(ep, n, g)
    # hold-path swap pick (same for every ruled line of this one-item task, up to the line itself)
    picks = {}
    if ep.items:
        qty = ep.items[0].qty
        ranked = [i for i in ep.ranked_fits(1, set()) if ep.states_needs(i, 1) and ep.plan_affordable({i: qty})]
        picks = {'proven_affordable': ranked[:5], 'n_proven_affordable': len(ranked),
                 'first_in_S': next((i for i in ranked if i in d['S']), None), 'first_not_S': next((i for i in ranked if i not in d['S']), None),
                 'first_class': (('S' if ranked[0] in d['S'] else 'not S') if ranked else None),
                 'second_class': (('S' if ranked[1] in d['S'] else 'not S') if len(ranked) > 1 else None)}
    meta = {'task': task, 'source': source, 'musts': [it.musts for it in ep.items], 'names': [it.name for it in ep.items],
            'shelves': [it.shelf for it in ep.items], 'category': d['category'], 'n': len(ids), 'S': len(d['S']), 'L': len(d['L']),
            'U': len(U), 'tele': d['tele'], 'picks': picks, 'cat_key': ep.category_key()}
    return meta, res


def main():
    print('agent', AGENT, hashlib.sha256(open(AGENT, 'rb').read()).hexdigest())
    tasks = task_data()
    jobs = [(t, tasks[t], b, s) for t, rs in sorted(readings(tasks).items()) for b, s in rs]
    out = []
    with Pool(14, initializer=init) as pool:
        for meta, res in pool.imap_unordered(work, jobs):
            out.append((meta, res))
            print(meta['task'], meta['source'], meta['musts'], 'n', meta['n'], 'S', meta['S'], flush=True)
    pickle.dump(out, open(os.path.join(HERE, f'practice_{SOURCE}.pkl'), 'wb'))


if __name__ == '__main__':
    main()

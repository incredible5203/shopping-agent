"""(a) R20 qualifying replica: how fork_2 v12's `ruled_out` checkout veto classifies labelled listings under the
requirements the agent itself read from the REQUEST (recorded BRIEF outputs of fork_2's paid replica runs).

Offline, read-only: the agent module is loaded with its proxy client stubbed (every model call refused, no network);
the replica catalogue and task labels are read as data. For every task and every listing that real qualifying
orders bought (labels.orders, single-line orders), the agent state is built with the agent's own code
(items_of_brief / merge_twins / read_budget on the recorded brief, absorb of the replica's exact search rows and
detail records), and v12's own `ruled_lines` / `ruled_out` are called on that listing.

Usage: python3 -I veto_replica.py AGENT_PATH READING MODE [HIDDEN]
  READING: run64 (v12's own replica run), run66 (v13's), or all (every distinct reading of every fork_2 replica run)
  MODE:    L  = rows of the labelled listings' aisles; full records of the task's labelled listings (repo checks' state)
           A  = rows and full records of every catalogue listing of those aisles that has a detail record
  HIDDEN:  'hidden' adds the task's hidden needs as heard requirements (told), worded "field: value" (INFERRED wording)
"""
import sys
sys.dont_write_bytecode = True
import os, json, gzip, pickle, collections, copy, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H
import clause as C

AGENT, READING, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
HIDDEN = len(sys.argv) > 4 and sys.argv[4] == 'hidden'
DATA = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data/'
print('agent', AGENT, hashlib.sha256(open(AGENT, 'rb').read()).hexdigest())
M, CLIENT = H.load(AGENT)

TASKS = json.load(gzip.open(DATA + 'tasks.json.gz'))
CAT = {}
for line in gzip.open(DATA + 'catalogue.jsonl.gz'):
    e = json.loads(line)
    CAT[e['id']] = e
DETAIL = {i: e['detail'] for i, e in CAT.items() if (e.get('detail') or {}).get('id')}
ROW = {i: (e.get('row') or e.get('detail')) for i, e in CAT.items()}
BRIEFS = pickle.load(open(os.path.join(HERE, 'briefs.pkl'), 'rb'))
TOOLS = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                           'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in H.TOOLS]


def aisle(i):
    return (ROW.get(i) or {}).get('aisle_name')


def labelled(task):
    """{listing: (category, n real orders)} from single-line orders of quantity 1; plus the excluded orders."""
    out, skipped = {}, []
    for key, v in TASKS[task]['labels']['orders'].items():
        lines = json.loads(key)
        if len(lines) == 1 and lines[0][1] == 1:
            out[lines[0][0]] = (v['category'], v['n'])
        else:
            skipped.append((key, v['category'], v['n']))
    return out, skipped


def readings(task):
    seen = collections.OrderedDict()
    for run, slot, sha, brief, prom in BRIEFS[task]:
        if READING != 'all' and not run.startswith(READING):
            continue
        key = json.dumps([(it.get('name'), it.get('shelf'), it.get('quantity'), it.get('musts')) for it in brief.get('items') or []])
        seen.setdefault(key, [brief, prom, []])[2].append(run)
    return list(seen.values())


def build(task, brief, prom, read_ids, row_ids):
    store = H.Store({i: {'price': ROW[i].get('price') or 0} for i in row_ids})
    CLIENT.handler = store.respond
    ep = M.Loom({'environment': {'policy_view': {'query': TASKS[task]['goal_text'], 'tools': TOOLS, 'max_steps': TASKS[task].get('step_limit') or 38}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False
    ep.roles = dict(H.ROLES)
    b = copy.deepcopy(brief)
    b['roles'] = dict(H.ROLES)
    b['buy_args'], b['refuse_args'] = {}, {'reason': 'Nothing in the store fits the request.'}
    b.setdefault('process', [])
    ep.brief = b
    ep.items_of_brief(b)          # the agent's own installation of the recorded reading
    ep.merge_twins()
    for p in prom:                # recorded promotions (none in the runs used; kept for completeness)
        if p.get('kind') == 'promote' and len(ep.items) == 1:
            ep.items[0].musts += [m for m in p['musts'] if m not in ep.items[0].musts]
    if not ep.items:
        ep.items = [M.Item('the requested product', '', 1, [])]
    ep.read_budget(b)             # budget, item limits, price-is-budget removal
    if HIDDEN:
        for h in TASKS[task].get('hidden_needs') or []:
            need = f"{h['field']}: {h['value']}"
            if len(ep.items) == 1 and need not in ep.items[0].told:
                ep.items[0].told.append(need)
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    rows = sorted((ROW[i] for i in row_ids), key=lambda r: (r.get('price') or 0, r['id']))
    for k in range(0, len(rows), 4):   # four rows a page, cheapest first, as the world serves them
        ep.absorb({'listings_set': [dict(r) for r in rows[k:k + 4]], 'count_count': len(rows)})
    for i in read_ids:
        ep.absorb(dict(DETAIL[i]))
    return ep, store


def evaluate(task, brief, prom):
    lab, skipped = labelled(task)
    aisles = sorted({aisle(i) for i in lab if aisle(i)})
    row_ids = [i for i in ROW if aisle(i) in aisles]
    if MODE == 'L':
        read_ids = [i for i in lab if i in DETAIL]
    else:
        read_ids = [i for i in row_ids if i in DETAIL]
    ep, store = build(task, brief, prom, read_ids, row_ids)
    out = []
    for x, (cat, n) in sorted(lab.items()):
        r = {'task': task, 'listing': x, 'category': cat, 'orders': n, 'aisle': aisle(x), 'detail': x in DETAIL,
             'musts': [it.musts for it in ep.items], 'told': [it.told for it in ep.items]}
        if x not in DETAIL:
            r['status'] = 'no detail record'
            out.append(r)
            continue
        cat_key = ep.category_key()
        label = str((ep.rows.get(x) or ep.full.get(x) or {}).get(cat_key) or '') if cat_key else ''
        owners = [k for k, it in enumerate(ep.items, 1) if label and ep.owns(it, label)] or [ep.item_number(x)]
        owners = [k for k in owners if k]
        r['cat_key'], r['owners'] = cat_key, owners
        r['buyable'], r['price'] = ep.buyable(x), ep.price_of(x)
        hold = ep.ruled_lines([x], True)            # ruled_hold and late_ruled_decline: read=True
        fin = ep.ruled_lines([x], False, True)      # finish's swap_ruled(1, loose=True): read=False, loose=True
        r['ruled_hold'] = [list(t) for t in hold]
        r['ruled_finish'] = [list(t) for t in fin]
        r['raw'] = {k: ep.ruled_out(x, k, True) for k in owners}
        r['clause'] = {k: list(C.clause_of(ep, x, k, read=True, loose=False, M=M)) for k in owners}
        r['clause_finish'] = {k: list(C.clause_of(ep, x, k, read=False, loose=True, M=M)) for k in owners}
        for k in owners:   # the mirror must agree with the agent's own function
            assert bool(r['clause'][k][0]) == bool(r['raw'][k]), (task, x, r['clause'][k], r['raw'][k])
            assert bool(r['clause_finish'][k][0]) == bool(ep.ruled_out(x, k, False, True)), (task, x)
        r['proven'] = {k: ep.line_proven(x, k) for k in owners}
        r['states'] = {k: ep.states_needs(x, k) for k in owners}
        if hold or fin:
            k = (hold or fin)[0][1]
            qty = ep.items[k - 1].qty
            # swap_ruled(hold=True) pick: ranked_fits that states every need and is affordable
            r['hold_pick'] = next((i for i in ep.ranked_fits(k, {x}) if ep.states_needs(i, k) and ep.plan_affordable({i: qty})), None)
            # swap_ruled(1, loose=True) pick in finish: ranked_fits affordable, else unruled
            fp = next((i for i in ep.ranked_fits(k, {x}) if ep.plan_affordable({i: qty})), None)
            if fp is None:
                fp = next((i for i in ep.unruled(k, {x}) if ep.plan_affordable({i: qty})), None)
            r['finish_pick'] = fp
            # late_ruled_decline: order_proven -> proven_basket with this line held
            ep.cart_lines = {x: 1}
            ep.cart_view = None
            pb = ep.proven_basket()
            r['late_basket'] = sorted(pb) if pb else None
            ep.cart_lines = {}
            # ruled_note (hold without a code swap): the read listings it names that no record rules out
            r['note_open'] = sorted((i for i in ep.named_ids(k) if i in ep.full and i != x and ep.buyable(i) and ep.price_of(i) is not None
                                     and not ep.ruled_out(i, k, True) and ep.plan_affordable({i: qty})), key=lambda i: ep.price_of(i) or 0.0)[:3]
            r['note_open_label'] = [(lab.get(p) or ('unlabelled',))[0] for p in r['note_open']]
            for key in ('hold_pick', 'finish_pick'):
                p = r[key]
                r[key + '_label'] = (lab.get(p) or ('unlabelled',))[0] if p else None
            r['late_basket_label'] = [(lab.get(p) or ('unlabelled',))[0] for p in (r['late_basket'] or [])]
            # what the listing's record says for the need's property (for the report)
            need = (hold or fin)[0][2]
            prop = need.partition(':')[0].strip()
            r['own_values'] = ep.own_values(x, prop)
            r['facts'] = DETAIL[x].get('facts')
        r['status'] = 'ok'
        out.append(r)
    return out, skipped, {'aisles': aisles, 'rows': len(row_ids), 'read': len(read_ids), 'decline': TASKS[task]['labels'].get('decline', {}).get('category')}


def main():
    rows, meta = [], {}
    for task in sorted(TASKS):
        for brief, prom, runs in readings(task):
            res, skipped, info = evaluate(task, brief, prom)
            for r in res:
                r['runs'] = runs
            rows += res
            meta[(task, json.dumps([it.get('musts') for it in brief.get('items') or []]))] = dict(info, skipped=skipped, runs=runs)
    tag = f"{READING}_{MODE}{'_hidden' if HIDDEN else ''}"
    pickle.dump((rows, meta), open(os.path.join(HERE, f'replica_{tag}.pkl'), 'wb'))
    with open(os.path.join(HERE, f'replica_{tag}.jsonl'), 'w') as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + '\n')
    print('rows', len(rows), 'written', f'replica_{tag}.jsonl')


if __name__ == '__main__':
    main()

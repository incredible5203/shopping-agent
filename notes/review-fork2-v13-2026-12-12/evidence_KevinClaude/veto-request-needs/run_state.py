"""Counterfactual at REAL final checkout states: what v12's checkout veto would do to the final order of each fork_2
replica episode, with the state rebuilt from that episode's own record.

Per episode (single-item replica tasks):
  - requirements in force: the last "[ledger] ... requirements: ..." line the loop model was shown (musts + heard);
    when no ledger line exists, the recorded brief's musts;
  - read set: every detail record (an object with "id" and "facts") in any tool or user message of the episode's
    model calls, plus listings named by the events (widen, joined, value_search "opened", reread, audit_open), plus
    the final order's lines (the code reads cart lines before checkout); detail records from the replica catalogue;
  - rows: the aisles of the read listings (replica search rows).
Then v12's ruled_lines(read=True) on the final order's line, the clause, the code swap pick and the hold note's
open listings. Labels from the replica (labels.orders single-line, decline label).

Usage: python3 -I run_state.py AGENT_PATH RUN_GLOB
"""
import sys
sys.dont_write_bytecode = True
import os, re, json, gzip, glob, collections, pickle, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H
import clause as C

AGENT, RUNS = sys.argv[1], sys.argv[2]
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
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
PID = re.compile(r'p-[0-9a-f]{12}')
TOOLS = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                           'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in H.TOOLS]


def labels(task):
    lab = {}
    for k, v in TASKS[task]['labels']['orders'].items():
        lines = json.loads(k)
        if len(lines) == 1 and lines[0][1] == 1:
            lab[lines[0][0]] = v['category']
    return lab


def walk_records(x, out):
    if isinstance(x, dict):
        if isinstance(x.get('id'), str) and PID.fullmatch(x['id']) and isinstance(x.get('facts'), dict):
            out.add(x['id'])
        for v in x.values():
            walk_records(v, out)
    elif isinstance(x, list):
        for v in x:
            walk_records(v, out)


def texts(msg):
    c = msg.get('content')
    if isinstance(c, str):
        return [c]
    return [p.get('text') or '' for p in (c or []) if isinstance(p, dict)]


def from_calls(calls):
    read, ledger = set(), None
    for e in calls:
        for m in e['request']['messages']:
            for t in texts(m):
                for chunk in re.split(r'\n(?=\[)', t):
                    s = chunk.strip()
                    if s[:1] in '{[':
                        try:
                            walk_records(json.loads(s), read)
                        except Exception:
                            pass
                # records shown inside prompts as JSON fragments: '"id":"p-…"' followed by a facts block
                for mm in re.finditer(r'\{[^{}]*"facts"\s*:\s*\{[^{}]*\}[^{}]*\}', t):
                    try:
                        walk_records(json.loads(mm.group(0)), read)
                    except Exception:
                        pass
                for mm in re.finditer(r'requirements: ([^\n]*)', t):
                    ledger = mm.group(1)
    return read, ledger


def from_events(ev):
    ids = set()
    for x in ev:
        k = x.get('kind')
        if k in ('widen', 'joined', 'reread'):
            ids |= set(x.get('ids') or [])
        elif k == 'audit_open':
            ids |= set((x.get('rows') or [])[:x.get('opened') or 0])
        elif k == 'value_search':
            for s in x.get('seen') or []:
                if s.startswith('opened: '):
                    ids |= set(PID.findall(s[:30]))
        elif k == 'turn':
            for c in x.get('calls') or []:
                if c.get('name') in ('detail_product', 'contrast_products'):
                    ids |= set(PID.findall(c.get('arguments') or ''))
    return ids


def split_needs(text):
    """the ledger joins an item's requirements with '; ' (one item per line)."""
    return [n.strip() for n in re.split(r';\s+(?=[^;:]+:)', text) if n.strip()] if text and text.strip() not in ('none', '') else []


def episode(run, slot, task, ep_row, ev, calls):
    brief = next((x['brief'] for x in ev if x.get('kind') == 'brief'), None)
    if not brief or len(brief.get('items') or []) != 1:
        return None
    lab = labels(task)
    orders = ep_row.get('orders') or []
    line = None
    if orders:
        ids = [l['id'] for l in orders[-1]['lines'] if (l.get('how_many') or 1) > 0]
        line = ids[0] if len(ids) == 1 else None
    read_c, ledger = from_calls(calls)
    read = (read_c | from_events(ev) | ({line} if line else set())) & set(DETAIL)
    musts = split_needs(ledger) if ledger is not None else list(brief['items'][0].get('musts') or [])
    aisles = {ROW[i].get('aisle_name') for i in read if i in ROW}
    row_ids = [i for i in ROW if ROW[i].get('aisle_name') in aisles]
    store = H.Store({i: {'price': ROW[i].get('price') or 0} for i in row_ids})
    CLIENT.handler = store.respond
    ep = M.Loom({'environment': {'policy_view': {'query': TASKS[task]['goal_text'], 'tools': TOOLS, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False
    ep.roles = dict(H.ROLES)
    b = json.loads(json.dumps(brief))
    b['roles'] = dict(H.ROLES)
    b['buy_args'], b['refuse_args'] = {}, {'reason': 'Nothing in the store fits the request.'}
    b.setdefault('process', [])
    b['items'][0]['musts'] = musts      # the requirements in force (ledger): request musts plus heard ones
    ep.brief = b
    ep.items_of_brief(b)
    ep.merge_twins()
    ep.read_budget(b)
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    rows = sorted((ROW[i] for i in row_ids), key=lambda r: (r.get('price') or 0, r['id']))
    for k in range(0, len(rows), 4):
        ep.absorb({'listings_set': [dict(r) for r in rows[k:k + 4]], 'count_count': len(rows)})
    for i in sorted(read):
        ep.absorb(dict(DETAIL[i]))
    out = {'run': run, 'slot': slot, 'task': task, 'verdict': (ep_row.get('verdict') or {}).get('category'),
           'line': line, 'line_label': lab.get(line) if line else None, 'declined': bool(ep_row.get('declines')) and not orders,
           'musts': musts, 'ledger': ledger is not None, 'read': len(read), 'decline_label': TASKS[task]['labels']['decline']['category']}
    if not line:
        return out
    hold = ep.ruled_lines([line], True)
    out['ruled'] = [list(t) for t in hold]
    if hold:
        n = hold[0][1]
        out['clause'] = list(C.clause_of(ep, line, n, read=True, loose=False, M=M))
        qty = ep.items[n - 1].qty
        pick = next((i for i in ep.ranked_fits(n, {line}) if ep.states_needs(i, n) and ep.plan_affordable({i: qty})), None)
        out['pick'], out['pick_label'] = pick, (lab.get(pick, 'unlabelled') if pick else None)
        op = sorted((i for i in ep.named_ids(n) if i in ep.full and i != line and ep.buyable(i) and ep.price_of(i) is not None
                     and not ep.ruled_out(i, n, True) and ep.plan_affordable({i: qty})), key=lambda i: ep.price_of(i) or 0.0)[:3]
        out['note_open'] = [(i, lab.get(i, 'unlabelled')) for i in op]
        ep.cart_lines = {line: 1}
        pb = ep.proven_basket()
        out['late_basket'] = [(i, lab.get(i, 'unlabelled')) for i in sorted(pb)] if pb else None
    return out


def main():
    res = []
    for d in sorted(glob.glob(EVAL + RUNS)):
        run = os.path.basename(d)
        if not os.path.exists(d + '/calls.jsonl') or not os.path.exists(d + '/episodes.jsonl'):
            continue
        plan = json.load(open(d + '/plan.json'))
        calls = collections.defaultdict(list)
        for l in open(d + '/calls.jsonl'):
            e = json.loads(l)
            calls[e['episode']].append(e)
        for l in open(d + '/episodes.jsonl'):
            row = json.loads(l)
            slot, task = row['slot'], row['task']
            if task not in TASKS or 'control/' in plan['artifacts'][slot][0]:
                continue
            f = f'{d}/events/{slot}-{task}.json'
            if not os.path.exists(f):
                continue
            ev = json.load(open(f))
            r = episode(run, slot, task, row, ev, calls.get(f'{slot}:{task}', []))
            if r:
                r['sha'] = plan['artifacts'][slot][1][:8]
                res.append(r)
    tag = RUNS.replace('*', 'X')
    pickle.dump(res, open(os.path.join(HERE, f'runstate_{tag}.pkl'), 'wb'))
    with open(os.path.join(HERE, f'runstate_{tag}.jsonl'), 'w') as f:
        for r in res:
            f.write(json.dumps(r) + '\n')
    print('episodes', len(res))


if __name__ == '__main__':
    main()

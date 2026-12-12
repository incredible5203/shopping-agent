"""Independent cache of race 49-51 episodes (read-only on the harvests).
Per episode: agent, task, family, passed, category, termination, steps, messages (agent text, shopper reply),
final cart lines (generic parser: last full-cart observation, else accumulated increments), areas of carted listings,
search texts."""
import json, gzip, glob, pickle, re, sys, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
PID = re.compile(r'^p-[0-9a-f]{12}$')
QTYK = {'count_total', 'item_amount', 'item_count', 'count', 'amount_total', 'qty_total', 'number', 'pieces', 'quantity',
        'qty', 'units', 'howManyTotal', 'itemQty', 'Volume', 'volume', 'NumberNeeded', 'itemNumber', 'LineNumber',
        'lineNumber', 'item_amount', 'amount', 'how_many', 'n', 'total_count', 'ItemCount', 'qtyTotal'}
AREAK = ('area', 'category', 'aisle', 'shelf', 'department', 'type_of_goods', 'kind', 'section', 'group', 'dept')

def lines_in(obj):
    """lists of dicts with a p-id value and an int quantity-like value -> list of (pid, qty)"""
    found = []
    def walk(o):
        if isinstance(o, list) and o and all(isinstance(e, dict) for e in o):
            ls = []
            for e in o:
                pid = next((v for v in e.values() if isinstance(v, str) and PID.match(v)), None)
                q = next((v for k, v in e.items() if k in QTYK and isinstance(v, int) and not isinstance(v, bool)), None)
                if pid is None or q is None:
                    ls = None
                    break
                ls.append((pid, q))
            if ls is not None:
                found.append(ls)
                return
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obj)
    return found

def single_line(obj):
    if isinstance(obj, dict):
        pid = next((v for v in obj.values() if isinstance(v, str) and PID.match(v)), None)
        q = next((v for k, v in obj.items() if k in QTYK and isinstance(v, int) and not isinstance(v, bool)), None)
        if pid and q is not None:
            return pid, q
        for v in obj.values():
            if isinstance(v, dict):
                r = single_line(v)
                if r:
                    return r
    return None

def areas_of(obs, acc):
    def walk(o):
        if isinstance(o, dict):
            pid = o.get('catalog_pid') or o.get('id') or o.get('pid_ref') or o.get('key')
            if isinstance(pid, str) and PID.match(pid):
                for k, v in o.items():
                    if isinstance(v, str) and any(a in k.lower() for a in AREAK) and len(v) < 80:
                        acc.setdefault(pid, v)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obs)

def episode(body):
    msgs, cart, full_seen, areas, searches, tools = [], {}, False, {}, [], []
    for s in body.get('interaction') or []:
        texts = []
        for c in s.get('calls') or []:
            name = str(c.get('tool_name'))
            args = c.get('args') or {}
            obs = c.get('observation')
            tools.append(name)
            areas_of(obs, areas)
            if re.search(r'search|query|hunt|seek|find', name, re.I):
                searches.append(' '.join(str(v) for v in args.values() if isinstance(v, str)))
            if isinstance(obs, dict) and 'call_failure' in obs:
                continue
            ls = lines_in(obs)
            is_search = bool(re.search(r'search|query|hunt|seek|lineup|line_up|weigh|match_up|compare|explore|range|data|read|inspect|examine|describe|properties|offer', name, re.I))
            if ls and not is_search:
                cart = {p: q for p, q in ls[-1]}
                full_seen = True
                continue
            als = lines_in(args)
            if als and not is_search and isinstance(obs, dict) and (obs.get('worked') is True or obs.get('applied') is True or any(v is True for v in obs.values())):
                cart = {p: q for p, q in als[-1]}
                continue
            if not is_search:
                one = single_line(obs) or (single_line(args) if isinstance(obs, dict) and any(v is True for v in obs.values()) else None)
                if one:
                    cart[one[0]] = one[1]
            if isinstance(obs, dict) and 'value' in obs and s.get('shopper_message'):
                pass
        if s.get('shopper_message') is not None or s.get('message') is not None:
            text = ' '.join(str(v) for c in s.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
            msgs.append((s.get('step_index'), text, s.get('shopper_message'), s.get('message')))
    order = {p: q for p, q in cart.items() if q and q > 0}
    return msgs, order, areas, searches, tools, full_seen

for race, raw in RAWS.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    eps = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for g in doc.get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    continue
                body = json.load(gzip.open(p[0]))['body']
                msgs, order, areas, searches, tools, full_seen = episode(body)
                eps.append(dict(race=race, agent=a['agent_name'], aid=a['agent_version_id'], eid=eid, task=body['task_id'],
                                family=body.get('family'), passed=bool(body.get('passed')), cat=body.get('failure_category'),
                                term=body.get('termination_code'), steps=body.get('step_count'), msgs=msgs, order=order,
                                areas={p: areas.get(p) for p in order}, allareas=areas, searches=searches, tools=tools,
                                full_seen=full_seen, validator=it.get('validator_hotkey'), issues=body.get('observable_issues'),
                                end_reason=body.get('end_reason')))
    pickle.dump(eps, open(f'{OUT}/eps{race}.pkl', 'wb'))
    print(race, len(eps), 'tasks', len({e['task'] for e in eps}), 'families', collections.Counter(e['family'] for e in eps).most_common(8))

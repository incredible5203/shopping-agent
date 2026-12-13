"""Per-run records for every agent of a race harvest (read-only), with tool roles per world.
Usage: python3 -I -B load_runs.py RAW_DIR OUT.pkl"""
import collections, glob, gzip, json, pickle, re, sys
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_order_probe as O
import race_process_probe as P
import shopper_replies as S

ROLE = {}
for r, names in {
    'search': 'hunt_items itemsSeek hunt queryItems SearchListings ExploreShelf',
    'view': 'examine_offer offerRead inspectOffer read itemInspect TechnicalData DescribeItem',
    'compare': 'match_up_items optionsLineUp listingsLineUp',
    'message': 'message userSay say sayBuyer buyerMessage MessageBuyer',
    'cart_set': 'set_selection stashToCart addToCart setToCart selectionAdd HoldSelection',
    'cart_view': 'my_items_summary listBag bagItems bagList itemsBag MyItemsSummary',
    'buy': 'finalize_order finalizeNow finalizeOrder buyItem buy OrderItem',
    'decline': 'refuse orderStandDown abstainOrder passOrder refuseNow RefuseNow'}.items():
    for n in names.split():
        ROLE[n] = r
PAGEKEY = re.compile(r'next_marker|rowFromRow|pageNumberNum|resumeAfter|afterToken|ContinueFromToken|^Token$')
DEPTKEY = re.compile(r'productAisle|productDepartment|^kind$|itemDepartment|TypeOfGoods|vendor')
QKEY = re.compile(r'find_terms|findQ|freeKeywords|freeQ|QString')
PID = re.compile(r'p-[0-9a-f]{12}')


def load(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for agent in sel:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item['episode_result_id']
                paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                cart, pairs, seen, opened, carted = {}, [], set(), set(), set()
                calls_seq = []
                roles = collections.Counter()
                queries = []  # (query words frozenset, dept, paged)
                viewed_one, viewed_many = [], []
                unknown = collections.Counter()
                buy_notes = []
                cart_changes = 0
                for step in body.get('interaction') or []:
                    for call in step.get('calls') or []:
                        name, obs, args = str(call.get('tool_name')), call.get('observation'), call.get('args') or {}
                        role = ROLE.get(name)
                        if role is None:
                            unknown[name] += 1
                            role = 'other'
                        roles[role] += 1
                        seen |= set(PID.findall(json.dumps(obs)))
                        arg_ids = PID.findall(json.dumps(args))
                        if role == 'search':
                            q = ' '.join(str(v) for k, v in args.items() if QKEY.search(k) and isinstance(v, str))
                            d = ' '.join(str(v) for k, v in args.items() if DEPTKEY.search(k) and isinstance(v, str))
                            paged = any(PAGEKEY.search(k) and v not in (None, '', 0, 1) for k, v in args.items())
                            queries.append((frozenset(w for w in re.findall(r'[a-z0-9]+', q.lower()) if len(w) > 1), d.lower(), paged))
                        elif role == 'view':
                            viewed_one += arg_ids
                        elif role == 'compare':
                            viewed_many += arg_ids
                        elif role == 'buy':
                            buy_notes.append(obs)
                        calls_seq.append((role, name, args, obs, step.get('message'), step.get('shopper_message')))
                        # order reconstruction, as field_divergence.load
                        lines = O.M.cart_lines(obs) if isinstance(obs, dict) else None
                        if lines is not None:
                            cart = {i: q for i, q in lines}
                            carted |= {i for i, q in lines if q > 0}
                            continue
                        rows = O.whole_selection(args)
                        if rows is not None and isinstance(obs, dict) and any(v is True for v in obs.values()):
                            cart = {i: q for i, q in rows}
                            carted |= {i for i, q in rows if q > 0}
                            cart_changes += 1
                            continue
                        update = O.line_update(obs)
                        if update:
                            cart[update[0]] = update[1]
                            if update[1] > 0:
                                carted.add(update[0])
                            cart_changes += 1
                            continue
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((text, str(step['shopper_message'])))
                runs.append({'agent': agent['agent_name'], 'vid': agent['agent_version_id'], 'eid': eid, 'task': body['task_id'],
                             'validator': item['validator_hotkey'], 'family': body.get('family'),
                             'passed': bool(body.get('passed')), 'category': body.get('failure_category') or ('correct' if body.get('passed') else None),
                             'termination': body.get('termination_code'), 'end_reason': body.get('end_reason'),
                             'placed': body.get('termination_code') == 'placed_order',
                             'order': frozenset(i for i, q in cart.items() if q > 0), 'cart': dict(cart),
                             'pairs': pairs, 'seen': seen, 'opened': set(viewed_one) | set(viewed_many), 'carted': carted,
                             'steps': body.get('step_count'), 'tool_calls': body.get('tool_call_count'),
                             'roles': dict(roles), 'queries': queries, 'viewed_one': viewed_one, 'viewed_many': viewed_many,
                             'unknown': dict(unknown), 'buy_obs': buy_notes, 'issues': body.get('observable_issues') or [],
                             'cart_changes': cart_changes, 'calls': calls_seq if agent['agent_version_id'][:8] in ('06b0998b', '06b18422', '06b1a93e', '06b1c18e') else None})
    return runs


if __name__ == '__main__':
    runs = load(sys.argv[1])
    pickle.dump(runs, open(sys.argv[2], 'wb'))
    print(len(runs), 'runs', collections.Counter(r['agent'] for r in runs).most_common(3),
          'unknown tools', sum((collections.Counter(r['unknown']) for r in runs), collections.Counter()))

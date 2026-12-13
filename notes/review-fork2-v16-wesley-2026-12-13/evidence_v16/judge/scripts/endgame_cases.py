"""Hand check of E-1..E-3 (g1_race_measures.endgame) on race-52 cases, train and sasu_v8 runs, with the cart-write
sequence as the frozen reader sees it and as a reader that also reads cart-emptying writes sees it.
Usage: python3 -I -B endgame_cases.py RAW TASK [TASK ...]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
import collections, glob, gzip, json
import g1_race_measures as G
E = G.E


def cart_of_fixed(call):
    """frozen cart_of, plus writes that empty the cart (an empty whole-cart list in args with a success/empty-cart reply,
    or a reply whose cart list is empty)"""
    got = G.cart_of(call)
    if got is not None:
        return got
    args = call.get('args') or {}
    obs = E.unwrap(call.get('observation'))
    inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
    if not isinstance(inner, dict) or any(k in inner for k in ('error', 'fault_text', 'call_failure', 'issue_text', 'complaint', 'oops', 'problem_text', 'call_issue')):
        return None
    empty_args = any(isinstance(v, list) and not v for v in args.values())
    zero_line = G.PID.search(json.dumps(args)) and any(isinstance(v, int) and not isinstance(v, bool) and v == 0 for v in args.values())
    empty_reply = any(isinstance(v, list) and not v for v in inner.values())
    ok = any(v is True for v in inner.values())
    if (empty_args and (ok or empty_reply)) or (zero_line and empty_reply):
        return {}
    return None


def sequence(body, reader):
    cart = {}; out = []; ends = []
    for si, step in enumerate(body['interaction']):
        for ci, call in enumerate(step['calls']):
            got = reader(call)
            if got is not None:
                if '_update' in got:
                    i, q = got['_update']; cart = dict(cart, **{i: q})
                else:
                    cart = got
                out.append((si, ci, frozenset((i, q) for i, q in cart.items() if q > 0)))
            r = G.role_of(call)
            if r in ('buy', 'refuse'):
                ends.append((si, ci, r, G.has_note(call.get('observation'))))
    return out, ends


def e3_frozen(carts, first):
    states = [s for si, ci, s in carts if (si, ci) < first[:2] and si >= first[0] - G.WINDOW]
    return any(states[i] == states[i + 2] and states[i + 1] != states[i] for i in range(len(states) - 2))


def e3_revert(carts, first):
    """a listing leaves the cart and comes back, in the window, counting the cart state at the window's start"""
    before = [s for si, ci, s in carts if si < first[0] - G.WINDOW]
    states = ([before[-1]] if before else [frozenset()]) + [s for si, ci, s in carts if (si, ci) < first[:2] and si >= first[0] - G.WINDOW]
    ids = lambda s: {i for i, q in s}
    for i in range(len(states)):
        for j in range(i + 1, len(states)):
            for k in range(j + 1, len(states)):
                if (ids(states[i]) - ids(states[j])) & ids(states[k]):
                    return True
    return False


if __name__ == '__main__':
    raw, tasks = sys.argv[1], set(sys.argv[2:])
    sel = json.load(open(f'{raw}/race-selection.json'))['agents']
    rows = []
    for agent in sel:
        if agent['agent_name'] not in ('train', 'sasu_v8'):
            continue
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                fs = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz') if eid else []
                if not fs:
                    continue
                b = json.load(gzip.open(fs[0]))['body']
                if b['task_id'] in tasks:
                    rows.append((b['task_id'], agent['agent_name'], (item.get('validator_hotkey') or '')[:6], b))
    # step limit = largest step count of any run of the task in the whole field
    limit = collections.Counter()
    for agent in sel:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                fs = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz') if eid else []
                if fs:
                    b = json.load(gzip.open(fs[0]))['body']
                    if b['task_id'] in tasks:
                        limit[b['task_id']] = max(limit[b['task_id']], b['step_count'])
    for t, a, v, b in sorted(rows, key=lambda x: (x[0], x[1], x[2])):
        cz, ends = sequence(b, G.cart_of)
        cf, _ = sequence(b, cart_of_fixed)
        first = ends[0] if ends else None
        e1 = b['termination_code'] == 'no_final_order'
        e2 = bool(first and first[3] and limit[t] - (first[0] + 1) <= 0)
        print(f"== {t} {a} {v} {b.get('family','')[:8]} {b['termination_code']} {b.get('failure_category')} steps {b['step_count']} limit {limit[t]}")
        if first:
            fo = b['interaction'][first[0]]['calls'][first[1]]
            print(f"   first finish at step {first[0]+1} ({first[2]}, note {first[3]}, {limit[t]-(first[0]+1)} left): {json.dumps(fo.get('args'))} -> {json.dumps(fo.get('observation'))[:160]}")
            print(f"   E-1 {e1}  E-2 {e2}  E-3 frozen {e3_frozen(cz, first)}  | E-3 frozen rule on the fixed reader {e3_frozen(cf, first)}  revert rule (fixed reader, window start state) {e3_revert(cf, first)}")
        else:
            print(f"   no finishing call; E-1 {e1}")
        lo = (first[0] if first else len(b['interaction'])) - 12
        for si, step in enumerate(b['interaction']):
            if si < lo:
                continue
            c = step['calls'][0]
            st_z = next((s for x, y, s in cz if x == si), None)
            st_f = next((s for x, y, s in cf if x == si), None)
            tag = ''
            if st_z is not None or st_f is not None:
                tag = f"  cart(frozen)={sorted(st_z) if st_z is not None else '-'} cart(fixed)={sorted(st_f) if st_f is not None else '-'}"
            print(f"     [{si+1}] {c['tool_name']} {json.dumps(c.get('args'))[:110]} -> {json.dumps(c.get('observation'))[:110]}{tag}")

"""J3: frozen cart_of on cart-role calls (role table as oracle). Count cart-role calls the frozen reader does not read,
by reason; and count rebuilt-cart vs next cart-view mismatches with frozen reader and with an empty-aware reader."""
import sys, pickle, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mirror/forks/fork_2/analysis/tools')
import g1_race_measures as G
E = G.E
def role(t, a):
    if t in E.MODE_ROLE:
        k, m = E.MODE_ROLE[t]; return m.get(str((a or {}).get(k)))
    return E.ROLE.get(t)
def view_cart(o):
    o = E.unwrap(o)
    inner = o.get('observation') if isinstance(o, dict) and isinstance(o.get('observation'), dict) else o
    if not isinstance(inner, dict): return None
    # empty-aware: a list value that is empty in a dict that also has a total key
    l = G.O.M.cart_lines(inner)
    if l is not None: return frozenset((i, q) for i, q in l if q > 0)
    for k, v in inner.items():
        if isinstance(v, list) and not v and (len(inner) <= 2):
            return frozenset()
    return None
def empty_write(a, o):
    """own rule: whole-cart arg list empty and success, or reply shows an empty cart list"""
    o2 = E.unwrap(o)
    inner = o2.get('observation') if isinstance(o2, dict) and isinstance(o2.get('observation'), dict) else o2
    if isinstance(o2, dict) and 'refusal' in o2 and not isinstance(o2.get('observation'), dict):
        return False
    if isinstance(inner, dict):
        for v in (a or {}).values():
            if isinstance(v, list) and not v and (any(x is True for x in inner.values()) or any(isinstance(x, list) and not x for x in inner.values())):
                return True
        for k, v in inner.items():
            if isinstance(v, list) and not v and any(isinstance(x, int) and not isinstance(x, bool) for x in inner.values()):
                return True
    return False
for race in (49, 50, 51, 52):
    runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    unread = collections.Counter(); mism = collections.Counter(); ex = {}
    for r in runs:
        w = r['world'][:8]
        cart_f, cart_e = {}, {}
        for s in r['steps']:
            for t, a, o in s['calls']:
                rl = role(t, a)
                call = {'tool_name': t, 'args': a, 'observation': o}
                got = G.cart_of(call)
                if rl == 'cart' and got is None:
                    why = 'empty write' if empty_write(a, o) else ('refused/fault' if isinstance(o, dict) and ('refusal' in o or 'fault_text' in json.dumps(o)[:200] or 'error' in json.dumps(o)[:200].lower()) else 'other')
                    unread[(w, t, why)] += 1
                    if (w, t, why) not in ex: ex[(w, t, why)] = (json.dumps(a)[:150], json.dumps(o)[:200])
                if rl not in ('cart', 'cart_view') and got is not None:
                    unread[(w, t, 'NON-CART read as write', rl)] += 1
                for cart, use_empty in ((cart_f, False), (cart_e, True)):
                    if got is not None:
                        if '_update' in got:
                            i, q = got['_update']; cart[i] = q
                        else:
                            cart.clear(); cart.update(got)
                    elif use_empty and rl == 'cart' and empty_write(a, o):
                        cart.clear()
                if rl == 'cart_view':
                    v = view_cart(o)
                    if v is not None:
                        for name, cart in (('frozen', cart_f), ('empty-aware', cart_e)):
                            st = frozenset((i, q) for i, q in cart.items() if q > 0)
                            mism[(name, 'match' if st == v else 'mismatch')] += 1
    print(f'== race {race}')
    for k, n in sorted(unread.items()):
        print('  ', k, n, ex.get(k[:3], ''))
    for k, n in sorted(mism.items()): print('   view check', k, n)

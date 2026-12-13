"""Shared-predicate reach (F1-GEN-1): over PASSING orders, for each cart line and its item's heard needs, under v14:
does ruled_out(line) return a need whose value a facts-block value states (F1's per-value test) while no key is
named for it? does states_needs fail for such a line? cwd = work/raceR. Usage: python3 -I gates_pop.py R"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
from multiprocessing import Pool
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
R = int(sys.argv[1])
sys.argv = ['x', str(R), '/dev/null']
import field_real as F
E = F.E
V = {}
def init():
    V['v14'] = E.Version('v14')
def work(e):
    b = e['body']; t = b['task_id']; ver = V['v14']; m = ver.m
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return []
    cart = E.cart_at(calls, k)
    keys, ep0 = E.keys_for(ver, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = F.own(t, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    if not any(mu for *_, mu in items): return []
    ep, store = E.build(ver, calls, k, items, keys=keys)
    E.set_cart(ep, cart, 0)
    owned = ep.line_items(); out = []
    for line in cart:
        n = owned.get(line)
        if not n: continue
        ro = E.safe(ep.ruled_out, line, n)
        sn = E.safe(ep.states_needs, line, n)
        rec = ep.full.get(line) or {}
        blk = m._fact_block(rec) or {}
        for owner, need in ep.needs_now():
            if owner != n or ':' not in need: continue
            prop, _, value = need.partition(':'); value = m._bare_value(value).strip()
            strict = ep.need_holds(line, need, True)
            named = bool(ep.prop_pairs(line, prop.strip()))
            hit = [kk for kk, v in blk.items() if value and m._near_holds(value, str(v))]
            out.append(dict(task=t, family=b['family'], line=line, need=need, strict=strict, named=named, hit=tuple(hit), ruled=ro == need, ruled_any=bool(ro), states=sn))
    return out
if __name__ == '__main__':
    todo = [e for e in F.EPS if e['body'] and e['body']['termination_code'] == 'placed_order' and e['body']['passed']]
    rows = []
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4): rows += r
    print('race', R, 'passing-order (line, heard need) pairs', len(rows))
    print('  not strictly held', sum(not r['strict'] for r in rows), '| of these, no named key but a facts value states it (key-name defect):', sum((not r['strict']) and (not r['named']) and bool(r['hit']) for r in rows))
    bad = [r for r in rows if (not r['strict']) and (not r['named']) and r['hit']]
    print('  of the key-name-defect pairs: ruled_out returns that need', sum(r['ruled'] for r in bad), '| states_needs False', sum(r['states'] is False for r in bad))
    print('  passing-order pairs ruled out by any need (all causes):', sum(r['ruled_any'] for r in rows), 'distinct lines', len({(r['task'], r['line']) for r in rows if r['ruled_any']}))
    for kk, v in collections.Counter((r['task'], r['line'], r['need'], r['hit']) for r in bad).items(): print('    ', v, kk)

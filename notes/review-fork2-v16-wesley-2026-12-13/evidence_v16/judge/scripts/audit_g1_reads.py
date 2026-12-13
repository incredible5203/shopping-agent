"""Audit of g1_race_measures.py's role-free reading on races 49-52 (scratch copy of the frozen tool, imported read-only).
The replay engine's role table (engine51.ROLE/MODE_ROLE) is used here only as an oracle to find misreads.
Usage: python3 -I -B audit_g1_reads.py"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
import collections, glob, gzip, json
import g1_race_measures as G
E, M = G.E, G.O.M
H = '/work/_tensor/oro/harvest'
RAWS = {49: f'{H}/race49-2026-12-10/raw', 50: f'{H}/race50-2026-12-11/raw', 51: f'{H}/race51-2026-12-12/raw',
        52: f'{H}/race52-2026-12-13/raw2'}


def oracle(call):
    n = call.get('tool_name')
    if n in E.MODE_ROLE:
        key, modes = E.MODE_ROLE[n]
        return modes.get(str((call.get('args') or {}).get(key)), 'finish?' + str((call.get('args') or {}).get(key)))
    return E.ROLE.get(n, 'UNKNOWN')


def why_none(call):
    a = call.get('args') or {}
    o = E.unwrap(call.get('observation'))
    if not G.PID.search(json.dumps(a)):
        if any(isinstance(v, list) and not v for v in a.values()):
            return 'empty whole-cart list in args'
        return 'no listing named in args'
    if isinstance(o, dict) and any(k in o for k in ('error', 'fault_text', 'refusal', 'fault')):
        return 'error/refusal obs'
    if isinstance(o, str):
        return 'string obs'
    return 'other: ' + (','.join(sorted(o))[:60] if isinstance(o, dict) else type(o).__name__)


for race, raw in RAWS.items():
    T = collections.defaultdict(collections.Counter)
    ex = {}
    files = glob.glob(f'{raw}/feedback/*/*.json.gz')
    for f in files:
        b = json.load(gzip.open(f))['body']
        w = (b.get('family') or '')[:8]
        it = b.get('interaction') or []
        T['step index == position+1'][all(s.get('step_index') == i + 1 for i, s in enumerate(it))] += 1
        T['step_count == len(interaction)'][b.get('step_count') == len(it)] += 1
        T['termination'][b.get('termination_code')] += 1
        cart = {}
        roles = []
        for si, s in enumerate(it):
            calls = s.get('calls') or []
            T['calls per step'][len(calls)] += 1
            rs = [oracle(c) for c in calls]
            if s.get('shopper_message'):
                T['message step: oracle role'][(w, tuple(rs))] += 1
                if rs != ['ask']:
                    ex.setdefault(('msg', w, tuple(rs)), json.dumps(s)[:500])
            elif 'ask' in rs:
                T['ask call with no shopper reply'][w] += 1
                ex.setdefault(('ask-noreply', w), json.dumps(s)[:400])
            for c in calls:
                r = oracle(c)
                roles.append(r)
                got = G.cart_of(c)
                if got is not None:
                    T['cart write read: oracle role'][(w, c['tool_name'], r)] += 1
                    if r != 'cart':
                        ex.setdefault(('write-misread', w, c['tool_name']), json.dumps(c)[:500])
                    if '_update' in got:
                        i, q = got['_update']; cart = dict(cart, **{i: q})
                    else:
                        cart = got
                elif r == 'cart':
                    k = why_none(c)
                    T['cart-role call NOT read as a write'][(w, c['tool_name'], k)] += 1
                    ex.setdefault(('write-missed', w, k), json.dumps(c)[:400])
                if r == 'cart_view':
                    view = M.cart_lines(E.unwrap(c.get('observation')))
                    if view is None:
                        o = E.unwrap(c.get('observation'))
                        if isinstance(o, dict) and any(isinstance(v, list) and not v for v in o.values()):
                            view = []
                    if view is None:
                        T['cart view vs rebuilt cart'][(w, 'view unread')] += 1
                    else:
                        a = {i: q for i, q in cart.items() if q > 0}
                        bb = {i: q for i, q in view if q > 0}
                        T['cart view vs rebuilt cart'][(w, 'match' if a == bb else 'MISMATCH')] += 1
                        if a != bb:
                            ex.setdefault(('view-mismatch', w), (f.split('/')[-1], si + 1, a, bb))
                if r in ('buy', 'refuse') or str(r).startswith('finish'):
                    T['finishing calls: tool, role, has_note'][(w, c['tool_name'], r, G.has_note(c.get('observation')))] += 1
        term = b.get('termination_code')
        T['termination x finishing role read'][(w, term, 'buy read' if 'buy' in roles else 'refuse read' if 'refuse' in roles else 'NO finishing call read')] += 1
    print(f'================ race {race}: {len(files)} bodies')
    for k, v in T.items():
        print(' ', k)
        for kk, vv in sorted(v.items(), key=str):
            print('     ', kk, vv)
    for k, v in ex.items():
        print('  example', k, v)

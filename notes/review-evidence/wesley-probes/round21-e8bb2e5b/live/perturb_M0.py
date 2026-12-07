"""Deviations from the accepted careful multi compile (careful_M0.json) on the live-shaped hoodie task: how the two template
sentences every live goal carries ("Wrap up inside 38 steps, otherwise it doesn't count." / "Nothing found? Just say so,
and don't offer a substitute.") are represented, plus other plausible slips. Repairs repeat the same answer."""
import json, copy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
goal = G['t-32cbbe307e']
base = json.load(open(os.path.join(H, 'careful_M0.json')))
STEPS = "Wrap up inside 38 steps, otherwise it doesn't count"; NONE = "Nothing found? Just say so, and don't offer a substitute"
def sentences():
    import re
    return [s.rstrip('.') for s in re.split(r'(?<=[.!?])\s+(?=[A-Z])', goal) if s]
def ledger(kind_for):
    rows = []
    T = {"I only want what's on the shelf, nothing that has to be ordered in or waited for": ('condition', ['p_stock']),
         "It's a sweatshirt or hoodie I'm after, and the material must be 100% cotton, nothing blended": ('condition', ['1', 'p_mat']),
         "I can spend 8300 US cents on it, not a cent over, so that's my ceiling": ('condition', ['budget']),
         "The one I do wear sees Saturday errands and Sunday braais, and I want the next one in 100% cotton": ('condition', ['p_mat']),
         "Among those that fit, the cheapest one gets the lead role": ('objective', ['objective']),
         "Total of 3 messages from your side, no more": ('procedure', ['question_limit'])}
    for s in sentences():
        if s in T: k, t = T[s]
        elif s.startswith('Wrap up') or s.startswith('Nothing found') or s.startswith('Just say so'): k, t = kind_for(s)
        else: k, t = 'context', []
        rows.append({'quote': s, 'kind': k, 'targets': t})
    return rows
def v(name, f):
    a = copy.deepcopy(base); f(a); return name, a
def with_ledger(kind_for, complete=True):
    def f(a):
        a['clauses'] = ledger(kind_for); a['coverage_complete'] = True; a['complete'] = complete
    return f
V = [v('as written (no clause ledger)', lambda a: None),
     v('ledger; template sentences as context', with_ledger(lambda s: ('context', []))),
     v('ledger; template sentences as procedure, no targets', with_ledger(lambda s: ('procedure', []))),
     v('ledger; template sentences as unresolved', with_ledger(lambda s: ('unresolved', []))),
     v('complete:false, unresolved: the steps sentence', lambda a: (a.__setitem__('complete', False), a.__setitem__('unresolved', [STEPS]))),
     v('complete:false, unresolved: the nothing-found sentence', lambda a: (a.__setitem__('complete', False), a.__setitem__('unresolved', [NONE]))),
     v('records without a unit path or literal', lambda a: [r.pop(k, None) for x in a['actions'] if 'records' in x for r in [x['records']] for k in ('unit_literal', 'unit_quote')]),
     v('unit literal "cents"', lambda a: [x['records'].__setitem__('unit_literal', 'cents') for x in a['actions'] if 'records' in x]),
     v('budget unit "cents"', lambda a: a['budget'].__setitem__('unit', 'cents')),
     v('budget quote is the whole sentence', lambda a: a['budget'].__setitem__('quote', "I can spend 8300 US cents on it, not a cent over, so that's my ceiling")),
     v('objective field "price"', lambda a: a['objective']['criteria'][0].__setitem__('field', 'price')),
     v('stock predicate field "stock_ok"', lambda a: a['predicates'][1].__setitem__('field', 'stock_ok')),
     v('purchase role "buy"', lambda a: a['actions'][5].__setitem__('role', 'buy')),
     v('decline action omitted', lambda a: a['actions'].pop(6)),
     v('cart view action omitted', lambda a: a['actions'].pop(4)),
     v('search args key "query"', lambda a: a['actions'][0].__setitem__('args', {'query': 'sweatshirt or hoodie'})),
     v('question_limit null', lambda a: a.__setitem__('question_limit', None)),
]
m = L.load(sys.argv[1], 'pm_' + sys.argv[2])
for name, ans in V:
    w = L.LiveWorld(goal, 'dec573ac-93cf-440c-9e94-68378ad0ea00')
    proxy, events, _ = L.run(m, w, lambda i, p, ans=ans: ans if p['messages'][0]['content'].startswith('Extract a shopping') else None)
    print(json.dumps({'target': sys.argv[2], 'variant': name, 'reached_world': bool(w.calls), 'world_calls': len(w.calls),
                      'compile_calls': sum(p['messages'][0]['content'].startswith('Extract a shopping') for p in proxy.requests),
                      'stop': [(e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') in ('blocked', 'episode')][-2:]}, ensure_ascii=False), flush=True)

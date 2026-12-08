"""Single-point deviations from the accepted careful compile (careful_S0.json), each a plausible model slip. For each:
does the submitted S0 still compile (reaches a world call), and what compile_error does it report?"""
import json, copy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
base = json.load(open(os.path.join(H, 'careful_S0.json')))
def v(name, f):
    a = copy.deepcopy(base); f(a); return name, a
def drop_clause(i): return lambda a: a['clauses'].pop(i)
def setc(i, k, val): return lambda a: a['clauses'][i].__setitem__(k, val)
V = [v('as written', lambda a: None),
     v('no clause ledger at all', lambda a: a.pop('clauses')),
     v('narrative sentence "Why do I own four hoodies..." not covered', drop_clause(1)),
     v('narrative sentence "Each of the other three..." not covered', drop_clause(4)),
     v('"Nothing found? Just say so..." not covered', drop_clause(9)),
     v('steps sentence not covered', drop_clause(8)),
     v('quote paraphrased ("I only want items on the shelf")', setc(0, 'quote', "I only want items on the shelf")),
     v('quote keeps the final period', setc(3, 'quote', "I can spend 8300 US cents on it, not a cent over, so that's my ceiling.")),
     v('steps clause targets [] (no reserved target)', setc(8, 'targets', [])),
     v('material clause targets "material" (field, not condition id)', setc(2, 'targets', ['1', 'material'])),
     v('"Nothing found?" labelled context', setc(9, 'kind', 'context')),
     v('narrative labelled soft with no targets', setc(1, 'kind', 'soft')),
     v('money_unit "cents"', lambda a: a['rules'].__setitem__('money_unit', 'cents')),
     v('money_unit "USD cents"', lambda a: a['rules'].__setitem__('money_unit', 'USD cents')),
     v('budget as string "8300"', lambda a: a['rules'].__setitem__('budget', '8300')),
     v('tool role "add_to_cart" instead of cart_add', lambda a: a['tools'][4].__setitem__('role', 'add_to_cart')),
     v('decline tool omitted', lambda a: a['tools'].pop(6)),
     v('cart view tool omitted', lambda a: a['tools'].pop(3)),
     v('search query not a request phrase ("cotton hoodie")', lambda a: a['searches'][0]['args'].__setitem__('free_search_for', 'cotton hoodie')),
     v('constraint quote "100% cotton" (appears twice)', lambda a: a['items'][0]['constraints'][0].__setitem__('quote', '100% cotton')),
     v('questions_limit null', lambda a: a['rules'].__setitem__('questions_limit', None)),
     v('objective field "@price"', lambda a: a['objective']['criteria'][0].__setitem__('field', '@price')),
     v('complete omitted', lambda a: a.pop('complete')),
     v('coverage_complete omitted', lambda a: a.pop('coverage_complete')),
]
path = sys.argv[1]; label = sys.argv[2]
m = L.load(path, 'pert_' + label)
for name, ans in V:
    w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00')
    proxy, events, _ = L.run(m, w, lambda i, p, ans=ans: ans if i == 1 else (ans if json.loads(p['messages'][-1]['content']).get('validation_error') is not None else None))
    errs = []
    for p in proxy.requests[1:]:
        try: c = json.loads(p['messages'][-1]['content'])
        except Exception: continue
        if isinstance(c, dict) and c.get('validation_error'): errs.append(c['validation_error'].get('reason') if isinstance(c['validation_error'], dict) else str(c['validation_error'])[:60])
    print(json.dumps({'target': label, 'variant': name, 'reached_world': bool(w.calls), 'first_call': w.calls[0]['name'] if w.calls else None, 'compile_errors': errs[:2], 'model_calls_before_first_world_call': len(proxy.requests) if not w.calls else None}, ensure_ascii=False), flush=True)

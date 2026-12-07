"""LIVE-T: sanctioned representations of the two live template sentences on the live-shaped hoodie task, per family, on
the original sentences and on the round-21 LIVE_TEMPLATE rewordings (the goal's two sentences replaced verbatim).
SINGLE: step sentence -> reserved target 'steps'; nothing-found -> a before_decline message procedure (Kevin's R16
'grounded before-decline procedure'). MULTI: step sentence -> 'max_steps' (validator target added in R16, not named in the
prompt); nothing-found -> a message duty applied to decline. Reports compile acceptance and world calls."""
import json, sys, os, copy, re, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
GOAL = G['t-32cbbe307e']
STEPS0 = "Wrap up inside 38 steps, otherwise it doesn't count."; NONE0 = "Nothing found? Just say so, and don't offer a substitute."
spec = importlib.util.spec_from_file_location('h21', os.environ.get('HELDOUT21', os.path.join(H, '..', 'heldout21.py'))); h21 = importlib.util.module_from_spec(spec); spec.loader.exec_module(h21)
PAIRS = [(STEPS0, NONE0)] + list(h21.LIVE_TEMPLATE)
if os.environ.get('PAIRS_JSON'): PAIRS = [tuple(p) for p in json.loads(os.environ['PAIRS_JSON'])]
def single_answer(goal, steps, none, mode):
    a = json.load(open(os.path.join(H, 'careful_S0.json')))
    for c in a['clauses']:
        if c['quote'] == STEPS0.rstrip('.'): c['quote'] = steps.rstrip('.')
        if c['quote'] == NONE0.rstrip('.'): c['quote'] = none.rstrip('.')
    nc = next(c for c in a['clauses'] if c['quote'] == none.rstrip('.'))
    if mode == 'sanctioned':
        a['procedures'] = [{'id': 'p_none', 'tool': 'contact_customer', 'args': {'note_text': 'Nothing suitable was found.'}, 'when': 'before_decline', 'dependencies': [],
                            'quote': none.rstrip('.'), 'expects_reply': False, 'approval': False, 'fixed': False, 'repeat_on_change': False}]
        nc.update(kind='procedure', targets=['p_none'])
    return a
def multi_answer(goal, steps, none, mode):
    a = json.load(open(os.path.join(H, 'careful_M0.json')))
    if mode == 'sanctioned':
        a['duties'] = [{'key': 'd_none', 'kind': 'message', 'quote': none.rstrip('.'), 'action': {'tool': 'contact_customer', 'args': {'note_text': 'Nothing suitable was found.'}},
                        'applies_to': 'decline', 'repeat_on_change': False, 'depends_on': []}]
        rows = []
        for s in [x for x in re.split(r'(?<=[.!?])\s+(?=[A-Z])', goal) if x]:
            q = s.rstrip('.'); k, t = 'context', []
            if q == steps.rstrip('.'): k, t = 'procedure', ['max_steps']
            elif none.rstrip('.').startswith(q) or q == none.rstrip('.'): k, t = 'procedure', ['d_none']
            elif 'shelf' in q: k, t = 'condition', ['p_stock']
            elif 'material must be' in q: k, t = 'condition', ['1', 'p_mat']
            elif 'US cents' in q: k, t = 'condition', ['budget']
            elif 'next one in 100% cotton' in q: k, t = 'condition', ['p_mat']
            elif 'cheapest' in q: k, t = 'objective', ['objective']
            elif 'messages' in q: k, t = 'procedure', ['question_limit']
            rows.append({'quote': q, 'kind': k, 'targets': t})
        a['clauses'] = rows; a['coverage_complete'] = True
    return a
fam = sys.argv[1]
for label, path in [t.split('=', 1) for t in sys.argv[2].split(',')]:
    m = L.load(path, 'san_' + label)
    for steps, none in PAIRS:
        goal = GOAL.replace(STEPS0, steps).replace(NONE0, none)
        for mode in ('sanctioned',):
            ans = (single_answer if fam == 'single' else multi_answer)(goal, steps, none, mode)
            w = L.LiveWorld(goal, 'dec573ac-93cf-440c-9e94-68378ad0ea00')
            first = 'single.request' if fam == 'single' else 'Extract a shopping'
            proxy, events, _ = L.run(m, w, lambda i, p, ans=ans: copy.deepcopy(ans) if p['messages'][0]['content'].startswith(first) else None)
            errs = []
            for p in proxy.requests[1:]:
                try: c = json.loads(p['messages'][-1]['content'])
                except Exception: continue
                if isinstance(c, dict) and isinstance(c.get('validation_error'), dict): errs.append(c['validation_error'].get('reason'))
            print(json.dumps({'target': label, 'steps': steps, 'none': none, 'mode': mode, 'reached_world': bool(w.calls), 'world_calls': len(w.calls),
                              'compile_calls': sum(p['messages'][0]['content'].startswith(first) for p in proxy.requests), 'compile_errors': errs[:2],
                              'stop': [(e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') in ('blocked', 'episode')][-1:], 'events': [ {k: str(v)[:160] for k, v in e.items() if k in ('event','reason','outcome','detail','stage','error_class')} for e in events if e.get('event') not in ('inference','context_budget','inference_policy')][:6]}, ensure_ascii=False), flush=True)

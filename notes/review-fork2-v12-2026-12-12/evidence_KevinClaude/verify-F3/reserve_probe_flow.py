"""Own offline probe (no model, no network) of fork_2 agent_v12's interview under two reserve formulas.
Arm 'v12': the agent's own keep_messages (agent_v12.py:2442-2448).
Arm 'srcres': the same agent object, keep_messages replaced by the source's formula as READ in control/agent_v8.py:2024-2030
(restated here; the source/control file is never executed).
The process duties go through the agent's own read_process (agent_v12.py:2436-2440).
Shopper: every message gets the same no-preference reply; hear() returns nothing (no model). widen() is a no-op and
plan_lanes() gives fixed lanes. Then late_question() is called once, as at the buy call.
Usage: python3 -I reserve_probe.py AGENT_PATH"""
import importlib.util, sys, types, itertools, json

AGENT = sys.argv[1]
stub = types.ModuleType('src.agent.proxy_client')

class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error

class ProxyClient:
    handler = None
    def __init__(self, **kw):
        pass
    def post_verbose(self, route, body):
        if route == '/environment/call' and ProxyClient.handler:
            return Reply(ProxyClient.handler(body))
        return Reply(None, {'status': 503, 'body': 'offline: no model'})

stub.ProxyClient = ProxyClient
for n in ('src', 'src.agent'):
    sys.modules.setdefault(n, types.ModuleType(n))
sys.modules['src.agent.proxy_client'] = stub
spec = importlib.util.spec_from_file_location('probe_agent', AGENT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.time.sleep = lambda s: None

TOOLS = [('search_items', {'query': {'type': 'string'}}, ['query']), ('open_item', {'item_id': {'type': 'string'}}, ['item_id']),
         ('cart_set', {'item_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 0}}, ['item_id', 'quantity']),
         ('cart_show', {}, []), ('checkout', {}, []), ('end_without_buying', {'reason': {'type': 'string'}}, ['reason']),
         ('message_customer', {'text': {'type': 'string'}}, ['text'])]
ROLES = {'search': 'search_items', 'open': 'open_item', 'offer': None, 'compare': None, 'cart': 'cart_set', 'cart_view': 'cart_show',
         'buy': 'checkout', 'refuse': 'end_without_buying', 'ask': 'message_customer'}
NAMES = [('lamp', 'Lamps'), ('rug', 'Rugs'), ('kettle', 'Kettles'), ('towel', 'Towels')]
LANES = ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7']
PROCS = {
    'none': [],
    'approval': [{'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1}],
    'choose+approval': [{'step': 'Ask the shopper which brand they prefer before choosing', 'when': 'choose', 'messages': 1},
                        {'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1}],
    'choose-only': [{'step': 'Ask the shopper which brand they prefer before choosing', 'when': 'choose', 'messages': 1}],
    'end-only': [{'step': 'Before ending without a purchase, tell the shopper what was missing', 'when': 'end', 'messages': 1}],
    'end+approval': [{'step': 'Before ending without a purchase, tell the shopper what was missing', 'when': 'end', 'messages': 1},
                     {'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1}],
    'end2+approval': [{'step': 'Before ending without a purchase, tell the shopper what was missing and why', 'when': 'end', 'messages': 2},
                      {'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1}],
    'choose0+approval': [{'step': 'Read the size guide before choosing', 'when': 'choose', 'messages': 0},
                         {'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1}],
}

def src_keep(ep):
    # the source's keep_messages as read in control/agent_v8.py:2024-2030 (restated, not executed from that file)
    if ep.roles.get('ask'):
        talk = [p['messages'] for p in ep.process if p['when'] == 'order' and p['messages']]
        ep.reserve = min(max(talk), ep.msg_limit) if talk else 0
        again = any((p['when'] == 'order' and p['messages'] and p.get('reply', True) for p in ep.process))
        room = ep.msg_limit - ep.reserve - ep.limits.held_questions
        ep.held = ep.limits.held_questions if again and room >= ep.limits.held_min_questions else 0

def run(n_items, limit, proc, arm):
    log = []
    state = {'step': 0}
    def respond(body):
        action = body.get('action') or {}
        state['step'] += 1
        if action.get('name') == 'message_customer':
            log.append((action.get('args') or {}).get('text'))
            return {'observation': {'value': 'No special demand on that matter, so carry on.'}, 'finished': False, 'step': state['step']}
        return {'observation': {'results': []}, 'finished': False, 'step': state['step']}
    ProxyClient.handler = respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in TOOLS]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline probe', 'tools': tools, 'max_steps': 60}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(ROLES)
    ep.brief = {'roles': dict(ROLES), 'buy_args': {}, 'refuse_args': {}, 'pick': 'any', 'budget_scope': None, 'process': PROCS[proc]}
    ep.items = [m.Item(name, shelf, 1, []) for name, shelf in NAMES[:n_items]]
    ep.msg_limit, ep.msg_used = limit, 0
    ep.process = []
    ep.read_process(ep.brief)
    ep.reserve, ep.held = 0, 0
    if arm == 'v12':
        ep.keep_messages()
    else:
        src_keep(ep)
    reserve, held, free0 = ep.reserve, ep.held, ep.msgs_free()
    ep.widen = lambda: None
    ep.plan_lanes = lambda count: {i + 1: [f'{NAMES[i][0]} {l}' for l in LANES] for i in range(n_items)}
    ep.hear = lambda sent, models=None, sizes=None: {}
    err = None
    try:
        ep.interview()
        n_interview = len(log)
        chose = appr = False
        # choose gate (v12 only; the source has no gate('choose')): one message before the first cart call
        if arm == 'v12' and any(p['when'] == 'choose' and p['messages'] for p in ep.process) and ep.msg_used < ep.msg_limit:
            if ep.send([(1, '', 'Which brand would you like me to look at first?')], 1):
                ep.gate_msgs += 1; chose = True
        n_before_buy = len(log)
        late = ep.late_question()
        n_late = len(log) - n_before_buy
        # order gate at the buy call: the approval message, if any is left
        if any(p['when'] == 'order' and p['messages'] for p in ep.process) and ep.msg_used < ep.msg_limit:
            if ep.send([(1, '', 'The basket holds the items; shall I go ahead and order?')], 1):
                ep.gate_msgs += 1; appr = True
    except Exception as exc:
        err = f'{type(exc).__name__}: {exc}'[:160]
        n_interview = len(log)
    widths = []
    for t in log:
        t = t or ''
        body = t[len('What '):t.find(' would you like')] if t.startswith('What ') else t
        widths.append(len([x for x in body.replace(' or ', ', ').split(', ') if x.strip()]))
    return {'reserve': reserve, 'held': held, 'free0': free0, 'interview_widths': widths[:n_interview], 'late_widths': [len(log) and widths[n_before_buy + i] for i in range(n_late)] if not err else [], 'chose': chose if not err else None, 'appr': appr if not err else None, 'unused': ep.msg_limit - ep.msg_used, 'err': err}

rows = []
GATES = True
for proc in PROCS:
    for n_items in (2, 3):
        for limit in (2, 3, 4, 5, 6):
            a = run(n_items, limit, proc, 'v12'); b = run(n_items, limit, proc, 'srcres')
            same = (a['interview_widths'], a['late_widths']) == (b['interview_widths'], b['late_widths'])
            rows.append((proc, n_items, limit, a, b, same))
            print(f"{proc:16s} it{n_items} L{limit}: v12 q{a['interview_widths']} late{a['late_widths']} choose={int(a['chose'])} appr={int(a['appr'])} unused={a['unused']} | src q{b['interview_widths']} late{b['late_widths']} choose={int(b['chose'])} appr={int(b['appr'])} unused={b['unused']} {a['err'] or ''}{b['err'] or ''}")

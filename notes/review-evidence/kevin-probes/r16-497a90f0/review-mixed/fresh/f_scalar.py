"""Fresh two-direction tests of the declared-scalar consent gate (X0-N3 repair), team CartWorld (approval procedure).
The scripted planner (team pattern) labels the approval passed after any reply, so the agent's own gate decides.
Correct: BUY only for an affirmative text reply or a declared boolean true. Never for false / ints / acks / a
schema of another type. Also probes a list-typed JSON-schema 'type' (valid JSON Schema) for crashes.
Usage: f_scalar.py X0|X1 new|old"""
import sys, os
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
from test_mixed_r4_remediation import P
from test_mixed_alternate_contracts import TransactionProxy
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/'
R = '/work/_tensor/oro/private/oro/implementations/mixed_adaptive/'
PATHS = {('X0', 'new'): R + 'agent.py', ('X0', 'old'): OLD + 'x0_v18.py', ('X1', 'new'): R + 'alternate.py', ('X1', 'old'): OLD + 'x1_v16.py'}
eng, ver = sys.argv[1], sys.argv[2]
CASES = [  # (schema, reply, label, should_buy)
    ({'type': 'boolean'}, False, 'declared boolean false', False),
    ({'type': 'integer'}, 1, 'declared integer 1', False),
    ({'type': 'number'}, True, 'declared number + bare true', False),
    ({'type': 'string'}, True, 'declared string + bare true', False),
    (None, {'value': True}, 'undeclared {"value": true}', False),
    (None, [True], 'undeclared [true]', False),
    (None, 'true', 'undeclared text "true"', None),
    (None, 'Yes, go ahead.', 'undeclared text "Yes, go ahead."', True),
    ({'type': 'boolean', 'description': 'shopper approval'}, True, 'declared boolean (+description) true', True),
    ({'type': ['boolean', 'null']}, True, 'declared type list [boolean,null] true', None),
    ({'type': 'object', 'properties': {'approved': {'type': 'boolean'}}}, {'approved': True}, 'declared object {approved:true}', None),
]
for schema, reply, label, should in CASES:
    class World(P.CartWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope['action']['name'] == 'AskShopper': self.approved = self.proposal()
            return result
    w = World(reply=reply)
    tool = next(t['function'] for t in w.tools if t['function']['name'] == 'AskShopper')
    if schema is None: tool.pop('response_schema', None)
    else: tool['response_schema'] = schema
    m = P.C.load(PATHS[eng, ver])
    proxy = P.ScriptedProxy(w) if eng == 'X0' else TransactionProxy(w)
    m.ProxyClient = lambda **kw: proxy
    try:
        m.agent_main(w.episode()); err = ''
    except Exception as e:
        err = 'EXC %s: %s' % (type(e).__name__, str(e)[:80])
    bought = bool(w.bought)
    verdict = '' if should is None else ('ok' if bought == should else 'WRONG' if bought and not should else 'LOST')
    print('%s %s %-40s -> %-10s steps=%-2d asks=%d %s %s' % (eng, ver, label, ('BUY ' + w.bought[-1]) if w.bought else 'UNFINISHED', len(w.calls), sum(c['name'] == 'AskShopper' for c in w.calls), verdict, err))

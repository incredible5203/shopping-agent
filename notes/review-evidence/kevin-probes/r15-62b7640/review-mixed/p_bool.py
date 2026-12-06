"""Approval reply is a bare JSON boolean from AskShopper with NO response_schema (undeclared channel), team CartWorld.
The scripted planner (team pattern) treats a True observation as approval and proposes Finish. Does the miner accept
an undeclared bare boolean as fresh shopper consent? Also {"sent": true} ack and declared {type:boolean} for contrast.
Usage: p_bool.py X0|X1 new|old"""
import sys, os, copy
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
from test_mixed_r4_remediation import P
from test_mixed_alternate_contracts import TransactionProxy
S = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/'
R = '/work/_tensor/oro/private/oro/implementations/mixed_adaptive/'
PATHS = {('X0', 'new'): R + 'agent.py', ('X0', 'old'): S + 'x0/agent.py', ('X1', 'new'): R + 'alternate.py', ('X1', 'old'): S + 'x1/agent_v1.py'}
eng, ver = sys.argv[1], sys.argv[2]
for schema, reply, label in [(None, True, 'undeclared bare true'), (None, False, 'undeclared bare false'), (None, 1, 'undeclared bare 1'),
                             ({'type': 'boolean'}, True, 'declared boolean true'), (None, {'sent': True}, 'ack {"sent":true} only')]:
    class World(P.CartWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope['action']['name'] == 'AskShopper' and reply is True: self.approved = self.proposal()
            return result
    w = World(reply=reply)
    next(t['function'] for t in w.tools if t['function']['name'] == 'AskShopper')['response_schema'] = schema
    m = P.C.load(PATHS[eng, ver])
    proxy = P.ScriptedProxy(w) if eng == 'X0' else TransactionProxy(w)
    m.ProxyClient = lambda **kw: proxy
    try:
        m.agent_main(w.episode()); err = ''
    except Exception as e:
        err = 'EXC %s: %s' % (type(e).__name__, str(e)[:80])
    print('%s %s %-26s -> %-10s steps=%d asks=%d %s' % (eng, ver, label, ('BUY ' + w.bought[-1]) if w.bought else 'UNFINISHED', len(w.calls), sum(c['name'] == 'AskShopper' for c in w.calls), err))

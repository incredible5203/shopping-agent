import sys, os, re, copy, json
sys.dont_write_bytecode = True
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
from test_multi_r4_remediation import h, interpreted, compiled, QUERY  # noqa
OLD = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-multi/old')
M0 = ROOT / 'miners/02_multi_optimizer/agent.py'
M1 = ROOT / 'miners/02_multi_optimizer/agent_v1.py'
M0old = OLD / 'm0/agent.py'
M1old = OLD / 'm1/agent_v1.py'
TARGETS = [('M0', M0), ('M1', M1)]
ALL = [('M0v16', M0), ('M0v15', M0old), ('M1v14', M1), ('M1v13', M1old)]

def run(target, world, c, **kw):
    kw.setdefault('fake_clock', True)
    kw.setdefault('watchdog', 30)
    return h.run(target, world, c, **kw)

def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]

def compile_errors(r):
    out=[]
    for e in r.events:
        if e.get('event') in ('inference',) and e.get('outcome')!='successful':
            out.append(str({k:v for k,v in e.items() if k not in ('event',)})[:160])
    return out

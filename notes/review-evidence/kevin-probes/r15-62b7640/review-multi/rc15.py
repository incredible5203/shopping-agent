"""Round-15 review helpers (scratch). Imports the repo test harness read-only."""
import sys, os, re, copy, json
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
from test_multi_r4_remediation import h, interpreted, compiled, QUERY  # noqa
HERE = Path(__file__).resolve().parent
M0 = ROOT / 'miners/02_multi_optimizer/agent.py'          # v18 (new)
M1 = ROOT / 'miners/02_multi_optimizer/agent_v1.py'       # v16 (new)
M0old = HERE / 'old/m0/agent.py'                          # v17 @5963aa9
M1old = HERE / 'old/m1/agent_v1.py'                       # v15 @5963aa9
NEW = [('M0v18', M0), ('M1v16', M1)]
ALL = [('M0v18', M0), ('M0v17', M0old), ('M1v16', M1), ('M1v15', M1old)]

def run(target, world, c, **kw):
    kw.setdefault('fake_clock', True)
    kw.setdefault('watchdog', 30)
    return h.run(target, world, c, **kw)

def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]

def compile_count(r):
    return sum(1 for p in r.proxy.requests if r.proxy.purpose(p) == 'compile')

def money_retry(c, quote):
    def retry(n, payload, proxy):
        if proxy.purpose(payload) != 'compile': return NotImplemented
        rep = json.loads(payload['messages'][-1]['content']).get('repair', {})
        out = copy.deepcopy(c)
        if rep and out.get('budget'): out['money_uncertainty'] = {'quote': quote}
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}], 'usage': {'cost': 0.001}}
    return retry

def is_engine1(target):
    return Path(target).name in ('agent_v1.py', 'alternate.py')

def tally(rows):
    out = {}
    for k, v in rows:
        out.setdefault(k, {}).setdefault(v, 0)
        out[k][v] += 1
    return out

def summary(rows):
    for k, v in tally(rows).items(): print('SUMMARY', k, dict(sorted(v.items())), 'of', sum(v.values()), flush=True)

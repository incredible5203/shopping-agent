"""Round-16 review helpers. Imports the repo test harness read-only (h = Wesley r7 h7 via tests)."""
import sys, os, re, copy, json
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
from test_multi_r4_remediation import h, interpreted  # noqa
LIVE = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-multi/live/submitted')
CUR = [('M0v19', ROOT / 'implementations/multi_optimizer/agent.py'), ('M1v17', ROOT / 'implementations/multi_optimizer/alternate.py')]
PREV = [('M0v18', LIVE / 'agent_62b.py'), ('M1v16', LIVE / 'agent_v1_62b.py')]
ALL = CUR + PREV

def run(target, world, c, **kw):
    kw.setdefault('fake_clock', True); kw.setdefault('watchdog', 30)
    return h.run(target, world, c, **kw)

def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]

def compile_count(r):
    return sum(1 for p in r.proxy.requests if r.proxy.purpose(p) == 'compile')

def summary(rows):
    out = {}
    for k, v in rows:
        out.setdefault(k, {}).setdefault(v, 0); out[k][v] += 1
    for k, v in out.items():
        print('SUMMARY', k, dict(sorted(v.items())), 'of', sum(v.values()), flush=True)

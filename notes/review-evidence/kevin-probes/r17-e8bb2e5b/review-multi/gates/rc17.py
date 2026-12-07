"""rc16 clone with CUR = e8bb2e5b sources and PREV = 497a90f0 copies (only the version pins differ)."""
import sys, os, re, copy, json, collections
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
from test_multi_r4_remediation import h, interpreted  # noqa
PREVD = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/prev')
CUR = [('M0v20', ROOT / 'implementations/multi_optimizer/agent.py'), ('M1v18', ROOT / 'implementations/multi_optimizer/alternate.py')]
PREV = [('M0v19', PREVD / 'agent_v19.py'), ('M1v17', PREVD / 'alternate_v17.py')]
ALL = CUR + PREV
def run(target, world, c, **kw):
    kw.setdefault('fake_clock', True); kw.setdefault('watchdog', 30)
    return h.run(target, world, c, **kw)
def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]
def compile_count(r):
    return sum(1 for p in r.proxy.requests if r.proxy.purpose(p) == 'compile')
def summary(rows):
    out = collections.OrderedDict()
    for k, v in rows:
        out.setdefault(k, collections.Counter())[v] += 1
    for k, v in out.items():
        print('SUMMARY', k, dict(sorted(v.items())), 'of', sum(v.values()), flush=True)

"""Shared helpers for r17 fresh gate tests (read-only imports of tests/; no file writes)."""
import sys, os, json, re, copy, collections
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
ROOT = '/work/_tensor/oro/private/oro'
sys.path.insert(0, ROOT + '/tests')
import r16_live_worlds as L
import test_six_candidate_r16_multi_live_acceptance as T
PREV = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/prev'
PATHS = {'M0v20': ROOT + '/implementations/multi_optimizer/agent.py', 'M1v18': ROOT + '/implementations/multi_optimizer/alternate.py',
         'M0v19': PREV + '/agent_v19.py', 'M1v17': PREV + '/alternate_v17.py'}
CUR = ['M0v20', 'M1v18']; ALLV = ['M0v20', 'M1v18', 'M0v19', 'M1v17']
def eng(name): return 'M0' if name.startswith('M0') else 'M1'
def team_run(name, world, responder=None, **kw):
    responder = responder or T.Responder(world, eng(name))
    return L.run_engine(L.load_engine(eng(name), path=PATHS[name]), world, responder, watchdog=kw.pop('watchdog', 90), **kw), responder
def last_stop(r):
    ev = [e for e in r.events if e.get('event') in ('blocked', 'episode')]
    return (ev[-1].get('stage'), str(ev[-1].get('reason') or ev[-1].get('outcome'))[:80]) if ev else (None, None)
def summary(rows):
    out = collections.OrderedDict()
    for k, v in rows:
        out.setdefault(k, collections.Counter())[v] += 1
    for k, v in out.items():
        print('SUMMARY', k, dict(sorted(v.items())), 'of', sum(v.values()), flush=True)

def v19_compat(contract_fn):
    """For the 497a90f0 engines only: the team's honest contract uses clause targets max_steps/decline_scope that M0 v19
    cannot represent; drop those two targets (sentence stays covered, as a target-less procedure)."""
    def c(w, e):
        row = contract_fn(w, e)
        for cl in row.get('clauses', []):
            cl['targets'] = [t for t in cl['targets'] if t not in ('max_steps', 'decline_scope')]
        return row
    return c
def responder_for(name, world, **kw):
    contract = kw.pop('contract', None) or (lambda w, e: T.honest_contract(w, e))
    if name in ('M0v19', 'M1v17'):
        contract = v19_compat(contract)
    return T.Responder(world, eng(name), contract=contract, **kw)

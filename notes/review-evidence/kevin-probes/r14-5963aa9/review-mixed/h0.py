"""r14 X0 helpers: wraps the r13 hx0 runner (read-only import) with step limits, observation
recording, LivePlan capture and a v16 comparison copy. Prints only; writes nothing."""
import sys, copy, json, io, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes')
import hx0
from hx0 import RecordedTF6World
R = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/'
hx0.VERSIONS['v16'] = R + 'old/x0_v16.py'
CAPS = []
_orig_load = hx0.load
def _load(v='new'):
    m = _orig_load(v)
    oi = m.LivePlan.__init__
    def init(self, *a, **k):
        oi(self, *a, **k); CAPS.append(self)
    m.LivePlan.__init__ = init
    return m
hx0.load = _load

class LimWorld(RecordedTF6World):
    """RecordedTF6World with an enforced step limit (stated in policy_view.max_steps) and an
    observation log keyed by step."""
    limit = None
    def episode(self):
        ep = super().episode()
        if self.limit: ep['environment']['policy_view']['max_steps'] = self.limit
        return ep
    def respond(self, envelope):
        out = super().respond(envelope)
        if self.limit and len(self.calls) >= self.limit and not self.finished:
            self.finished = True; out['finished'] = True
        return out

def quiet_run(world, version='new', **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        w, tele = hx0.run(world, version, verbose=False, **kw)
    return w, tele, buf.getvalue()

def calls(w):
    return [c['name'] + '(' + str(c['args'].get('sku') or c['args'].get('product_id') or c['args'].get('content', '')[:20] or c['args'].get('query', '')) + ')' for c in w.calls]

def event_steps(w):
    """1-based steps whose observation carried a market_event, with the action and target."""
    out = []
    for i, (c, o) in enumerate(zip(w.calls, w.observations), 1):
        if isinstance(o, dict) and 'market_event' in o:
            out.append((i, c['name'], c['args'].get('sku'), o['market_event'].get('target'), o['market_event'].get('kind')))
    return out

def sweep(make_world, version='new', lo=1, hi=30, **kw):
    res = []
    for n in range(lo, hi + 1):
        w = make_world(); w.limit = n
        w, tele, _ = quiet_run(w, version, **kw)
        res.append((n, w.outcome, len(w.calls)))
    return res

def fmt_sweep(res):
    first = next((n for n, o, s in res if o.startswith('BUY')), None)
    outcomes = {}
    for n, o, s in res: outcomes.setdefault(o, []).append(n)
    monotone = first is not None and all(o.startswith('BUY') for n, o, s in res if n >= first)
    return 'min=%s monotone_after_min=%s outcomes=%s' % (first, monotone, {k: (v[0], v[-1], len(v)) for k, v in outcomes.items()})

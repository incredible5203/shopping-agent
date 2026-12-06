"""r14 X1 helpers: wraps the r13 hx1 helpers (read-only import) with an observation log, events
on chosen actions, and a v14 comparison copy. Prints only; writes nothing."""
import sys, copy, io, contextlib
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes')
import hx1
from hx1 import trigger_goals, TModel, summary, QUOTE
import common as c1
from worlds import RealTF6World
R = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/')
hx1.VERSIONS['v14'] = R / 'old/x1_v14.py'

class W1(RealTF6World):
    """mode normal/stockout; extra_event: (action_name, sku_trigger, event_dict, side_effect) delivered once."""
    def __init__(self, mode='normal', extra_events=(), **kw):
        super().__init__(mode, **kw)
        self.extra_events = list(extra_events); self.observations = []; self.fired = set()
    def handle(self, name, args):
        out = super().handle(name, args)
        for i, (act, sku, event, effect) in enumerate(self.extra_events):
            if i in self.fired or name != act or (sku and args.get('sku') != sku): continue
            self.fired.add(i)
            if effect: effect(self)
            if isinstance(out, dict): out = dict(out); out['market_event'] = copy.deepcopy(event)
        return out
    def respond(self, envelope):
        r = super().respond(envelope)
        self.observations.append(copy.deepcopy(r['observation']))
        return r

def event_steps(w):
    out = []
    for i, (c, o) in enumerate(zip(w.calls, w.observations), 1):
        if isinstance(o, dict) and 'market_event' in o:
            out.append((i, c['name'], c['args'].get('sku'), o['market_event'].get('target'), o['market_event'].get('kind')))
    return out

def go(world, version='new', goals_kw=None, force=None, model=None):
    m = hx1.load(version)
    mdl = model or TModel(world, lambda q: trigger_goals(q, **(goals_kw or {})), force=force)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c1.run(m, world, mdl)
    wf = m._captured[-1]
    return world, wf

def calls(w):
    return [c['name'] + '(' + ','.join(str(v)[:12] for v in c['args'].values() if not isinstance(v, dict)) + ')' for c in w.calls]

def sweep(make_world, version='new', lo=1, hi=30, **kw):
    res = []
    for n in range(lo, hi + 1):
        w = make_world(n)
        w, wf = go(w, version, **kw)
        res.append((n, ('BUY ' + str(w.orders[-1])) if w.orders else 'UNFINISHED', len(w.calls)))
    return res

def fmt_sweep(res):
    first = next((n for n, o, s in res if o.startswith('BUY')), None)
    outcomes = {}
    for n, o, s in res: outcomes.setdefault(o, []).append(n)
    monotone = first is not None and all(o.startswith('BUY') for n, o, s in res if n >= first)
    return 'min=%s monotone_after_min=%s outcomes=%s' % (first, monotone, {k: (v[0], v[-1], len(v)) for k, v in outcomes.items()})

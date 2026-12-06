"""X0 V1b fixed: targetless stockout delivered on the SEARCH observation (injected after the harness's search
reduction so it is actually delivered). Red truly in stock. natural / refresh / force-beige. Usage: v18|v17"""
import sys, copy
from ew0 import *
class SW(RW):
    def __init__(self):
        super().__init__('normal'); self.fired = None
    def respond(self, envelope):
        out = super().respond(envelope)
        if self.fired is None and envelope['action']['name'] == 'search':
            self.fired = len(self.calls)
            out = copy.deepcopy(out); out['observation']['market_event'] = ev(target=DROP); self.observations[-1] = copy.deepcopy(out['observation'])
        return out
V = sys.argv[1]
for pname, extra in (('natural', {}), ('refresh', dict(pre_action=refresh)), ('force-beige', dict(select=force_beige_after))):
    w, s = run0(SW(), V, **extra)
    print('[%s] V1b targetless stockout on search (delivered) %-11s -> %-14s steps=%d delivered=%s calls=%s' % (V, pname, w.outcome, len(w.calls), delivered(w), calls(w)))
print('[%s] sweep natural: %s' % (V, fmt(sweep0(SW, V))))

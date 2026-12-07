"""Narrative-sentence false stop: does an honest REPAIR recover? First compile labels the narrative 'context' (rejected);
the repair relabels it kind X with no targets. Reports compile acceptance / correct per relabel kind."""
from common17 import *
TASK = 't-56b3551396'
NARR = [" I had to bin the old pair after the rain.", " I've got to say the old ones were comfy."]
rows = []
for name in CUR:
    for extra in NARR:
        for kind in ('condition', 'preference', 'procedure', 'item'):
            w = L.LiveWorld(TASK, terminal='direct'); w.query += extra
            calls = {'n': 0}
            def contract(ww, e, kind=kind, extra=extra):
                calls['n'] += 1
                lab = 'context' if calls['n'] == 1 else kind
                return T.honest_contract(ww, e, extra={extra.strip(): (lab, [])})
            resp = T.Responder(w, eng(name), contract=contract)
            r, _ = team_run(name, w, resp)
            v = 'ok' if r.verdict.correct else ('WRONG' if w.orders else 'stop')
            rows.append(((name, kind), v))
            print(f"{name} relabel->{kind:10s} {extra!r:48s} -> {v:5s} compiles={resp.purposes.count('compile')} env={len(w.calls)} stop={last_stop(r)}", flush=True)
summary(rows)

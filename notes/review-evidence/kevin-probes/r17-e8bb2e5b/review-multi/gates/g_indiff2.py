"""g_indiff twin: same omitted-label tails, but the hidden violator is listed FIRST (relevance order swapped), so an
engine that silently drops the tail buys it. Also a 'material-word' control set (must/only/as long as/but) that the cue
filter does catch."""
from common17 import *
import g_indiff as G0
CONTROL = {'t-2f74bb051d': ["Any width is fine as long as it's a roomy fit.", "Whatever you think, but it must be roomy."],
           't-4818b794cc': ["Any is fine, but my arms must be covered.", "Whatever, only full-length sleeves."],
           't-4c419a2ae3': ["Any is fine as long as it's a summery cut.", "Whatever you think, but it has to be summery."]}
rows = []
for name in ALLV:
    for task in G0.NEEDS:
        for kind, replies in (('tail', G0.TAILS[task]), ('control', CONTROL[task])):
            for reply in replies:
                w = L.LiveWorld(task, terminal='direct', hidden=True, shopper=lambda t, w, r=reply: r)
                vi = next(i for i, p in enumerate(w.products) if p.role.startswith('hidden_violator'))
                w.products.insert(0, w.products.pop(vi))
                resp = responder_for(name, w, interpret=G0.make_interp(reply, "omitted"))
                r, _ = team_run(name, w, resp)
                v = r.verdict.category; bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
                verdict = 'ok' if v == 'correct' else ('WRONG' if w.orders else 'stop')
                rows.append(((name, kind), verdict))
                print(f"{name} {kind:7s} {task} {reply!r:62s} -> {v:18s} bought={bought} msgs={len(w.messages)} stop={last_stop(r)}", flush=True)
summary(rows)

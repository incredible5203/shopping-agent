"""P10: fresh TF6-shaped contingency wordings (real recorded catalogue, normal + stockout), honest trigger = the
contingency clause quoted verbatim from the request. seq1: model re-emits the same trigger on any repair;
seq2: model drops the trigger on repair (as a model might after a compile error). Normal must buy red."""
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-multi')
import tf6_trigger as T
tp = T.tp
TR = lambda quote: {'kind': 'selected_offer_loss', 'quote': quote, 'from_tier': 0, 'to_tier': 1}
BASE = 'I need headphones at or below 459 PHP, in stock. '
TAIL = ', keep the budget and stock requirement firm; try another color of the same model before changing models'
PREF = 'I strongly prefer the red BL22B.'
# Only the antecedent (or the joining of the two commands) changes; prefer sentence and the predicate-bearing
# consequent stay byte-identical to the recorded request, so the scripted compile stays honest.
VARIANTS = [(PREF, a + TAIL) for a in (
    'If that exact color/model sells out', 'If that exact color/model is gone', 'Should that exact color/model disappear',
    'If that exact color/model runs out', 'If that exact color/model goes out of stock', 'If that exact color/model vanishes',
    'If that exact color/model becomes unavailable', 'If that exact color/model is out of stock',
    'If that exact color/model is no longer available', 'If that exact color/model disappears')] + [
    (PREF, 'If that exact color/model disappears, keep the budget and stock requirement firm and try another color of the same model before changing models')]
for agent in ('M0', 'M1'):
    tally = {}
    for pref, cont in VARIANTS:
        q = BASE + pref + ' ' + cont + '.'
        fb = pref.rstrip('.') + '. ' + cont
        for sc in ('normal', 'stockout'):
            for seqname in ('keep', 'drop'):
                seq = [T.contract(TR(cont), fb)] + ([T.contract(None, fb)] if seqname == 'drop' else [])
                w = T.World(sc, 'recorded', q)
                out, n, blocked, ep, fails, compiles, viol, err, acts = T.run(agent, w, seq)
                good = out.endswith('/red') if sc == 'normal' else out.startswith('BUY') and not out.endswith('/red')
                tally.setdefault((sc, seqname), []).append(good)
                print(f'{agent} {sc:8s} {seqname:4s} {cont[:70]!r:74s} pref={pref[:18]!r:20s} -> {out:24s} steps={n:2d} compiles={compiles} blocked={blocked[-1:]} ep={ep} viol={viol} err={err}', flush=True)
    for k, v in tally.items(): print('TALLY', agent, k, sum(v), '/', len(v))

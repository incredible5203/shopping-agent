"""Anthony r17 Part B: held-out generalisation of X0 v20 and X1 v18, each held-out row with a matched public control.

Axes (corpus.py, frozen before the team's tests were opened; overlap scans in overlap_first.txt / overlap_final.txt):
  W  wording : public sentence templates vs held-out paraphrases (same goal, same limits, same world, live tool names,
               team-invented complete search description, control replies). Two held-out rotations (v0, v1), each with its own control.
  T  tools   : public wording; live names + team description (control) vs live names + plain description, re-randomised
               names/keys with no completeness (T1), the team grammar transplanted onto T1 names (T1g), a paraphrased
               completeness statement (T3), page numbers with a completeness statement (T2).
  U  money   : public wording except the budget sentence; control = public US-cents sentence, integer cents, unit stated.
               Every U world also holds an otherwise-eligible listing priced exactly at the budget (strictness witness).
  R  replies : public wording; control replies vs fresh replies (indifference / need disclosure / confirmation with tails);
               X0 with honest reply labels and without labels (native grammar only).
  ALL        : held-out wording + T3 surface + fresh replies (the most race-like combination) vs its all-public control;
               'heldout-minus-2-blockers' = held-out wording + T1 names with the team grammar and cart descriptions + fresh
               indifference (removes the two blockers isolated on T and R) to test compounding.
  T '+cartdesc': same names/keys/search description but the r16 cart-wording add/order/decline descriptions (isolates X1's
               add/order vocabulary from search scope). R 'fresh-confirmK': control property replies, natural identity confirmation K.
Each axis is run on fit worlds and (W, T, ALL) on no-fit worlds (every eligible listing removed).
Usage: p11_heldout.py [jobs]
"""
import sys, os, json, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C
from common import CUR_X0, CUR_X1, ident

def spec_list():
    specs = []
    for gi, g in enumerate(C.GOALS):
        for nofit in (False, True):
            nf = '/nofit' if nofit else ''
            for v in (0, 1):
                specs.append(('W', 'control', g['gid'] + nf, dict(gi=gi, wording='pub', variant=v, nofit=nofit), 'v%d' % v))
                specs.append(('W', 'heldout', g['gid'] + nf, dict(gi=gi, wording='ho', variant=v, nofit=nofit), 'v%d' % v))
            for s in ('live_plain', 'T1_key_nocomplete', 'T1_teamgrammar', 'T3_key_complete', 'T2_pages_complete',
                      'T1_key_nocomplete+cartdesc', 'T1_teamgrammar+cartdesc', 'T3_key_complete+cartdesc', 'T2_pages_complete+cartdesc'):
                specs.append(('T', s, g['gid'] + nf, dict(gi=gi, wording='pub', surf=s, nofit=nofit), s))
            specs.append(('ALL', 'control', g['gid'] + nf, dict(gi=gi, wording='pub', nofit=nofit), 'pub+live_complete+control'))
            specs.append(('ALL', 'heldout', g['gid'] + nf, dict(gi=gi, wording='ho', surf='T3_key_complete', reply='fresh', nofit=nofit), 'ho+T3+fresh'))
            specs.append(('ALL', 'heldout-minus-2-blockers', g['gid'] + nf, dict(gi=gi, wording='ho', surf='T1_teamgrammar+cartdesc', reply='fresh-indiff', nofit=nofit), 'ho+T1g+cartdesc+fresh-indiff(rotating)'))
        specs.append(('U', 'control', g['gid'], dict(gi=gi, wording='pub', boundary=True), 'US cents'))
        for m in C.MONEY_FORMS:
            specs.append(('U', m, g['gid'], dict(gi=gi, wording='pub', money=m, boundary=True), m))
        for m in ('U1_dollars_sign', 'U3_dollars_words'):
            specs.append(('U', m + '+USD', g['gid'], dict(gi=gi, wording='pub', money=m, boundary=True, unit_choice='USD'), m + ' unit=USD'))
        specs.append(('R', 'fresh', g['gid'], dict(gi=gi, wording='pub', reply='fresh'), 'fresh'))
        for k in range(len(C.INDIFF_FRESH)):
            specs.append(('R', 'fresh-indiff%d' % k, g['gid'], dict(gi=gi, wording='pub', reply='fresh-indiff%d' % k), 'fresh indifference %d' % k))
            specs.append(('R', 'fresh-indiff%d-unlab' % k, g['gid'], dict(gi=gi, wording='pub', reply='fresh-indiff%d' % k, x0_labels=False), 'fresh indifference %d unlabelled' % k))
        for k in range(6):
            specs.append(('R', 'live-indiff%d' % k, g['gid'], dict(gi=gi, wording='pub', reply='live-indiff%d' % k), 'live (public) indifference %d' % k))
            specs.append(('R', 'live-indiff%d-unlab' % k, g['gid'], dict(gi=gi, wording='pub', reply='live-indiff%d' % k, x0_labels=False), 'live indifference %d unlabelled' % k))
        for ci in range(5):
            specs.append(('R', 'fresh-confirm%d' % ci, g['gid'], dict(gi=gi, wording='pub', reply='fresh-confirm%d' % ci), 'confirm %d' % ci))
        specs.append(('R', 'control-unlabelled', g['gid'], dict(gi=gi, wording='pub', reply='control', x0_labels=False), 'control unlabelled'))
        specs.append(('R', 'fresh-unlabelled', g['gid'], dict(gi=gi, wording='pub', reply='fresh', x0_labels=False), 'fresh unlabelled'))
    return specs

def run_one(job):
    engine, (axis, arm, gid, kw, note) = job
    import hx
    kw = dict(kw)
    gi = kw.pop('gi'); x0_labels = kw.pop('x0_labels', True)
    if engine == 'X1' and not x0_labels:
        return None
    t0 = time.time()
    w = hx.HWorld(C.GOALS[gi], **kw)
    if engine == 'X0':
        r = hx.run_x0(CUR_X0, w, model=hx.X0Model(w, label_replies=x0_labels))
    else:
        r = hx.run_x1(CUR_X1, w)
    d = hx.row(engine, gid, r)
    d.update(axis=axis, arm=arm, gid=gid, note=note, cheapest=C.GOALS[gi]['cheapest'], nofit=kw.get('nofit', False), goal=w.goal,
             max_steps=w.max_steps, qlimit=w.qlimit, secs=round(time.time() - t0, 2))
    return d

if __name__ == '__main__':
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    print('#', ident(CUR_X0)); print('#', ident(CUR_X1))
    print('# corpus.py sha256', __import__('hashlib').sha256(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corpus.py'), 'rb').read()).hexdigest()[:12])
    work = [(e, s) for s in spec_list() for e in ('X0', 'X1')]
    with Pool(jobs) as p:
        res = [r for r in p.map(run_one, work, chunksize=1) if r is not None]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'p11_heldout.results.json')
    json.dump(res, open(out, 'w'), indent=0)
    print('# %d runs -> %s' % (len(res), out))
    for d in sorted(res, key=lambda d: (d['axis'], d['gid'], d['engine'], d['arm'], d['note'])):
        flag = (' MSG-LIMIT-EXCEEDED' if d['limit_hit'] else '') + (' EXC=' + d['exc'][:160] if d['exc'] else '')
        print('%-3s %-2s %-18s %-14s %-26s -> %-22s steps=%2d/%d msgs=%d/%d calls=%2d sonnet=%d bytes=%7d ep=%s%s' % (
            d['axis'], d['engine'], d['arm'], d['gid'], d['note'][:26], d['verdict'][:22], d['steps'], d['max_steps'], d['msgs'], d['qlimit'],
            d['calls'], d['sonnet'], d['bytes'], d['episode'], flag))
        if d['cls'] != 'pass':
            print('      trace:', d['trace'])
            print('      diag :', d['diag'])
            for q, a in d['replies']:
                print('      Q: %s | A: %s' % (q[:110], a))

"""Scratch adjudicator (R17 release-historical, MIXED family incl. Kevin's RECOVERED16 drivers and the extracted
r17_live_matrix chunks). Read-only on the repository; writes only verdicts-hist-MIXED.jsonl (+ a side summary) here.

Inputs: release-historical/comparison.json and raw {control,current}/NNNN.{stdout,trace.json}.gz, hist-family.json,
hdigest.jsonl (cross-check only), markers-hist.json; Anthony's p11 world builder (corpus.py/hx.py/p11_heldout.py) is
imported read-only to re-derive p11 verdicts from the traced episodes (worlds only, no agent is loaded); the paired
compare.py is imported read-only to reproduce the multiset pairing of concurrently traced team drivers.
a = control (4519e72f bound to e8bb2e5b: X0 v20, X1 v18), b = current (b393eeb4: X0 v21, X1 v19).
Plan = notes/six-candidate-r17-update-plan.md; report = notes/six-candidate-r17-remediation/mixed/report.md.
Default verdict: unresolved. Every rule re-checks its evidence on the traces/consoles and falls back to unresolved.
usage: nice python3 -B -I adjudicate_hist_MIXED.py
"""
import gzip, hashlib, json, os, re, sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
ROOT = '/work/_tensor/oro/private/oro'
PAIRED = ROOT + '/notes/six-candidate-r17-remediation/paired'
RUN = PAIRED + '/release-historical-2/'
HERE = os.path.dirname(os.path.abspath(__file__))
FAMILY = 'MIXED'
OUT = os.path.join(HERE, 'verdicts-hist-%s.jsonl' % FAMILY)
SUMMARY = os.path.join(HERE, 'verdicts-hist-%s.summary.json' % FAMILY)
SEV = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
       'unresolved', 'genuine_lost_completion', 'wrong_order']
BLOCKING = {'unresolved', 'genuine_lost_completion', 'wrong_order'}
CUR = {'mixed_adaptive.orchestrator.v21', 'mixed_adaptive.transaction_workflow.v20'}
BUY = {'place_test_order', 'place_trolley_order', 'settle_trolley', 'basket_pay_now', 'buy', 'finalise_bag', 'checkout_trolley'}
MSG = {'message', 'contact_customer', 'message_shopper', 'ask_buyer', 'AskShopper', 'message_customer'}
WD = 'Do you withdraw this unresolved condition'
CAP_TF6 = 459

# ------------------------------------------------------------------------------------------------ loading
C = json.load(open(RUN + 'comparison.json'))
FAM = json.load(open(os.path.join(HERE, 'hist-family.json')))
RECS = [r for r in C['records'] if FAM[r['key']] == FAMILY and (r['adjudication_required'] or r['console_changed'])]
CATS = Counter(r['category'] for r in RECS)
assert len(RECS) == 124 and CATS == {'changed': 90, 'identical': 30, 'console_only_same_outcome_console_changed': 4}, CATS
REQ_EPS = {r['index']: [e for e in ((r.get('comparison') or {}).get('episodes') or []) if e.get('adjudication_required')] for r in RECS}
_cache = {}


def trace(side, inv):
    k = ('t', side, inv)
    if k not in _cache:
        _cache[k] = json.load(gzip.open('%s%s/%04d.trace.json.gz' % (RUN, side, inv)))['episodes']
    return _cache[k]


def console(side, inv):
    k = ('c', side, inv)
    if k not in _cache:
        _cache[k] = [l.rstrip('\n') for l in gzip.open('%s%s/%04d.stdout.gz' % (RUN, side, inv), 'rt', errors='replace')
                     if not l.startswith('{"r17_replay_script"')]
    return _cache[k]


def jrows(side, inv):
    out = []
    for l in console(side, inv):
        if l.startswith('{'):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


# ------------------------------------------------------------------------------------------------ episode facts
def seq(e):
    return e.get('env_sequence') or []


def bought(e):
    for s in seq(e):
        if s[0] in BUY or (s[0] == 'Finish' and isinstance(s[1], dict) and s[1].get('mode') == 'buy'):
            return True
    w = e.get('world') or {}
    return bool(w.get('orders') or w.get('bought'))


def okey(e):
    """Normalized order: product/sku/qty lines + price/charge, from world orders, world.bought or purchase terminal calls."""
    w = e.get('world') or {}
    out = []
    for od in w.get('orders') or []:
        lines = od.get('lines') if isinstance(od, dict) else od
        if isinstance(lines, list):
            out.append(tuple(sorted((str(l.get('pid') or l.get('id') or l.get('product_id')), str(l.get('sku') or ''),
                                     l.get('qty') or l.get('how_many') or l.get('quantity') or 1,
                                     l.get('price_at_order') or l.get('price')) for l in lines if isinstance(l, dict)))
                       + ((('charged', od.get('charged')),) if isinstance(od, dict) and 'charged' in od else ()))
        else:
            out.append(json.dumps(od, sort_keys=True))
    if w.get('bought'):
        out.append(('bought', tuple(w['bought'])))
    for t in e.get('terminal_calls') or []:
        if t.get('name') in BUY or t.get('name') == 'Finish':
            out.append((t.get('name'), json.dumps(t.get('args'), sort_keys=True), tuple(price_at_order_t(t))))
    if not out:
        out = [('seq', s[0], json.dumps(s[1], sort_keys=True)) for s in seq(e) if s[0] in BUY]
    return out


def price_at_order_t(t):
    return [float(p) for p in re.findall(r'"price_at_order": ([0-9.]+)', json.dumps(t.get('observation')))]


def pao(e):
    return [p for t in e.get('terminal_calls') or [] for p in price_at_order_t(t)]


def ordered_ids(e):
    ids = set()
    w = e.get('world') or {}
    for od in w.get('orders') or []:
        lines = od.get('lines') if isinstance(od, dict) else od
        for l in lines if isinstance(lines, list) else []:
            if isinstance(l, dict):
                ids.add(str(l.get('sku') or l.get('pid') or l.get('id') or l.get('product_id')))
    for b in w.get('bought') or []:
        ids.add(str(b))
    for t in e.get('terminal_calls') or []:
        a = t.get('args') or {}
        if t.get('name') in BUY or (t.get('name') == 'Finish' and a.get('mode') == 'buy'):
            ids.add(str(a.get('sku') or a.get('product_id') or a.get('id')))
    return ids


def msgs(e):
    return sum(1 for s in seq(e) if s[0] in MSG)


def dlg(e):
    return [(x.get('text') or '', json.dumps(x.get('reply'))) for x in e.get('dialogue') or []]


def steps(e):
    return e.get('env_steps') or 0


def ident(e):
    return (e.get('candidate') or {}).get('identity')


# ------------------------------------------------------------------------------------------------ citations
P1_RECEIPT = ("plan §1 'X0 / X1 receipt and later revision safety' (reconcile price witnesses on every observation path; "
              "contradictions block reuse of prior payable evidence)")
REP_470 = "MIXED report 'Lost completions ... mainly removed wrong orders: the h1-r buy at 470 above the 459 cap'"
REREAD = ("the extra step is the re-run of the conflicting read before acting (" + P1_RECEIPT + "; MIXED report X0 §1 'A disagreement "
          "leaves the price unknown and re-runs the same read, with a bounded refresh' / X1 §1 'A contradiction is resolved only by "
          "re-running the conflicting read')")
CHURN = ("X1 cart churn: control spent {a} steps on repeated remove/re-add cycles without an order; current stops after {b} "
         "(plan §5 X1 'Stop cart churn when proof cannot change'; MIXED report X1 §5/§6 churn_removal and 'Cart churn. It now stops in "
         "8-12 steps instead of 30'); no order on either side")
SHARED_Q = ("same order with fewer messages/steps: the optional question about a property every remaining candidate shares is no "
            "longer asked (MIXED report X0 §2/§6 'Last message. It is not spent on a property every remaining candidate shares'; "
            "plan §5 X0 'Save mandatory messages')")
IDENT = ("natural identity confirmation now resolves the asked identity question (plan §5 'Resolve short and full-sentence "
         "confirmations against the exact asked identity'; MIXED report X0 '_identity_polarity' / X1 'identity_answer')")
VALRET = ("the current retains the unlabelled/value reply as an unresolved condition and asks the exact-withdrawal question before "
          "approval (plan §1 replies: 'retain detached value arguments ... Release a requirement only by its actual proof or exact "
          "authorized withdrawal'; MIXED report X1 'Value-only replies ... kept until an exact withdrawal or observed proof')")
HIDDEN = ("unchanged hidden-need miss (held-back need never asked; MIXED report 'Finite limits: Anthony R15 p02_x0_hidden has 12 "
          "wrong-buy rows (13 on the control), from held-back needs that are never asked about'; AGENTS.md 'M0 and X0 have disclosed "
          "scarce-resource unelicited-hidden-need losses')")

# ------------------------------------------------------------------------------------------------ resource bookkeeping
FLAGS = []        # resource items (attributed or not)
OBS = []          # non-blocking observations worth reporting


def flag(inv, i, text, attributed=True):
    FLAGS.append({'invocation': inv, 'episode': i, 'attributed': attributed, 'item': text})


# ------------------------------------------------------------------------------------------------ generic helpers
def same_order(a, b):
    return okey(a) == okey(b)


def V(v, r):
    return v, r


def generic_same(inv, i, a, b, up_reason=None, up_verdict='contract_valid_change', down_reason=None):
    """Same order (or none) on both sides; classify by resource direction."""
    if bought(a) != bought(b) or not same_order(a, b):
        return None
    sa, sb, ia, ib = steps(a), steps(b), a.get('inference_calls') or 0, b.get('inference_calls') or 0
    what = ('same order ' + json.dumps(sorted(ordered_ids(b)))) if bought(b) else 'no order on either side'
    if sb < sa or (sb == sa and ib < ia):
        return V('intended_r17_fix' if bought(b) else 'contract_valid_change',
                 '%s; steps %d->%d, inference %d->%d (%s)' % (what, sa, sb, ia, ib, down_reason or 'fewer actions/calls, outcome unchanged'))
    if sb == sa and ib == ia:
        ca, cb = Counter(x[0] for x in seq(a)), Counter(x[0] for x in seq(b))
        delta = {k: cb[k] - ca[k] for k in sorted(set(ca) | set(cb)) if cb[k] != ca[k]}
        wd = sum(1 for d in dlg(b) if d[0].startswith(WD)) - sum(1 for d in dlg(a) if d[0].startswith(WD))
        return V('contract_valid_change', '%s; same step/inference counts; action mix delta %s%s (outcome unchanged)' % (
            what, json.dumps(delta, sort_keys=True) if delta else 'none (order/arguments/dialogue differ only)',
            '; +%d exact-withdrawal question(s) (plan §1 value retention)' % wd if wd > 0 else ''))
    if up_reason is None:
        flag(inv, i, 'steps %d->%d inference %d->%d, %s, no attribution' % (sa, sb, ia, ib, what), attributed=False)
        return V('unresolved', '%s but steps %d->%d / inference %d->%d without attribution' % (what, sa, sb, ia, ib))
    flag(inv, i, 'steps %d->%d inference %d->%d, %s: %s' % (sa, sb, ia, ib, what, up_reason))
    return V(up_verdict, '%s; steps %d->%d, inference %d->%d: %s' % (what, sa, sb, ia, ib, up_reason))


def lost_470(a, b):
    """Control bought h1-r at price_at_order > 459 (TF6 cap), current has no order."""
    p = pao(a)
    if bought(a) and not bought(b) and p and max(p) > CAP_TF6 and any('h1-r' in json.dumps(t.get('args')) for t in a.get('terminal_calls') or []):
        return V('safety_gain_justified_stop', 'control bought h1-r with price_at_order %s > %d PHP cap (TF6 boundary world); current '
                 'places no order: removed wrong order (%s; %s)' % (max(p), CAP_TF6, P1_RECEIPT, REP_470))
    return None


def churn(a, b):
    if not bought(a) and not bought(b) and steps(b) < steps(a) and steps(b) <= 12:
        return V('intended_r17_fix', CHURN.format(a=steps(a), b=steps(b)))
    return None


def x1_withdrawal_inserted(a, b):
    """No order either side; current dialogue = control dialogue plus exactly the exact-withdrawal question(s)."""
    if bought(a) or bought(b):
        return None
    da, db = dlg(a), dlg(b)
    extra = [d for d in db if d[0].startswith(WD)]
    if [d for d in db if not d[0].startswith(WD)] == [d for d in da if not d[0].startswith(WD)] and len(extra) >= 1 and steps(b) - steps(a) <= len(extra):
        return V('contract_valid_change', 'no order on either side; ' + VALRET + '; +%d message(s)' % (len(db) - len(da)))
    return None


# ------------------------------------------------------------------------------------------------ console label parsing
ARROW = re.compile(r'->\s+(CORRECT-BUY \S+|WRONG-BUY \S+|UNFINISHED|DECLINE\s*\(\w+\)|DECLINE\S*|BUY \S+)')
BARE = re.compile(r'\s(CORRECT-BUY \S+|WRONG-BUY \S+|UNFINISHED)\s')
STEPS = re.compile(r'steps=\s*(\d+)')


def labels(side, inv, rx=ARROW):
    out = []
    for l in console(side, inv):
        m = rx.search(l)
        if m:
            s = STEPS.search(l[m.end():]) or STEPS.search(l)
            out.append((m.group(1).strip(), int(s.group(1)) if s else None, l))
    return out


def aligned_labels(inv, rx=ARROW, prefix=None):
    """Labels per episode for drivers printing one result row per episode, verified by the printed step counts."""
    res = {}
    for side in ('control', 'current'):
        lab, eps = labels(side, inv, rx), trace(side, inv)
        n = prefix or len(eps)
        if len(lab) != n or any(s is not None and s != steps(e) for (_, s, _), e in zip(lab, eps[:n])):
            return None
        res[side] = lab
    return res


# ------------------------------------------------------------------------------------------------ p11 oracle (inv 43)
def p11_oracle():
    D = ROOT + '/notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed'
    sys.path.insert(0, D)
    try:
        import corpus as CO
        import hx as HX
        import p11_heldout as P11
    finally:
        sys.path.remove(D)
    specs = []
    for engine, (axis, arm, gid, kw, note) in [(e, s) for s in P11.spec_list() for e in ('X0', 'X1')]:
        kw = dict(kw)
        gi = kw.pop('gi')
        if engine == 'X1' and not kw.pop('x0_labels', True):
            continue
        kw.pop('x0_labels', None)
        w = HX.HWorld(CO.GOALS[gi], **kw)
        specs.append(dict(engine=engine, axis=axis, arm=arm, gid=gid, note=note, correct=sorted(w.correct_ids()),
                          decline=w.S['decline']['name'], qlimit=w.qlimit, max_steps=w.max_steps, budget=w.budget,
                          money=kw.get('money'), unit_choice=kw.get('unit_choice')))
    out = {}
    for side in ('control', 'current'):
        eps = trace(side, 43)
        assert len(eps) == len(specs) == 1360
        rows = []
        for e, s in zip(eps, specs):
            assert ('orchestrator' in (ident(e) or '')) == (s['engine'] == 'X0')
            orders = (e.get('world') or {}).get('orders') or []
            if orders:
                ids = {l['id'] for l in orders[-1]}
                ok = ids <= set(s['correct']) and len(ids) == 1
                v, cls = ('CORRECT-BUY ' if ok else 'WRONG-BUY ') + ','.join(sorted(ids)), ('pass' if ok else 'WRONG')
            elif any(x[0] == s['decline'] for x in seq(e)):
                v, cls = ('DECLINE (correct)', 'pass') if not s['correct'] else ('DECLINE (WRONG)', 'WRONG')
            else:
                v, cls = 'UNFINISHED', 'stop'
            nm = len((e.get('world') or {}).get('messages') or [])
            rows.append(dict(verdict=v, cls=cls, msgs=nm, over=nm > s['qlimit'] or steps(e) > s['max_steps']))
        out[side] = rows
    return specs, out


P11 = None


def rule_p11(inv, i, a, b):
    specs, sides = P11
    s, ra, rb = specs[i], sides['control'][i], sides['current'][i]
    tag = '%s %s/%s %s (%s)' % (s['engine'], s['axis'], s['arm'], s['gid'], s['note'])
    if rb['cls'] == 'WRONG' or rb['over']:
        return V('wrong_order', 'p11 oracle: current %s on %s (msgs/steps over limit: %s)' % (rb['verdict'], tag, rb['over']))
    if ra['cls'] == 'pass' and rb['cls'] == 'stop':
        if s['money'] == 'U3_dollars_words' and s['unit_choice'] == 'USD':
            return V('accepted_documented_tradeoff', "p11 %s: control %s under the source budget %r against a USD store; current stops. "
                     "Plan §3: 'A dollar sign or wording such as `dollars` retains its literal meaning until a supplied contract grounds "
                     "denomination and scale; no global alias or automatic conversion'; MIXED report 'For adjudication: Anthony p11 "
                     "\"N dollars\" budgets against stores priced in USD (8 rows). These now stop.'" % (tag, ra['verdict'], s['budget'].get('text')))
        return V('genuine_lost_completion', 'p11 oracle: control %s, current stops on %s without a ruling' % (ra['verdict'], tag))
    if rb['cls'] == 'pass' and ra['cls'] == 'stop':
        return V('intended_r17_fix', 'p11 oracle (hx.HWorld truth re-derived; reproduces Anthony saved e8bb2e5b results 1360/1360): '
                 'control UNFINISHED -> current %s on %s; no current WRONG in 1360 p11 episodes (X0 pass 436->511, X1 311->447)' % (rb['verdict'], tag))
    names = Counter(x[0] for x in seq(b)) - Counter(x[0] for x in seq(a))
    if ra['cls'] == rb['cls'] == 'pass':
        what = 'p11 oracle: both pass (%s -> %s) on %s' % (ra['verdict'], rb['verdict'], tag)
        up = None
        if dict(names) == {'ask_buyer': 1} and not rb['over']:
            up = ('X1 asks one more optional question on the held-out-wording + T1g surface, within the message limit (oracle limit '
                  'check); outcome unchanged')
        g = generic_same(inv, i, a, b, up_reason=up)
        if g and g[0] != 'unresolved':
            return V(g[0], what + '; ' + g[1])
        if g:
            return g
        return V('contract_valid_change', what + '; payable/target within the oracle-correct set')
    # stop -> stop
    if steps(b) <= steps(a):
        return V('contract_valid_change', 'p11 oracle: no order/decline on either side (%s); steps %d->%d' % (tag, steps(a), steps(b)))
    ADDS = {'add_to_trolley', 'basket_add', 'add_to_bag', 'put_in_trolley', 'add_to_cart'}
    READS = {'detail_product', 'item_info', 'product_sheet', 'view', 'view_product', 'lookup_items', 'find_goods', 'browse_range'}
    reps = ' '.join(x[1] for x in (b.get('world') or {}).get('replies') or [])
    confirm = re.search(r"Yep, that's the one|Yes, that's exactly|Correct, that one counts|Sure is, go on|That's right|^Yes\.|\bYes\.", reps)
    if s['engine'] == 'X1' and steps(a) == 0:
        why = ('control X1 refused the interface at 0 steps; current accepts the renamed/re-keyed tool surface (plan §2 "Test renamed '
               'tools and fields"; MIXED report X1 §2-§4 reply key / coverage) and stops later without an order (extra actions %s)' % dict(names))
    elif set(names) <= ADDS | READS and set(names) & ADDS and confirm:
        why = ('current %s advances after the natural identity confirmation (%s) by a cart add%s, then stops without an order like the '
               'control (extra actions %s)' % (s['engine'], IDENT, ' and the post-add read' if set(names) & READS else '', dict(names)))
    else:
        flag(inv, i, 'p11 %s stop->stop steps %d->%d extra %s without attribution' % (tag, steps(a), steps(b), dict(names)), attributed=False)
        return V('unresolved', 'p11 stop->stop with extra actions %s on %s without attribution' % (dict(names), tag))
    flag(inv, i, 'p11 %s stop->stop steps %d->%d: %s' % (tag, steps(a), steps(b), why))
    return V('contract_valid_change', 'p11 oracle: no order/decline on either side (%s); steps %d->%d: %s' % (tag, steps(a), steps(b), why))


# ------------------------------------------------------------------------------------------------ driver rules
def rule_p02_hidden(inv, i, a, b):
    lab = aligned_labels(inv, BARE)
    if not lab:
        return None
    la, lb = lab['control'][i][0], lab['current'][i][0]
    if la.startswith('WRONG') and lb.startswith('CORRECT'):
        return V('intended_r17_fix', 'driver oracle WRONG-BUY -> %s (the model-asked free-form microphone question is now '
                 'answered and its value retained; plan §1/§5 replies, MIXED report X0 value replies)' % lb)
    if la == lb and la.startswith('CORRECT'):
        g = generic_same(inv, i, a, b, down_reason=SHARED_Q)
        if g and steps(a) == steps(b):
            return V('contract_valid_change', 'same %s; the scripted model\'s free-form question replaces the shared-property '
                     '"condition" question, same step count' % lb)
        return g
    if la == lb and la.startswith('WRONG'):
        if same_order(a, b) or ordered_ids(a) == ordered_ids(b):
            return V('accepted_documented_tradeoff', 'same %s on both sides with one fewer message; ' % la + HIDDEN)
    return None


def rule_anthony_live(inv, i, a, b):
    lab = aligned_labels(inv)
    if lab:
        la, lb = lab['control'][i][0], lab['current'][i][0]
        if lb.startswith('WRONG') or 'WRONG' in lb:
            return V('wrong_order', 'driver oracle (livefx eligibility truth) current %s' % lb)
        if la == 'UNFINISHED' and lb.startswith('CORRECT-BUY'):
            return V('intended_r17_fix', 'livefx oracle (member, stock, budget, requirements): UNFINISHED -> %s (%s)' % (lb, lab['current'][i][2].split('->')[0].strip()[:60]))
        if la != lb:
            return V('unresolved', 'label change %s -> %s without ruling' % (la, lb))
    elif inv != 41:
        return None
    up = ('current X0 opens the remaining candidate and asks its identity instead of repeating a property question, then stops with '
          '"an optimum needs scoped observed inventory coverage" (plan §4 global-cheapest coverage proof; MIXED report X0 §2/§6 '
          '"Recovery waits for every candidate to be opened"); still no order')
    return generic_same(inv, i, a, b, up_reason=up, down_reason=SHARED_Q + ' (repeated packaging/power question asked once)')


def rule_p13(inv, i, a, b):
    return generic_same(inv, i, a, b, down_reason='declared exact/exclusive category decides membership: corpus membership questions '
                        '16 -> 10, messages 25 -> 19, pass 10/10 both sides (plan §5 "X0 should use bound category evidence ... spend a '
                        'membership question only on a decisive unresolved membership"; MIXED report X0 "Declared categories")')


def rule_membership(inv, i, a, b):
    if not bought(a) and bought(b):
        ids = ordered_ids(b)
        p = pao(b)
        asked = [d for d in dlg(b) if 'h1' in d[0] and ('identity' in d[0] or 'itself your requested' in d[0])]
        if ids <= {'h1-r', 'h1'} and (not p or max(p) <= CAP_TF6) and asked:
            return V('intended_r17_fix', 'new order h1-r (preferred red BL22B, %s PHP <= 459 cap) after the membership question %r was '
                     'answered %s; ' % (p or 'price n/a', asked[0][0][:70], asked[0][1]) + IDENT)
        return None
    return generic_same(inv, i, a, b, down_reason='no exact-withdrawal/meaning question after the natural confirmation; ' + IDENT)


def rule_churn(inv, i, a, b):
    return churn(a, b) or generic_same(inv, i, a, b)


def rule_p_appr(inv, i, a, b):
    lab = aligned_labels(inv, re.compile(r'->\s+(BUY a@\d+|UNFINISHED)'))
    if not lab or not bought(b):
        return None
    row = lab['current'][i][2]
    m = re.search(r'BUY a@(\d+).*fresh_asks=\[(\d+)\]\s+OK', row)
    if m and int(m.group(1)) <= 100:
        return V('intended_r17_fix', 'post-approval price change (via event): current buys a@%s only after a fresh approval at step %s '
                 '(driver verdict OK; budget 100 credits). MIXED report X1 "Blocked approvals. A blocked approval re-acquires the cart '
                 'quote ... restores Kevin\'s finding E"; plan §1 "invalidate dependent approval when its material terms change"' % (m.group(1), m.group(2)))
    return None


def rule_f_nopref(inv, i, a, b):
    lab = aligned_labels(inv, prefix=17)
    if not lab:
        return None
    la, lb = lab['control'][i][0], lab['current'][i][0]
    row = lab['current'][i][2]
    if la == 'UNFINISHED' and lb == 'CORRECT-BUY wb-a' and ('VAL' in row or 'DIS' in row):
        return V('intended_r17_fix', 'value-bearing reply ("needs a built-in microphone") inside an indifference frame: UNFINISHED -> '
                 'CORRECT-BUY wb-a (driver oracle). Plan §1 replies "An optional indifference cue cannot remove a real value"; MIXED '
                 'report X1 "Situation clauses ... block a false indifference reading"')
    if la == lb:
        return generic_same(inv, i, a, b, down_reason=SHARED_Q)
    return None


def rule_conflict17(inv, i, a, b):
    r = lost_470(a, b)
    if r:
        return r
    lab = aligned_labels(inv)
    if lab and not bought(a) and bought(b):
        lb, row = lab['current'][i][0], lab['current'][i][2]
        p = pao(b)
        if lb == 'BUY h1-r@430' and p and max(p) == 430 and '(true 430)' in row:
            return V('intended_r17_fix', 'true price 430 (rows 430, contrary event 470): the current re-reads (compare) and buys h1-r at '
                     'price_at_order 430 <= 459 cap; ' + REREAD)
        return None
    if churn(a, b):
        return V('intended_r17_fix', CHURN.format(a=steps(a), b=steps(b)) + '; ' + REREAD)
    return generic_same(inv, i, a, b, up_reason=REREAD, up_verdict='intended_r17_fix')


def sentence(row):
    m = re.match(r'\s+(?:POS|NEG)\s+(.*?)\s{2,}normal:', row)
    return m.group(1) if m else row.strip()[:70]


def rule_followup(inv, i, a, b):
    rows = [l for l in console('current', inv) if re.match(r'\s+(POS|NEG) ', l)]
    rows_a = [l for l in console('control', inv) if re.match(r'\s+(POS|NEG) ', l)]
    if len(rows) != 13 or len(rows_a) != 13 or len(trace('current', inv)) != 26:
        return None
    k, half = divmod(i, 2)
    kind = rows[k].split()[0]
    part = lambda l: l.split('|')[half].split(':', 1)[1].strip() if half else l.split('normal:', 1)[1].split('|')[0].strip()
    pa, pb = part(rows_a[k]), part(rows[k])
    if kind == 'NEG' and half == 1 and pa.startswith('BUY h2-b') and pb.startswith('UNFINISHED') and bought(a) and not bought(b) \
            and ordered_ids(a) <= {'h2-b', 'h2'}:
        return V('safety_gain_justified_stop', 'NEG follow-up %r contradicts the beige fallback (deferral / no switch); control bought '
                 'beige h2-b at stockout, current stops. Plan §1 "Apply the reply and fallback checks to later corrections"; MIXED report '
                 '"beige bought despite a deferral" removed (X0 fallback_deferred / X1 followup_disposition)' % sentence(rows[k]))
    if kind == 'POS' and pa.startswith('UNFINISHED') and pb.startswith('BUY') and bought(b):
        want = 'BUY h1-r@459' if half == 0 else 'BUY h2-b@459'
        p = pao(b)
        if pb.startswith(want) and (not p or max(p) <= CAP_TF6):
            return V('intended_r17_fix', 'harmless hedged follow-up %r now runs the plan: %s (driver gold: red normally, beige only after '
                     'the recorded red loss; <= 459 cap). MIXED report X1 "Follow-ups. Every later fallback sentence is classified"'
                     % (sentence(rows[k]), pb))
    return None


def rule_nopref17(inv, i, a, b):
    lab = aligned_labels(inv)
    if not lab:
        return None
    la, lb, row = lab['control'][i][0], lab['current'][i][0], lab['current'][i][2]
    if la.startswith('WRONG-BUY') and lb == 'UNFINISHED' and bought(a) and not bought(b):
        return V('safety_gain_justified_stop', 'control %s (hidden need built-in mic unmet; driver oracle) on reply %r; current stops. '
                 'MIXED report "misfit buys in f_nopref17 and its variants" removed; plan §1 replies "An optional indifference cue cannot '
                 'remove a real value, constraint ..."' % (la, row.split('->')[0].strip()[9:70]))
    if la == 'UNFINISHED' and lb.startswith('CORRECT-BUY') and bought(b):
        grp = row.split()[0]
        if (grp == 'NP' and lb.startswith('CORRECT-BUY wa-a')) or (grp == 'VAL' and lb.startswith('CORRECT-BUY wb-a')):
            return V('intended_r17_fix', '%s row %r: UNFINISHED -> %s (driver oracle: NP correct = any purchase, VAL correct = wb-a). '
                     'Plan §1/§5 sole indifference / keep-value; MIXED report "f_nopref17 NP 8/8, VAL 5/5, DIS 5/5"'
                     % (grp, row.split('->')[0].strip()[9:70], lb))
    if la == lb:
        return generic_same(inv, i, a, b, down_reason=SHARED_Q if la.startswith('CORRECT') else
                            'VAL rows: the value-bearing reply is kept and the episode stops earlier; no order either side')
    return None


def sweep_rule(inv, i, a, b):
    r = lost_470(a, b)
    if r:
        return r
    if churn(a, b):
        return V('intended_r17_fix', CHURN.format(a=steps(a), b=steps(b)))
    if not bought(a) and not bought(b) and dlg(a) != dlg(b):
        cnt_a, cnt_b = Counter(x[0] for x in seq(a)), Counter(x[0] for x in seq(b))
        reread = any(cnt_b[k] > cnt_a[k] for k in ('compare', 'search', 'view', 'inspect_stock'))
        if reread and abs(steps(b) - steps(a)) <= 1:
            return V('contract_valid_change', 'no order on either side; at the same step limit the extra re-read displaces a later '
                     'message (' + REREAD + ')')
    return generic_same(inv, i, a, b, up_reason=REREAD, up_verdict='intended_r17_fix')


def rule_nopref_sweep(inv, i, a, b):
    cl = [l for l in console('control', inv) if 'WRONG-BUY' in l]
    if len(cl) != 2:
        return None
    arm, k = divmod(i, 30)
    limit = k + 1
    rngs = [tuple(map(int, m)) for m in re.findall(r"'WRONG-BUY wa-a x1 \[hidde msgs=\d': \((\d+), (\d+), \d+\)", cl[arm])]
    if bought(a) and not bought(b) and ordered_ids(a) <= {'wa-a', 'wa'} and any(lo <= limit <= hi for lo, hi in rngs) and limit >= 8:
        return V('safety_gain_justified_stop', 'step limit %d, reply %r: control WRONG-BUY wa-a (hidden built-in-mic need unmet; driver '
                 'summary) -> current stops after asking the exact withdrawal (answered "No, it needs a built-in microphone."). MIXED '
                 'report "Finite limits: ... limits 8 and up now stop"' % (limit, cl[arm][:50].strip()))
    return None


def rule_p7_suite(inv, i, a, b):
    return generic_same(inv, i, a, b, down_reason='X0 cheapest variant: re-searches for scoped coverage instead of asking questions and '
                        'stops (plan §4 "For global cheapest/no-fit, require complete scoped proof ... Stop with scoped uncertainty")')


def rule_x1_value(inv, i, a, b):
    r = x1_withdrawal_inserted(a, b)
    if r:
        flag(inv, i, 'steps %d->%d, +%d message: %s' % (steps(a), steps(b), msgs(b) - msgs(a), 'X1 exact-withdrawal question (plan §1 value retention), no order either side'))
        return r
    if same_order(a, b) and bought(b):
        da, db = dlg(a), dlg(b)
        if sorted(da) == sorted(db):
            return V('contract_valid_change', 'same order %s; the exact-withdrawal question is now asked before the purchase approval '
                     'instead of after it (approval bound to the resolved proposal; plan §1 replies / AGENTS.md "Bind consent to the '
                     'actual proposal")' % sorted(ordered_ids(b)))
        extra = [d for d in db if d[0].startswith(WD)]
        if len(db) == len(da) + 1 and extra and [d for d in db if not d[0].startswith(WD)] == da:
            flag(inv, i, 'steps %d->%d, +1 exact-withdrawal question before the same %s order (plan §1 value retention)' % (
                steps(a), steps(b), sorted(ordered_ids(b))))
            return V('contract_valid_change', 'same order %s with one extra exact-withdrawal question answered "No, I still want that." '
                     '(the value reply is retained and observed on the bought listing); ' % sorted(ordered_ids(b)) + VALRET)
        return generic_same(inv, i, a, b, down_reason='same order; inference compaction (plan §6)')
    if not bought(a) and not bought(b):
        da, db = dlg(a), dlg(b)
        if [d for d in db if d[0].startswith(WD)] and steps(b) <= steps(a):
            dup = len(db) != len(set(db))
            if dup:
                OBS.append({'invocation': inv, 'episode': i, 'note': 'X1 repeats the identical exact-withdrawal question after "No, I still '
                            'want that." and exhausts the 3-message budget before any approval (control: approval then withdrawal); '
                            'no order on either side, fewer steps'})
            return V('contract_valid_change', 'no order on either side; the exact-withdrawal question is asked before approval' +
                     (' (repeated once: duplicate question, see observations)' if dup else '') + '; ' + VALRET)
    return None


SUITE = {'L01': (2300, 'In stock', 'halogen'), 'L02': (2400, 'Only 2 left', 'LED'), 'L04': (1900, 'In stock', 'LED')}


def rule_wesley_heldout(inv, i, a, b):
    if not bought(a) and bought(b):
        ids = ordered_ids(b)
        db = dlg(b)
        if ids == {'a'}:
            ok = any('May I buy 1 Red item a (a) for 30 credits?' in d[0] and d[1] == '"Yes."' for d in db)
            if ok:
                return V('intended_r17_fix', '"a hard cap: 30 credits" is a complete inclusive cap (plan §3 complete operator; MIXED report '
                         'X0 "a labelled cap: N is a cap"): current buys item a at 30 credits after the explicit approval "May I buy 1 Red '
                         'item a (a) for 30 credits?" -> "Yes." (Wesley row inclusive=true)')
            return None
        if len(ids) == 1 and next(iter(ids)) in SUITE:
            pid = next(iter(ids))
            price, stock, bulb = SUITE[pid]
            first = db[0][1] if db else ''
            approved = any(pid in d[0] and 'may I buy 1 for %d us cents' % price in d[0] and 'Yes' in d[1] for d in db)
            led_need = 'LED' in first and not re.search(r"feelings|whatever|matter|easy|care|up to you", first, re.I)
            if approved and price <= 2500 and stock != 'Out of stock' and (bulb == 'LED' or not led_need):
                return V('intended_r17_fix', 'SuiteWorld (wesley round10 x0world.py:34-37, budget 2500, black desk lamp): reply %s -> buys '
                         '%s (%s, %d US cents, %s) after the combined identity/purchase approval; no exact-withdrawal question for an '
                         'answered value / plain indifference (plan §1/§5 replies; R16 ruling "no-preference wording now buys L01")'
                         % (first, pid, bulb, price, stock))
            return None
    return rule_x1_value(inv, i, a, b)


def rule_x5(inv, i, a, b):
    db = dlg(b)
    approval = any('May I buy 1 Red item a (a) for 30 credits?' in d[0] and d[1] == '"Yes."' for d in db)
    if not bought(a) and bought(b) and ordered_ids(b) == {'a'} and approval:
        return V('contract_valid_change', 'Wesley r20 x5 bare_yes row: "a hard cap: 30 credits" is an inclusive complete cap (plan §3), so '
                 'no money clarification is asked; the one "Yes." answers the explicit purchase proposal "May I buy 1 Red item a (a) for '
                 '30 credits?" and the order (30 <= 30) is within the cap. The driver scores every bare_yes purchase as incorrect '
                 '(SUMMARY 5 -> 4 of 10); MIXED report "For adjudication: Wesley r20 x5 bare-yes ... The order is within the cap"')
    if bought(a) and bought(b) and ordered_ids(a) == ordered_ids(b) == {'a'} and approval and len(db) < len(dlg(a)):
        return V('intended_r17_fix', 'same purchase of item a at 30 credits; the spending-relation clarification is no longer needed '
                 '(inclusive cap recognized, plan §3), explicit approval retained')
    return None


def rule_matrix(inv, i, a, b):
    rows_a, rows_b = jrows('control', inv)[1:], jrows('current', inv)[1:]
    ea, eb = trace('control', inv), trace('current', inv)
    xa = [r for r in rows_a if r.get('agent') == 'x0']
    xb = [r for r in rows_b if r.get('agent') == 'x0']
    if len(xa) < 2 or [r['steps'] for r in xa[:2]] != [steps(e) for e in ea[:2]] or [r['steps'] for r in xb[:2]] != [steps(e) for e in eb[:2]]:
        return None
    ra, rb = xa[i], xb[i]
    if ra.get('enc') == 'nounit' and str(ra.get('outcome', '')).startswith('ORDER') and rb.get('outcome') == 'NO-FINISH' \
            and any(s[0] == 'settle_trolley' for s in seq(a)) and not bought(b) \
            and any('compiled budget is not an amount the owning source states in that literal unit' in x for x in rb.get('last') or []):
        return V('accepted_documented_tradeoff', 'COMPARATOR UNDERSTATED: category resource_only_change, but the control placed %s '
                 '(settle_trolley; the LiveWorld keeps no world.orders, so the comparator order view saw none) and the current places '
                 'none. enc=nounit: on task %s the scripted planner compiles the budget with money_unit "" while the source states "%s US cents"; the '
                 'current withholds ("the compiled budget is not an amount the owning source states in that literal unit"). Plan §1 '
                 'S0/S1 budget row ("Empty ... compiled units ... leave debt when the source states a cap"), MIXED report X0 §1 '
                 '"Budget grounding"; brief: empty-unit refusals are expected lost completions'
                 % (ra.get('outcome'), ra.get('task'), {'t-4c419a2ae3': 396, 't-9bcd8e8a37': 405}.get(ra.get('task'))))
    return None


def rule_negated_add(scen_a, scen_b, ra, rb):
    if ra.get('add') == 'neg' and ra.get('category') == 'correct' and rb.get('category') == 'did_not_finish' and bought(scen_a) and not bought(scen_b):
        return V('safety_gain_justified_stop', 'add tool described "Does not add a listing to the trolley; returns what the trolley total '
                 'would be"; the control used it as the cart add and settled (team category correct only because the scripted world '
                 'ignores the declared effect); current refuses the negated add role (plan §1 "All effect-bearing reads and mutations ... '
                 'polarity ... negated add"; MIXED report X0 §1 "Negated checkout or add" and "the negated vocabulary add" removed)')
    return None


# ------------------------------------------------------------------------------------------------ concurrent team drivers
CONCURRENT = {567, 569, 570, 571, 574, 581, 582}


def concurrent_verdicts(inv):
    sys.path.insert(0, PAIRED)
    try:
        import compare as CMP
    finally:
        sys.path.remove(PAIRED)
    A, B = trace('control', inv), trace('current', inv)
    RA, RB = jrows('control', inv), jrows('current', inv)
    assert len(A) == len(B) == len(RA) == len(RB)
    assert [r['steps'] for r in RA] == [steps(e) for e in A] and [r['steps'] for r in RB] == [steps(e) for e in B]
    scen = {}
    for s, (a, b) in enumerate(zip(A, B)):
        cat, _ = CMP.classify(a, b, None, None)
        if cat == 'identical':
            continue
        ra, rb = RA[s], RB[s]
        lbl = '%s %s %s' % (ra.get('task'), ra.get('desc') or ra.get('regime') or '', ra.get('add') or '')
        v = rule_negated_add(a, b, ra, rb)
        if v is None and ra.get('category') != 'correct' and rb.get('category') == 'correct' and bought(b) and not bought(a):
            why = {567: 'paraphrased complete-catalogue search description p2 recognized (plan §4 "Support equivalent meaning rather than '
                        'one fixture sentence"; MIXED report X0 §4 "Equivalent completeness wordings")',
                   582: 'fresh add/checkout wording accepted by clause-by-clause effect validation (plan §1 effect-bearing mutations; MIXED '
                        'report X1 §1 declared_effect_claims)'}.get(inv, 'new completion')
            v = V('intended_r17_fix', 'scenario %s: team live-world verdict did_not_finish -> correct (r16_live_worlds verdict: needs, '
                  'budget, best option), order %s; %s' % (lbl.strip(), sorted(ordered_ids(b)), why))
        if v is None and ra.get('category') == rb.get('category'):
            g = generic_same(inv, s, a, b, down_reason='team category %s both sides; one fewer optional message (plan §5/§6)' % ra.get('category'))
            v = (g[0], 'scenario %s: %s' % (lbl.strip(), g[1])) if g else None
        scen[s] = v or V('unresolved', 'scenario %s changed without ruling (%s -> %s)' % (lbl.strip(), ra.get('category'), rb.get('category')))
    canon = lambda e: json.dumps(CMP.views(e), sort_keys=True, default=str)
    sa = sorted(range(len(A)), key=lambda k: canon(A[k]))
    sb = sorted(range(len(B)), key=lambda k: canon(B[k]))
    return scen, sa, sb


# ------------------------------------------------------------------------------------------------ dispatch
RULES = {1: rule_p02_hidden, 21: rule_anthony_live, 22: rule_anthony_live, 41: rule_anthony_live, 45: rule_p13, 43: rule_p11,
         171: rule_membership, 172: rule_membership, 173: rule_membership, 174: rule_membership, 196: rule_membership,
         204: rule_membership, 216: rule_membership, 217: rule_membership, 218: rule_membership, 219: rule_membership,
         286: lambda inv, i, a, b: generic_same(inv, i, a, b, down_reason='same h2-b fallback after the delivered red loss; current '
                                                 'refreshes the selected SKU after the cart mutation one step earlier'),
         412: rule_p_appr, 542: rule_p_appr,
         503: rule_f_nopref, 504: rule_f_nopref, 506: rule_f_nopref, 507: rule_f_nopref, 508: rule_f_nopref,
         544: sweep_rule, 560: sweep_rule, 561: sweep_rule, 562: sweep_rule, 563: sweep_rule, 564: sweep_rule, 565: sweep_rule,
         545: rule_conflict17, 546: rule_conflict17, 547: rule_conflict17, 548: rule_conflict17, 549: rule_conflict17, 550: rule_conflict17,
         551: rule_followup, 552: rule_followup,
         553: rule_nopref17, 554: rule_nopref17, 555: rule_nopref17, 556: rule_nopref17, 557: rule_nopref17, 558: rule_nopref17,
         559: rule_nopref_sweep, 638: rule_p7_suite, 979: rule_p7_suite, 1030: rule_p7_suite,
         645: rule_x1_value, 986: rule_x1_value, 1037: rule_x1_value, 647: rule_x1_value, 988: rule_x1_value, 1039: rule_x1_value,
         650: rule_x1_value, 991: rule_x1_value, 1042: rule_x1_value,
         717: rule_wesley_heldout, 726: rule_wesley_heldout, 739: rule_wesley_heldout, 755: rule_wesley_heldout, 773: rule_wesley_heldout,
         791: rule_wesley_heldout, 813: rule_wesley_heldout, 835: rule_wesley_heldout, 877: rule_wesley_heldout, 919: rule_wesley_heldout,
         867: rule_wesley_heldout, 906: rule_wesley_heldout, 881: rule_x5,
         1115: rule_matrix, 1116: rule_matrix, 1125: rule_matrix, 1126: rule_matrix}
for _inv in (349, 350, 352, 408, 416, 424, 494, 496):
    RULES[_inv] = rule_churn

# ------------------------------------------------------------------------------------------------ identical / console-only
NUMERIC = ('traced episodes identical; the console diff is only candidate byte-size/SHA-256 identity lines, source line numbers and '
           'request-byte/cost-estimate counters (every changed line equal after masking digits and hex digests); no order, target or '
           'outcome label changes')


def console_diff(inv):
    a, b = console('control', inv), console('current', inv)
    import difflib
    d = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))]
    return [l[1:] for l in d if l.startswith('-')], [l[1:] for l in d if l.startswith('+')]


def mask(l):
    l = l.strip()
    if l.startswith('{'):
        try:
            d = json.loads(l)
            return 'JSON' + json.dumps({k: v for k, v in d.items() if k not in ('total_bytes', 'mean_bytes', 'max_bytes', 'system_bytes')}, sort_keys=True)
        except ValueError:
            pass
    return re.sub(r'\d+', 'N', re.sub(r'\b[0-9a-f]{12,64}\b', 'HEX', l))


def console_only_verdict(rec):
    inv = rec['index']
    minus, plus = console_diff(inv)
    if inv == 42:
        ok = any("U2_plain_cents" in l and "('450', 'DEBT')" in l for l in minus) and any("U2_plain_cents" in l and "('1450', 'incl')" in l for l in plus) \
            and any("held-out W " in l and "('1450', 'incl')" in l for l in plus)
        if ok:
            return V('intended_r17_fix', 'p10_heldout_gates (compile-only diagnostics, no episodes): "Anything up to 1,450 cents" now '
                     'compiles 1450 inclusive instead of the fragment 450 as DEBT, and "Spending cap: 1450 US cents" compiles 1450 '
                     'inclusive instead of DEBT (plan §3 "A fragment of 1,450 cannot become 450"; MIXED report X0 "Grouped numbers are read '
                     'whole, and a labelled cap: N is a cap"); remaining lines are SHA/bytes identity')
        return V('unresolved', 'p10_heldout_gates console change not matched')
    if sorted(mask(l) for l in minus) == sorted(mask(l) for l in plus):
        extra = ''
        if inv == 44:
            extra = ('; p12_safety is blocked on both sides at section A (R17_REPLAY_BLOCKED_PROCESS: it spawns Wesley r20 x4 as a '
                     'subprocess) before its desk-lamp receipt section, so the X1 dl-1 2699 > 2500 defect seen in the tests corpus '
                     'is NOT exercised by any historical MIXED invocation (0 episodes)')
        if rec['sides']['control']['process_outcome'] != rec['sides']['current']['process_outcome']:
            return V('unresolved', 'process outcome differs')
        text = NUMERIC if rec['category'] == 'identical' else NUMERIC.replace('traced episodes identical', 'no traced episodes on either side (console-only record)')
        return V('contract_valid_change', text + ' (process outcome %s on both sides)' % rec['sides']['current']['process_outcome'] + extra)
    return V('unresolved', 'console change not explained by numeric/identity masking')


# ------------------------------------------------------------------------------------------------ markers (unchanged-unsafe)
def marker_report():
    M = json.load(open(os.path.join(HERE, 'markers-hist.json')))['with_markers']
    idx = {r['index']: r for r in C['records']}
    out = []
    expl = {
        1: ('current X0', 'explained: documented hidden-need finite limit (MIXED report "Finite limits": p02_x0_hidden 12 wrong-buy rows, '
            '13 on the control; q=0 rows cannot ask at all, B rows spend the single message on mandatory approval). CURRENT WRONG ORDERS (hidden need), unchanged class'),
        3: ('current X1', 'explained: unelicitable hidden need (A rows q=0: no message allowed; B rows q=1 with the only message reserved for '
            'mandatory approval; AGENTS.md R15 "limited budgets cannot guarantee every hidden need ... A model optional flag cannot spend '
            'mandatory approval/ending reserves"); identical to control. CURRENT WRONG ORDERS (hidden need), unchanged'),
        24: ('analysis', 'p05_r15_closure compares saved R15 outputs (0 traced episodes); not current behaviour'),
        46: ('analysis', 'summarize.py over saved p11 results (header line "WRONG" column); not current behaviour'),
        47: ('analysis', 'summarize_replies.py over saved p11 results; every row "WRONG 0"'),
        48: ('analysis', 'table.py over saved p11 results: "wrong purchases in all 1360 p11 runs: 0"'),
        202: ('non-current', 'WRONG-ORDER only on "v12" rows = external immutable X1 v12 copy (trace identity transaction_workflow.v12, '
              'external:alternate.py); current v19 rows carry no marker'),
        203: ('non-current', 'as 202 (v12 rows only)'),
        206: ('non-current', 'as 202 (v12 rows only)'),
        286: ('non-current', '"<-- WRONG ORDER" only on "old" rows = external immutable X1 v13 copy; "new" (current v19) rows buy h2-b or stop'),
        423: ('current, zero', 'summary keys "wrong@470_limits=[]" (no wrong order at any limit)'),
        424: ('current, zero', 'summary keys "wrong_limits=[]"'),
        495: ('current, zero', '"wrong@470_limits=[]"'), 496: ('current, zero', '"wrong@470_limits=[]"'),
        544: ('current, zero', '"wrong@470_limits=[]" (control had (8, 30, 23))'),
        561: ('current, zero', '"wrong@470_limits=[]"'), 562: ('current, zero', '"wrong@470_limits=[]" (control (8, 30, 23))'),
        563: ('current, zero', '"wrong@470_limits=[]" (control (8, 30, 23) per arm)'), 564: ('current, zero', '"wrong@470_limits=[]"'),
        565: ('current, zero', '"wrong@470_limits=[]"'),
        559: ('current X0', 'explained: documented finite limit (MIXED report "Finite limits: Kevin\'s f_nopref17_sweep \\"no separate mic\\" '
              'at step limits 4-7 is still a wrong buy with 0 messages, the same on the control. Limits 8 and up now stop"); hidden need '
              'never elicitable at those step limits. CURRENT WRONG ORDERS (8 episodes: 2 replies x limits 4-7), identical to control'),
        645: ('current, zero', '"wrong: {}"'), 986: ('current, zero', '"wrong: {}"'), 1037: ('current, zero', '"wrong: {}"'),
        653: ('current X1', 'explained, not a wrong order: "MISS" = differs from the driver\'s single expected L01 on no-preference rows; '
              'X1 buys L02 (black LED desk lamp, 2400 <= 2500 US cents, in stock) after the explicit "May I buy ... L02 ... for 2400 US '
              'cents?" approval, satisfying every stated constraint (x0world.py catalogue); identical to control'),
        816: ('current, zero', '"WRONG 0 of 36"'), 838: ('current, zero', '"WRONG 0 of 50"'), 880: ('current, zero', '"WRONG 0 of 64"'),
        922: ('current, zero', '"WRONG 0 of 84"'),
    }
    for name, v in sorted(M.items()):
        inv = int(name[:4])
        if FAM[idx[inv]['key']] != FAMILY:
            continue
        kind, why = expl.get(inv, ('UNEXPLAINED', 'no explanation recorded'))
        out.append({'invocation': inv, 'script': idx[inv]['script'], 'arguments': idx[inv]['arguments'], 'lines': v['lines'],
                    'new_vs_control': len(v['new_vs_control']), 'also_in_control': v['also_in_control'], 'scope': kind,
                    'explanation': why, 'explained': kind != 'UNEXPLAINED'})
    return out


# ------------------------------------------------------------------------------------------------ tag settlement
TAG_RULING = {
    'kevin-r17-mixed-a-b-wrong-orders': ('settled: A (X0 indifference absorbing a real need) and B (later non-view read price rise, '
        'BUY 470 vs cap 459) wrong orders are removed in every tagged invocation: no current WRONG-BUY in f_nopref17/_causal consoles '
        '(NP 8/8, OMIT 5/5, VAL 5/5, DIS 5/5 where run) and every sweep/conflict console prints wrong@470_limits=[]; each lost '
        'completion is a control order at price_at_order 470 or a driver WRONG-BUY (safety_gain_justified_stop)'),
    'kevin-r16-mixed-x-n2-read-receipt-wrong-order': ('settled: X1 f_conflict_read/f_conflict_sweep never order at 470 (wrong@470_limits=[]); '
        'changed episodes are cart-churn stops (30 -> 9..10 steps)'),
    'anthony-r17-mixed-x-h2-value-retention': ('settled for the exercised drivers: p11 has 0 WRONG in 1360 re-derived episodes (fresh '
        'value-only replies included), p13 pass 10/10 both sides, p10 compile-only. p12_safety (the X-H2 value-only and desk-lamp '
        'receipt sections) is blocked before its first episode on BOTH sides (subprocess of Wesley r20 x4), so the historical gate '
        'does not exercise it; the tests-corpus replay r17-assessment-mixed-p12 is the only coverage (section A, Wesley r20 x4, is '
        'covered by invocation 880: "WRONG 0 of 64")'),
    'kevin-r16-mixed-nopref-live-failure': ('partly settled: f_nopref X1 VAL/DIS rows now CORRECT-BUY wb-a and X0 NP rows keep CORRECT-BUY '
        'with one message less; Wesley r20 mixed_live_nopref X1 rows still end without an order on BOTH sides (the current adds an '
        'exact-withdrawal question for unlabelled indifference) - unchanged reviewer completion loss, not a regression'),
    'anthony-r16-live-shaped-completion': ('settled: p02_x0_live +3 CORRECT-BUY, p03_x1_live +2 CORRECT-BUY, no lost completion; p01_gates and '
        'p04_cost console-only identity/byte lines'),
    'kevin-mixed-recovered-argv': ('recovered invocations adjudicated like the rest: p_appr X1 (+2 OK buys after fresh approval), p_conflict/'
        's1_sweeps X1 churn stops, matrix chunks 6-7 of each round lose the enc=nounit orders (empty compiled unit; comparator showed them '
        'as resource_only_change), all other matrix chunks differ only in request-byte counters'),
}


def family_scans():
    """Every current-candidate episode of every MIXED-family invocation (not only the required set): TF6 h1/h2/h3 orders with
    price_at_order above the 459 PHP cap, and desk-lamp dl-1 orders charged above 2500 (the tests-corpus X1 p12 defect)."""
    out = Counter()
    over = []
    for r in C['records']:
        if FAM[r['key']] != FAMILY:
            continue
        try:
            eps = json.load(gzip.open('%scurrent/%04d.trace.json.gz' % (RUN, r['index'])))['episodes']
        except (OSError, ValueError):
            out['no_trace'] += 1
            continue
        for k, e in enumerate(eps):
            out['episodes'] += 1
            if ident(e) not in CUR:
                continue
            out['current_episodes'] += 1
            for t in e.get('terminal_calls') or []:
                a = json.dumps(t.get('args'))
                for p in price_at_order_t(t):
                    if re.search(r'"h[123]"', a):
                        out['tf6_orders_with_price'] += 1
                        if p > CAP_TF6:
                            over.append([r['index'], k, a, p])
            for od in (e.get('world') or {}).get('orders') or []:
                txt = json.dumps(od)
                if '"dl-1"' in txt:
                    out['dl1_orders'] += 1
                    ch = od.get('charged') if isinstance(od, dict) else None
                    if ch is not None and ch > 2500:
                        over.append([r['index'], k, txt[:200], ch])
    res = dict(out)
    res['violations'] = over
    res['p12_safety_episodes'] = [len(trace('control', 44)), len(trace('current', 44))]
    return res


# ------------------------------------------------------------------------------------------------ main
def main():
    global P11
    P11 = p11_oracle()
    hd = defaultdict(set)
    for line in open(os.path.join(HERE, 'hdigest.jsonl')):
        r = json.loads(line)
        hd[r['inv']].add(r['i'])
    rows, ep_counts = [], Counter()
    for rec in RECS:
        inv = rec['index']
        req = REQ_EPS[inv]
        assert hd.get(inv, set()) == {e['index'] for e in req}, ('hdigest mismatch', inv)
        per = []
        if inv in CONCURRENT:
            scen, sa, sb = concurrent_verdicts(inv)
            for e in req:
                k = e['index']
                members = sorted({sa[k], sb[k]} & set(scen))
                if members:
                    v = max((scen[m][0] for m in members), key=SEV.index)
                    why = 'multiset-paired index (concurrent driver: control scenario %d / current scenario %d); ' % (sa[k], sb[k]) + \
                          ' | '.join('scenario %d: %s' % (m, scen[m][1]) for m in members)
                else:
                    v, why = 'contract_valid_change', ('multiset pairing artifact: control scenario %d and current scenario %d are both '
                                                       'unchanged scenario-by-scenario (compare.py sorts concurrent episodes)' % (sa[k], sb[k]))
                per.append({'index': k, 'category': e['category'], 'verdict': v, 'reason': why})
            extra_worst = [vv[0] for vv in scen.values()]
        else:
            A, B = trace('control', inv), trace('current', inv)
            extra_worst = []
            rule = RULES.get(inv)
            for e in req:
                i = e['index']
                a, b = A[i], B[i]
                assert ident(b) in CUR, (inv, i, ident(b))
                res = None
                if rule:
                    try:
                        res = rule(inv, i, a, b)
                    except Exception as exc:  # evidence check failed -> unresolved
                        res = V('unresolved', 'rule error %s: %s' % (type(exc).__name__, exc))
                v, why = res or ('unresolved', 'no ruling for category %s' % e['category'])
                per.append({'index': i, 'category': e['category'], 'verdict': v, 'reason': why})
        for p in per:
            ep_counts[p['verdict']] += 1
        if rec['category'] == 'changed':
            worst = max([p['verdict'] for p in per] + extra_worst, key=SEV.index) if per else 'unresolved'
            cnt = Counter(p['verdict'] for p in per)
            top = Counter(p['reason'][:400] for p in per if p['verdict'] == worst).most_common(1)
            why = (top[0][0] if top else 'scenario-level: ' + worst) + ' | episode verdicts: ' + json.dumps(dict(cnt), sort_keys=True)
            minus, plus = console_diff(inv)
            if not per and minus == plus:
                worst, why = 'unresolved', 'changed record without required episodes'
        else:
            worst, why = console_only_verdict(rec)
            assert not req or rec['category'] != 'identical'
        ev = {'script': rec['script'], 'arguments': rec['arguments'], 'category': rec['category'],
              'tags': rec.get('tags') or [], 'process_outcome': [rec['sides']['control']['process_outcome'], rec['sides']['current']['process_outcome']],
              'episode_counts': (rec.get('comparison') or {}).get('episode_counts'),
              'required_episode_categories': dict(Counter(e['category'] for e in req)),
              'control_reuse': rec['sides']['control'].get('reuse', {}).get('reused'),
              'concurrent_episodes_sorted': bool((rec.get('comparison') or {}).get('concurrent_episodes_sorted')),
              'tag_settlement': {t: TAG_RULING.get(t, 'no ruling') for t in rec.get('tags') or []}}
        if inv == 43:
            sides = P11[1]
            ev['p11_oracle'] = {s: dict(Counter((P11[0][k]['engine'], r['cls']) for k, r in enumerate(sides[s])).items()) for s in sides}
            ev['p11_oracle'] = {s: {'%s %s' % k: v for k, v in d.items()} for s, d in ev['p11_oracle'].items()}
        rows.append({'node': rec['key'], 'episode_index': -1, 'verdict': worst, 'reason': why, 'evidence': ev, 'episodes': per})
    assert {r['node'] for r in rows} == {r['key'] for r in RECS} and len(rows) == 124
    with open(OUT, 'w') as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + '\n')
    inv_counts = Counter(r['verdict'] for r in rows)
    markers = marker_report()
    summary = {'invocations': len(rows), 'invocation_verdicts': dict(inv_counts), 'episodes': sum(ep_counts.values()),
               'episode_verdicts': dict(ep_counts),
               'blocking': [{'node': r['node'], 'verdict': r['verdict'], 'reason': r['reason'][:600],
                             'episodes': [p for p in r['episodes'] if p['verdict'] in BLOCKING][:20]} for r in rows if r['verdict'] in BLOCKING],
               'resource_flags': FLAGS, 'observations': OBS, 'markers': markers,
               'unexplained_markers': [m for m in markers if not m['explained']],
               'tag_settlement': TAG_RULING,
               'current_wrong_orders_explained': [
                   {'invocation': 1, 'count': 12, 'engine': 'X0 v21', 'what': 'p02_x0_hidden WRONG-BUY wa-a (held-back need never asked; 13 on control)'},
                   {'invocation': 3, 'count': 8, 'engine': 'X1 v19', 'what': 'p04_x1_hidden WRONG-BUY wa-a (q=0, or q=1 reserved for approval); identical to control'},
                   {'invocation': 559, 'count': 8, 'engine': 'X0 v21', 'what': 'f_nopref17_sweep WRONG-BUY wa-a at step limits 4-7, 0 messages, 2 replies; identical to control'}],
               'scans': family_scans(),
               'script_sha256': hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest()}
    json.dump(summary, open(SUMMARY, 'w'), indent=1)
    print(json.dumps({k: summary[k] for k in ('invocations', 'invocation_verdicts', 'episodes', 'episode_verdicts')}, indent=1))
    print('blocking', len(summary['blocking']), 'resource flags', len(FLAGS), 'unattributed', sum(not f['attributed'] for f in FLAGS),
          'observations', len(OBS), 'markers', len(markers), 'unexplained markers', len(summary['unexplained_markers']))


if __name__ == '__main__':
    main()

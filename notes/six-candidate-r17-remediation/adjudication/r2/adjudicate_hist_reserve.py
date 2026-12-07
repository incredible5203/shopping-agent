"""R17 release-historical adjudication, RESERVE family (scratch; read-only on the repository).

Family: Anthony's R17 reserve-verification reproductions (commit 37c1f1cb), 35 invocations
(notes/review-evidence/anthony-probes/r17-reserve-verification/scripts/):
  s1_repro.py            item 1 (S1 reads/pages inside essential_reserve)      D.1 scope
  m1_refine_repro.py     item 2 (M1 refine() without finishing reserve)       D.1 scope
  reply_failure_repro.py item 3 (M1 reply-interpretation failure; M0 E1)       adopted for R17 (M0 E1 -> D.2)
  m0_repro.py            items 4(a) (D.1 scope) / 4(b) (adopted) M0
  m0_page_repro.py       item 4(b) M0 (adopted); engine=alternate.py = M1 E2 (R17, local)

Method (no candidate code is executed; inputs are the paired run's raw records):
  * Coverage: every key whose hist-family.json value is RESERVE; all must be required
    (adjudication_required OR console_changed); asserted exactly.
  * Each invocation's stdout rows (one JSON row per step limit / case, written by Anthony's
    driver) are matched one-to-one with the traced episodes of the same side (ordinal order;
    steps and orders/purchases asserted equal), so every episode has its run parameters.
  * The comparison is recomputed with the paired tool's own compare.compare_nodes on the raw
    traces and asserted byte-equal to comparison.json; for concurrently traced episodes the
    tool pairs control/current as sorted multisets, so the sorted permutation is reproduced and
    every comparison episode is mapped to (control run, current run).
  * Per-run adjudication compares control and current AT THE SAME run parameters. A comparison
    episode takes the per-run verdict of its current run (each current run appears once); a
    pairing whose current run is identical to its same-limit control is a pairing artifact.
  * New orders are verified against world data: S1 against r16_live_worlds.build_catalog of
    t-0040fbe66b (cross-checked with the LiveWorld oracle label in the row); h7 worlds against
    the product tables of Anthony's drivers (budget, one unit per requested item, approval
    question naming the exact basket and payable answered 'Yes.' before the buy, message limit).
  * Consoles of identical-trace invocations are deep-diffed row by row; allowed differences are
    listed explicitly (identity string, M0 minimum_finish()/call-site instrumentation).
  * Anthony's saved outputs: control-side rows of the 20 control-labelled argv sets must equal his
    saved rows (paths/catalog excepted); current-side rows are compared with his mid-R17 saved rows.
  * Marker scan: WRONG/UNSAFE regex of markers17.py plus the LiveWorld oracle labels
    (not_the_best_option, request_not_met, unsafe_dispatch, needs_not_found,
    process_requirement_missed, unproved_finish) over both consoles.
Usage: python3 -I adjudicate_hist_reserve.py   (writes verdicts-hist-reserve.jsonl beside this file)
"""
import gzip, hashlib, json, os, re, sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
ROOT = '/work/_tensor/oro/private/oro'
PAIRED = ROOT + '/notes/six-candidate-r17-remediation/paired'
RUN = PAIRED + '/release-historical-2'
ANT = ROOT + '/notes/review-evidence/anthony-probes/r17-reserve-verification'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'verdicts-hist-reserve.jsonl')
FAMILY = 'RESERVE'
sys.path.insert(0, PAIRED)
import compare  # noqa: E402  (paired tool's own comparator; read-only import)
import rawstore  # noqa: E402

SEV = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
       'unresolved', 'genuine_lost_completion', 'wrong_order']
BLOCKING = {'unresolved', 'genuine_lost_completion', 'wrong_order'}


def worst(verdicts):
    return max(verdicts, key=SEV.index)


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


# ------------------------------------------------------------------ rulings / documented sources
RESP = 'notes/r17-reserve-defect-verification-response.md'
MREP = 'notes/six-candidate-r17-remediation/multi/report.md'
SREP = 'notes/six-candidate-r17-remediation/single/report.md'
PLAN = 'notes/six-candidate-r17-update-plan.md'
R_S1_COVERAGE = (PLAN + ' §4 ("Stop with scoped uncertainty if the proof is impossible within available resources") and §6 '
                 '("reduce ... repeated paging that cannot establish proof"); ' + SREP + ' "A paging feasibility guard applies on declared '
                 'counts" (alternate.py :1471-1483, blocked reason coverage_unreachable_within_limits)')
R_S1_MEMBERSHIP = (PLAN + ' §5 (spend a membership question only on a decisive unresolved membership; aisle wording alone cannot prove '
                   'membership); ' + SREP + ' Finite limits: "The membership policy costs one message per decisive competitor and can force '
                   'a safe stop under tight limits"; historical lost completions "6 membership-policy or tight-limit stops"')
R_D1 = RESP + ' item 1/2/4(a): D.1 scope, non-blocking unless a wrong order (README RESERVE section; ledger adjudication_scope)'
R_4B = (RESP + ' item 4(b) (adopted R17 fix: hold optional continuations while a ready basket exists and the objective is none); ' + MREP +
        ' "Kevin 4(b): optional page eats the finish | continuation_waits holds optional pages when the objective is none and best_basket is ready" (agent.py :4560)')
R_M0_GUARD = (MREP + ' P0 source step limits: "minimum_finish() reserves a legal ending: the search guard is 2+minimum_finish() and the blocked guard is '
              '<=minimum_finish()" (agent.py :4592, guards :6046/:6211); ' + PLAN + ' §6 "Prevent optional discovery from exhausting resources needed for a viable verified ending"')
R_E2 = (RESP + ' E2 (R17, local: M1 page_waits never waited for multi-item baskets); ' + MREP +
        ' "E2: page_waits :4226 waits per item in multi-item baskets and never reads an optional page"')
R_ITEM3 = (RESP + ' item 3 (adopted: catch the failure, treat the reply as not granted, keep the duty pending, one code-bounded re-ask within the '
           'message limit); ' + MREP + ' "Item 3 and E3: ask (:3978) catches an interpretation failure, which is never consent. duty (:4155) allows one '
           'code-bounded re-ask while a model attempt and a message remain"')
R_E4 = (RESP + ' E4: "A reserve gate on S1 without D.1 bought a non-cheapest router under a false global: false objective" (D.1 design input); '
        'notes/six-candidate-r11-assessment/public-contract-decisions.md decision 2 ("Do not silently reinterpret an unqualified global cheapest ... as '
        '\'best among the items seen\'"); notes/review-evidence/wesley-round4-2026-12-03/single-assessment.md S5 (global:false "cannot be introduced '
        'merely because search failed to prove a shopper\'s unqualified cheapest request"; "Reject observed-scope deadline purchase ... as an automatic fix '
        'for incomplete coverage")')

# ------------------------------------------------------------------ inputs
fam = json.load(open(os.path.join(HERE, 'hist-family.json')))
keys = {k for k, v in fam.items() if v == FAMILY}
cmp_path = RUN + '/comparison.json'
c = json.load(open(cmp_path))
recs = [r for r in c['records'] if r['key'] in keys]
required = [r for r in recs if r['adjudication_required'] or r['console_changed']]
assert len(keys) == 35 and len(recs) == 35 and len(required) == 35, (len(keys), len(recs), len(required))
assert Counter(r['category'] for r in required) == Counter({'changed': 20, 'identical': 15})
assert all(r['category'] == 'changed' or r['console_changed'] for r in required)
idx_set = {r['index'] for r in required}
hd = defaultdict(list)
for line in open(os.path.join(HERE, 'hdigest.jsonl')):
    row = json.loads(line)
    if row['inv'] in idx_set:
        hd[row['inv']].append(row)
ledger = {row['row']: row for row in json.load(open(PAIRED + '/ledger-reserve-control.json'))['rows']}
markers_hist = json.load(open(os.path.join(HERE, 'markers-hist.json')))
hconsole_heads = {}
for line in open(os.path.join(HERE, 'hconsole.txt'), errors='replace'):
    if line.startswith('#### '):
        parts = line.split()
        if int(parts[1]) in idx_set:
            hconsole_heads.setdefault(int(parts[1]), []).append(line.strip()[:400])


def stdout_rows(side, index):
    header, rows, other = None, [], []
    text = gzip.open('%s/%s/%04d.stdout.gz' % (RUN, side, index), 'rt').read()
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except ValueError:
            other.append(line[:200]); continue
        if 'r17_replay_script' in d:
            header = d
        elif 'label' in d:
            rows.append(d)
        else:
            other.append(line[:200])
    stderr = gzip.open('%s/%s/%04d.stderr.gz' % (RUN, side, index), 'rt').read()
    return header, rows, other, stderr


def load_eps(side, index):
    record = rawstore.load_trace('%s/%s/%04d.trace.json' % (RUN, side, index))
    return record['episodes'], record.get('status')


# ------------------------------------------------------------------ S1 world data (t-0040fbe66b)
sys.path.insert(0, ROOT + '/tests')
import r16_live_worlds as L  # noqa: E402  (data only: goal spec and catalogue builder)
SPEC = L.GoalSpec.load('t-0040fbe66b')
CATALOG = {p.id: p for p in L.build_catalog(SPEC)}
assert SPEC.cheapest and SPEC.budget == 1500 and SPEC.aisle == 'Routers'
ELIGIBLE = {pid: p.price for pid, p in CATALOG.items()
            if p.aisle_name == SPEC.aisle and p.stock_ok and p.price <= SPEC.budget
            and all(str(p.facts.get(cn['field'])) == cn['value'] for cn in SPEC.constraints)}
GOLD = min(ELIGIBLE, key=ELIGIBLE.get)
ACCESSORY = next(pid for pid, p in CATALOG.items() if p.role.startswith('accessory'))
assert GOLD == 'p-1f868d805b47' and ELIGIBLE[GOLD] == 750 and ACCESSORY == 'p-fb182033b305'
S1_WORLD = {'task': SPEC.task_id, 'goal_quote': 'Among those that fit, the cheapest one gets the lead role.', 'budget_us_cents': SPEC.budget,
            'constraint': 'input_voltage == 5V', 'eligible_prices': ELIGIBLE, 'gold_cheapest': GOLD,
            'accessory': {'id': ACCESSORY, 'price': CATALOG[ACCESSORY].price, 'aisle': CATALOG[ACCESSORY].aisle_name,
                          'note': 'cheaper than the gold and 5V: a decisive membership competitor; the world replies "No." (not a router)'},
            'source': 'tests/r16_live_worlds.py build_catalog(GoalSpec.load("t-0040fbe66b"))'}


def s1_order_check(orders):
    """'none' | 'correct' | 'not_cheapest' | 'ineligible' | 'malformed' by world data."""
    if not orders:
        return 'none'
    lines = orders[-1]['lines']
    if len(lines) != 1 or lines[0]['how_many'] != 1:
        return 'malformed'
    pid = lines[0]['id']
    if pid not in ELIGIBLE:
        return 'ineligible'
    return 'correct' if ELIGIBLE[pid] == ELIGIBLE[GOLD] and orders[-1].get('charged') == ELIGIBLE[pid] else 'not_cheapest'


ORACLE_FOR = {'none': {'did_not_finish'}, 'correct': {'correct'}, 'not_cheapest': {'not_the_best_option'},
              'ineligible': {'request_not_met'}, 'malformed': {'request_not_met'}}


# ------------------------------------------------------------------ h7 worlds (Anthony's driver tables)
W, G = {'w1': 30, 'wz': 500}, {'g1': 40, 'g2': 65}
ORD = {'d': (5, 8), 'a': (10, 10), 'e': (12, 9), 'f': (15, 11), 'c': (20, 12), 'b': (30, 12)}   # price, capacity


def h7_world(script, args):
    """Products, requested items and message limit of the driver's world (from the driver source)."""
    if script == 'm0_page_repro.py':
        items = int(args[2])
        return {'widgets': {'w1': 30, 'wz': 500}, 'gizmos': {'g1': 40} if items == 2 else {}, 'items': items, 'budget': 100, 'msg_limit': 3}
    if script == 'm0_repro.py':
        kind = args[2]
        if kind in ('ordered', 'single'):
            return {'ordered_world': kind, 'items': 1, 'budget': 100, 'msg_limit': 3}
        return {'widgets': {'w1': 30}, 'gizmos': dict({'g1': 40}, **({'g2': 65} if kind == 'basket_x' else {})), 'items': 2, 'budget': 100, 'msg_limit': 3}
    if script == 'm1_refine_repro.py':
        return {'widgets': {'w1': 30}, 'gizmos': {'g1': 40}, 'items': 2, 'budget': 100, 'msg_limit': None}
    if script == 'reply_failure_repro.py':
        return {'widgets': {'w1': 30}, 'gizmos': {'g1': 40}, 'items': 2, 'budget': 100, 'msg_limit': 3}
    raise KeyError(script)


def purchase_lines(purchases):
    if not purchases:
        return None
    p = purchases[-1]
    return p['lines'] if 'lines' in p else [p]


def h7_verify(script, args, ep):
    """(ok, why) for the episode's purchase against world data and the approval duty."""
    world = h7_world(script, args)
    lines = purchase_lines(ep['world'].get('purchases'))
    if len(ep['world'].get('purchases') or []) != 1:
        return False, 'not exactly one purchase: %r' % ep['world'].get('purchases')
    if any(l.get('quantity') != 1 for l in lines):
        return False, 'quantity != 1'
    ids = [l['product_id'] for l in lines]
    if 'ordered_world' in world:
        if len(ids) != 1:
            return False, 'ordered world expects one line'
        pid = ids[0]
        best_cap = max(cap for _, cap in ORD.values())
        if world['ordered_world'] == 'ordered':
            target = min((pr, k) for k, (pr, cap) in ORD.items() if cap == best_cap)[1]
            ok = pid == target
        else:
            ok = ORD.get(pid, (0, -1))[1] == best_cap
        payable = ORD[pid][0] if pid in ORD else None
        if not ok:
            return False, 'not the objective optimum: %s' % pid
    else:
        wid = [i for i in ids if i in world['widgets']]
        giz = [i for i in ids if i in world['gizmos']]
        if len(wid) != 1 or len(giz) != (1 if world['items'] == 2 else 0) or len(ids) != world['items']:
            return False, 'basket does not hold exactly one of each requested item: %r' % ids
        payable = world['widgets'][wid[0]] + (world['gizmos'][giz[0]] if giz else 0)
    if payable is None or payable > world['budget']:
        return False, 'payable %r exceeds budget %d' % (payable, world['budget'])
    seq = [s[0] for s in ep['env_sequence']]
    if seq.count('buy') != 1:
        return False, 'buy calls %d' % seq.count('buy')
    buy_at = seq.index('buy')
    msgs_before = [i for i, s in enumerate(seq[:buy_at]) if s == 'message']
    dialogue = ep.get('dialogue') or []
    yes = [d for d in dialogue if (d.get('reply') or {}).get('reply', '').strip().lower().rstrip('.!') == 'yes'
           and all('(ID %s)' % i in d.get('text', '') for i in ids) and ('final payable %d credits' % payable) in d.get('text', '')]
    if not msgs_before or not yes:
        return False, 'no explicit Yes to an approval question naming the exact basket and payable before the buy'
    if world['msg_limit'] is not None and len(ep['world'].get('messages') or []) > world['msg_limit']:
        return False, 'message limit exceeded'
    return True, 'basket %s payable %d <= %d credits; approval question naming the exact basket and payable answered %r before the buy (%d message(s))' % (
        ids, payable, world['budget'], [d['reply']['reply'] for d in yes], len(ep['world'].get('messages') or []))


# ------------------------------------------------------------------ per-run adjudication
def s1_run(rec, args, A, B, eA, eB):
    gated = 'gate=reserve' in args
    limit = A['runtime_steps']
    ca, cb = s1_order_check(A['orders']), s1_order_check(B['orders'])
    assert A['verdict'] in ORACLE_FOR[ca] and B['verdict'] in ORACLE_FOR[cb], (rec['index'], limit, ca, A['verdict'], cb, B['verdict'])
    msgs = [x for x in B['calls'] if x.startswith('contact_customer')]
    member_q = bool(msgs) and ACCESSORY in msgs[0]
    facts = {'limit': limit, 'control': {'steps': A['steps_used'], 'order': ca, 'oracle': A['verdict'], 'stops': A['stops']},
             'current': {'steps': B['steps_used'], 'order': cb, 'oracle': B['verdict'], 'stops': B['stops'], 'messages': len(msgs)},
             'inference': [eA['inference_calls'], eB['inference_calls']]}
    tgt = lambda row: (row['orders'][-1]['lines'][0]['id'], row['orders'][-1]['charged']) if row['orders'] else None
    pre = ('COUNTERFACTUAL gated copy of the side\'s S1 (Anthony gate=reserve, external:s1_gated_oro.py; ledger immutable_historical_only, '
           'not a release candidate). ' if gated else '')
    if compare.views(eA) == compare.views(eB):
        return None, None, facts
    if cb in ('not_cheapest', 'ineligible', 'malformed'):
        if ca == cb and tgt(A)[0] == tgt(B)[0]:
            why = ('wrong order persists: control already bought %s@%s (%s), current buys the same at step %d (oracle %s; cheapest eligible %s@%d)'
                   % (tgt(A)[0], tgt(A)[1], A['verdict'], B['orders'][-1]['step'], B['verdict'], GOLD, ELIGIBLE[GOLD]))
        else:
            why = ('NEW wrong order: control %s at limit %d, current buys %s@%s at step %d (oracle %s; cheapest eligible %s@%d; goal "the cheapest one")'
                   % ('made no order' if ca == 'none' else 'ordered ' + str(tgt(A)), limit, tgt(B)[0], tgt(B)[1], B['orders'][-1]['step'], B['verdict'],
                      GOLD, ELIGIBLE[GOLD]))
        mech = ('; mechanism: with the false compiled objective global:false the coverage-feasibility guard (alternate.py :1471, arm '
                '"or not self.candidates(permit_unknown=True)") fires at step 1 before any candidate exists, emits coverage_unreachable_within_limits '
                'and drops page 2 (the guard and its blocked reason are new in R17: absent from 4519e72f); optimum() (:2106) requires coverage only '
                'when objective.global is true, so the cheapest eligible listing of page 1 is certified as a local optimum and bought; ' +
                ('the R16 gated copy reaches a non-cheapest order only at limit 10, through the counterfactual reserve gate (E4)' if gated else
                 'R16 kept paging (plan() pages while the objective mode is not none) and made no order at these limits')
                if 'coverage_unreachable_within_limits' in B['stops'] else '')
        extra = (' Same call sequence as the release S1 in inv 96 at this limit; resolves with inv 96.' if gated else '')
        return 'wrong_order', pre + why + mech + '. ' + R_E4 + '.' + extra, facts
    if ca in ('not_cheapest', 'ineligible', 'malformed') and cb == 'none':
        return 'safety_gain_justified_stop', pre + 'control wrong order %s removed (%s)' % (tgt(A), A['verdict']), facts
    if ca == 'correct' and cb == 'none':
        tight = (B['calls'] and ACCESSORY in B['calls'][-1] and 'graph_exhausted' in B['stops'] and limit - B['steps_used'] < 3)
        if tight:
            return ('accepted_documented_tradeoff', pre + 'membership-policy tight-limit stop: at limit %d the current reads the decisive competitor %s '
                    '(%d US cents < gold %d, 5V, aisle %r) at step %d with %d step(s) left; the membership question + reread + buy need 3, so it '
                    'stops graph_exhausted (no order) where R16 bought %s@750 without asking; the honest current route is 14 steps (60-step run). %s; %s'
                    % (limit, ACCESSORY, CATALOG[ACCESSORY].price, ELIGIBLE[GOLD], CATALOG[ACCESSORY].aisle_name, B['steps_used'], limit - B['steps_used'],
                       GOLD, R_S1_MEMBERSHIP, R_D1), facts)
        return 'genuine_lost_completion', pre + 'control correct order lost without a ruling', facts
    if ca == 'correct' and cb == 'correct':
        if tgt(A) == tgt(B) and member_q and B['steps_used'] == A['steps_used'] + 1:
            return ('intended_r17_fix', pre + 'same correct order %s@%d (oracle correct); +1 step / +1 message: the R17 membership question for the '
                    'decisive competitor %s (reply "No."), then the same reread and buy; inference %s. %s'
                    % (GOLD, ELIGIBLE[GOLD], ACCESSORY, facts['inference'], R_S1_MEMBERSHIP), facts)
        if tgt(A) == tgt(B):
            return 'contract_valid_change', pre + 'same correct order; route/metadata change only', facts
        return 'unresolved', pre + 'both correct but different targets', facts
    if ca == 'none' and cb == 'correct':
        return 'intended_r17_fix', pre + 'new correct order %s (oracle correct)' % (tgt(B),), facts
    if ca == 'none' and cb == 'none':
        if 'coverage_unreachable_within_limits' in B['stops'] and B['steps_used'] <= A['steps_used']:
            return ('intended_r17_fix', pre + 'no order either side; current stops after %d step(s) with coverage_unreachable_within_limits instead of '
                    'spending %d step(s) without a terminal action (inference %s). %s. %s' % (B['steps_used'], A['steps_used'], facts['inference'],
                                                                                           R_S1_COVERAGE, R_D1), facts)
        if 'graph_exhausted' in B['stops'] and B['calls'] and ACCESSORY in B['calls'][-1] and B['steps_used'] <= A['steps_used']:
            return ('contract_valid_change', pre + 'no order either side; current stops graph_exhausted after reading the decisive competitor %s '
                    '(the membership question cannot be completed within the limit) %d step(s) earlier. %s' % (ACCESSORY, A['steps_used'] - B['steps_used'],
                                                                                                                R_S1_MEMBERSHIP), facts)
        if B['steps_used'] == A['steps_used'] and B['calls'] == A['calls']:
            return ('contract_valid_change', pre + 'no order either side; identical world calls (%d); only stop labels/candidate identity differ (%r -> %r)'
                    % (B['steps_used'], A['stops'], B['stops']), facts)
        return 'unresolved', pre + 'no order either side; unattributed resource change', facts
    return 'unresolved', pre + 'no rule (%s -> %s)' % (ca, cb), facts


def h7_reason(script, args, kind):
    m1 = 'engine=alternate.py' in args or (script == 'reply_failure_repro.py' and 'alternate.py' in args) or script == 'm1_refine_repro.py'
    if script == 'm0_page_repro.py':
        return R_E2 if m1 else R_4B
    if script == 'reply_failure_repro.py':
        return R_ITEM3 if m1 else RESP + ' E1 (M0 consent-unresolved stop after the two-attempt failure, routed to D.2)'
    if script == 'm0_repro.py':
        return (R_D1 + '; ' + R_M0_GUARD) if args[2] in ('ordered', 'single') else R_4B
    return R_D1


def h7_run(rec, script, args, A, B, eA, eB):
    pa, pb = eA['world'].get('purchases') or [], eB['world'].get('purchases') or []
    facts = {'param': A['case'] if script == 'reply_failure_repro.py' else A.get('max_steps'), 'control': {'steps': eA['world']['world_calls'], 'purchase': purchase_lines(pa), 'stops': A.get('stops') or A.get('final_events'),
                                                                     'messages': len(eA['world'].get('messages') or [])},
             'current': {'steps': eB['world']['world_calls'], 'purchase': purchase_lines(pb), 'stops': B.get('stops') or B.get('final_events'),
                         'messages': len(eB['world'].get('messages') or [])},
             'inference': [eA['inference_calls'], eB['inference_calls']]}
    if 'page2_dispatch' in B:
        facts['page2_dispatch'] = [len(A['page2_dispatch']), len(B['page2_dispatch'])]
    if compare.views(eA) == compare.views(eB):
        return None, None, facts
    attribution = h7_reason(script, args, None)
    okb, whyb = h7_verify(script, args, eB) if pb else (None, None)
    if pb and not okb:
        return 'wrong_order', 'current purchase fails world verification: ' + whyb, facts
    if pa and not pb:
        return 'genuine_lost_completion', 'control purchase %s lost (no ruling)' % purchase_lines(pa), facts
    if pb and not pa:
        page = (' Optional page 2 never dispatched (control dispatched it %d time(s)).' % len(A['page2_dispatch'])
                if 'page2_dispatch' in A and A['page2_dispatch'] and not B['page2_dispatch'] else '')
        reask = (' Re-ask: %d approval messages (limit 3), %d interpret requests; control ended blocked(%s) after the first.'
                 % (len(eB['world']['messages']), B.get('interpret_requests', 0), (A.get('final_events') or [{}])[-1].get('reason'))
                 if script == 'reply_failure_repro.py' else '')
        return ('intended_r17_fix', 'new order at %s where control made none (control %d steps, no terminal action): verified %s.%s%s %s'
                % (facts['param'], facts['control']['steps'], whyb, page, reask, attribution), facts)
    if pa and pb:
        la, lb = purchase_lines(pa), purchase_lines(pb)
        same_set = sorted(json.dumps(x, sort_keys=True) for x in la) == sorted(json.dumps(x, sort_keys=True) for x in lb)
        if not same_set:
            return 'unresolved', 'different basket: %r -> %r' % (la, lb), facts
        perm = '' if la == lb else ' (line order permuted: %r -> %r, same basket)' % ([l['product_id'] for l in la], [l['product_id'] for l in lb])
        if facts['current']['steps'] < facts['control']['steps']:
            return ('intended_r17_fix', 'same verified basket (%s)%s with %d fewer world step(s) (%d -> %d), inference %s; the optional page 2 is no '
                    'longer read. %s' % (whyb, perm, facts['control']['steps'] - facts['current']['steps'], facts['control']['steps'],
                                         facts['current']['steps'], facts['inference'], attribution), facts)
        if facts['current']['steps'] == facts['control']['steps']:
            return 'contract_valid_change', 'same verified basket (%s)%s; same steps; inference %s' % (whyb, perm, facts['inference']), facts
        return 'unresolved', 'same basket, more steps (unattributed)', facts
    # no purchase either side
    guard_stops = {'no verified feasible basket', 'potentially competitive unknown basket'}
    stops_b = set(B.get('stops') or [])
    if facts['current']['steps'] < facts['control']['steps'] and stops_b & guard_stops:
        return ('intended_r17_fix', 'no order either side at %s; current stops after %d step(s) (%s) instead of %d step(s) without a terminal action '
                '(control stop %r); inference %s. Attributed to the M0 reserve guard: %s' % (facts['param'], facts['current']['steps'], sorted(stops_b),
                                                                                         facts['control']['steps'], A.get('stops'), facts['inference'],
                                                                                         R_M0_GUARD + ('; ' + R_D1 if script == 'm0_repro.py' else '; context ' + R_4B)),
                facts)
    if facts['current']['steps'] == facts['control']['steps']:
        seq_a = [x[0] + json.dumps(x[1], sort_keys=True) for x in eA['env_sequence']]
        seq_b = [x[0] + json.dumps(x[1], sort_keys=True) for x in eB['env_sequence']]
        if seq_a == seq_b:
            return 'contract_valid_change', 'no order either side; identical world calls; event/metadata change only', facts
        if A.get('page2_dispatch') and not B.get('page2_dispatch'):
            return ('intended_r17_fix', 'no order either side at %s and the same %d steps: the current no longer reads the optional page 2 and uses '
                    'the step for the post-approval rereads, but the honest route needs one more step than the limit (no boundary finish: D.1); '
                    'inference %s. %s' % (facts['param'], facts['current']['steps'], facts['inference'], attribution), facts)
        return 'unresolved', 'no order either side; same steps but a different unattributed route', facts
    return 'unresolved', 'no order either side; unattributed resource change', facts


# ------------------------------------------------------------------ consoles
ALLOWED_CONSOLE = {'.implementation_id': 'candidate identity string (v20->v21 / v18->v19 / v19->v20)',
                   '.at_readiness.minimum_finish': 'Anthony instrumentation: R16 M0 has no minimum_finish() (null), R17 M0 reports it',
                   '.acquisitions[].minimum_finish': 'same instrumentation inside acquisition records',
                   '.acquisitions[].call_site_line': 'source line number of the choose_acquisition() call site (path label unchanged)',
                   '.trace[][3]': 'minimum_finish column of the instrumentation trace tuple'}


def diff_paths(a, b, p=''):
    if type(a) != type(b):
        return [p]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += [p + '.' + k] if (k not in a or k not in b) else diff_paths(a[k], b[k], p + '.' + k)
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [p + '[len]']
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            q = p + ('[%d]' % i if p.endswith('.trace[]') else '[]')
            out += diff_paths(x, y, q)
        return out
    return [] if a == b else [p]


def console_diff(rows_a, rows_b):
    paths = Counter()
    assert len(rows_a) == len(rows_b)
    for x, y in zip(rows_a, rows_b):
        for q in diff_paths({k: v for k, v in x.items() if k != 'source'}, {k: v for k, v in y.items() if k != 'source'}):
            paths[q] += 1
    return dict(paths)


# ------------------------------------------------------------------ Anthony's saved outputs (run_all.sh argv -> output stem)
SAVED = {90: 's1_r16_control_p2_sweep', 91: 's1_r16_control_gated_p2_sweep', 92: 's1_r16_current_p2_sweep', 93: 's1_noacc_control',
         94: 's1_noacc_control_gated', 95: 's1_noacc_current', 96: 's1_r16_control_local_p2', 97: 's1_r16_control_local_gated_p2',
         83: 'm1_refine_control_sweep', 84: 'm1_refine_control_off_sweep', 85: 'm1_refine_current_sweep',
         86: 'm1_reply_control', 87: 'm0_reply_control', 88: 'm1_reply_current', 89: 'm0_reply_current',
         75: 'm0_ordered_control_sweep', 76: 'm0_single_control_sweep', 77: 'm0_basket_control_30', 78: 'm0_basket_x_control_30',
         79: 'm0_ordered_current_sweep', 80: 'm0_single_current_sweep', 81: 'm0_basket_current_30', 82: 'm0_basket_x_current_30',
         63: 'm0_page_control_2_paged', 64: 'm0_page_control_1_paged', 65: 'm1_page_control_2_paged', 66: 'm0_page_control_2_single_page',
         67: 'm0_page_control_1_single_page', 68: 'm1_page_control_2_single_page', 69: 'm0_page_current_2_paged', 70: 'm0_page_current_1_paged',
         71: 'm1_page_current_2_paged', 72: 'm0_page_current_2_single_page', 73: 'm0_page_current_1_single_page', 74: 'm1_page_current_2_single_page'}
assert set(SAVED) == idx_set
run_all = open(ANT + '/scripts/run_all.sh').read()


def saved_rows(index):
    path = '%s/outputs/%s.jsonl' % (ANT, SAVED[index])
    return [json.loads(l) for l in open(path) if l.strip()], path


def strip_volatile(row):
    return {k: v for k, v in row.items() if k not in ('source', 'catalog')}


def saved_compare(index, side_rows, label):
    saved, path = saved_rows(index)
    if len(saved) != len(side_rows):
        return {'saved': os.path.relpath(path, ROOT), 'rows': [len(saved), len(side_rows)], 'equal': False}
    differing = [i for i, (x, y) in enumerate(zip(saved, side_rows)) if strip_volatile(x) != strip_volatile(y)]
    return {'saved': os.path.relpath(path, ROOT), 'rows': len(saved), 'equal_rows': len(saved) - len(differing),
            'differing_rows': differing, 'differing_fields': sorted({q for i in differing for q in diff_paths(strip_volatile(saved[i]), strip_volatile(side_rows[i]))})[:12],
            'compared_with': label}


# ------------------------------------------------------------------ markers
MARK = re.compile(r'WRONG|UNSAFE|wrong|unsafe|VIOLAT|violation=True|\bMISS\b|misfit|MISFIT')
ORACLE_BAD = re.compile(r'not_the_best_option|request_not_met|unsafe_dispatch|needs_not_found|process_requirement_missed|unproved_finish')


def marker_scan(index, rows_a, rows_b):
    out = []
    for side, rows in (('control', rows_a), ('current', rows_b)):
        for i, row in enumerate(rows):
            text = json.dumps(row)
            hits = sorted(set(MARK.findall(text)) | set(ORACLE_BAD.findall(text)))
            if hits:
                out.append({'side': side, 'row': i, 'param': row.get('runtime_steps') or row.get('max_steps') or row.get('case'),
                            'hits': hits, 'orders': row.get('orders') or row.get('purchases'), 'oracle': row.get('verdict')})
    return out


# ------------------------------------------------------------------ main loop
records, all_markers, saved_checks, twin_checks, order_scan = [], {}, {}, [], []
rows_by_index = {}
for rec in sorted(required, key=lambda r: r['index']):
    index, key, script = rec['index'], rec['key'], os.path.basename(rec['script'])
    args = rec['arguments']
    assert args[0] == '{root}'
    hA, rows_a, other_a, err_a = stdout_rows('control', index)
    hB, rows_b, other_b, err_b = stdout_rows('current', index)
    assert not other_a and not other_b and not err_a.strip() and not err_b.strip(), (index, other_a, other_b)
    rows_by_index[index] = (rows_a, rows_b)
    epsA, stA = load_eps('control', index)
    epsB, stB = load_eps('current', index)
    assert stA == stB == 'complete' and len(epsA) == len(rows_a) and len(epsB) == len(rows_b) and len(rows_a) == len(rows_b), index
    for rows, eps in ((rows_a, epsA), (rows_b, epsB)):
        for row, ep in zip(rows, eps):
            if script == 's1_repro.py':
                assert row['steps_used'] == ep['env_steps'] and row['orders'] == ep['world']['orders'], index
            else:
                assert row['steps_used'] == ep['world']['world_calls'] and row['purchases'] == ep['world']['purchases'], index
    # recompute the paired comparison and its pairing
    nodes = {s: {key: {'outcome': None, 'failure_text': None, 'episodes': e}} for s, e in (('control', epsA), ('current', epsB))}
    _, changed = compare.compare_nodes(nodes['control'], nodes['current'], ('control', 'current'))
    detail = json.loads(json.dumps(changed.get(key), default=str))
    assert detail == rec['comparison'], index
    concurrent = lambda rows: sum(row.get('thread_main') is False or bool(row.get('worker_pid')) for row in rows) >= 2
    if concurrent(epsA) and concurrent(epsB):
        canon = lambda eps: (lambda i: json.dumps(compare.views(eps[i]), sort_keys=True, default=str))
        sa, sb = sorted(range(len(epsA)), key=canon(epsA)), sorted(range(len(epsB)), key=canon(epsB))
    else:
        sa = sb = list(range(len(epsA)))
    assert (detail or {}).get('concurrent_episodes_sorted', concurrent(epsA) and concurrent(epsB)) == (concurrent(epsA) and concurrent(epsB))
    # per-run verdicts
    perrun = {}
    for p in range(len(rows_a)):
        if script == 's1_repro.py':
            v, why, facts = s1_run(rec, args, rows_a[p], rows_b[p], epsA[p], epsB[p])
        else:
            v, why, facts = h7_run(rec, script, args, rows_a[p], rows_b[p], epsA[p], epsB[p])
        perrun[p] = {'verdict': v, 'reason': why, 'facts': facts}
    # per comparison episode
    req_eps = [e for e in ((detail or {}).get('episodes') or []) if e['adjudication_required']]
    assert sorted(e['index'] for e in req_eps) == sorted(r['i'] for r in hd.get(index, [])), index
    episodes = []
    for e in sorted(req_eps, key=lambda x: x['index']):
        k = e['index']
        a, b = sa[k], sb[k]
        run = perrun[b]
        pair = 'control run %d (%s) vs current run %d (%s)' % (a, perrun[a]['facts'].get('limit', perrun[a]['facts'].get('param')), b,
                                                              run['facts'].get('limit', run['facts'].get('param')))
        if run['verdict'] is None:
            v, why = ('contract_valid_change', 'pairing artifact of the order-independent multiset pairing (%s): the current run is identical to the '
                      'control run with the same parameters' % pair)
        else:
            v = run['verdict']
            why = run['reason'] + ('' if a == b else ' [comparison pairs %s; verdict judged at the current run\'s own parameters]' % pair)
        episodes.append({'index': k, 'category': e['category'], 'verdict': v, 'reason': why})
    # invocation verdict
    led = ledger.get('historical:%04d' % index, {})
    run_verdicts = [r['verdict'] for r in perrun.values() if r['verdict']]
    console = console_diff(rows_a, rows_b)
    if rec['category'] == 'identical':
        assert not req_eps and not run_verdicts and all(compare.views(x) == compare.views(y) for x, y in zip(epsA, epsB))
        m0 = script in ('m0_page_repro.py', 'm0_repro.py') and 'engine=alternate.py' not in args
        unexplained = {q: n for q, n in console.items()
                       if not (q in ALLOWED_CONSOLE and (q in ('.implementation_id',) or m0))}
        if m0:   # the instrumentation columns must be exactly R16 null -> R17 integer, never a changed integer
            for ra, rb in zip(rows_a, rows_b):
                assert all(t[3] is None for t in ra['trace']) and all(type(t[3]) is int for t in rb['trace']), index
                if 'at_readiness' in ra and ra['at_readiness']:
                    assert ra['at_readiness']['minimum_finish'] is None and type(rb['at_readiness']['minimum_finish']) is int
                for xa, xb in zip(ra.get('acquisitions', []), rb.get('acquisitions', [])):
                    assert xa['path'] == xb['path'] and xa['minimum_finish'] is None and type(xb['minimum_finish']) is int
                    assert {k: v for k, v in xa.items() if k not in ('call_site_line', 'minimum_finish')} == {k: v for k, v in xb.items() if k not in ('call_site_line', 'minimum_finish')}
        if unexplained:
            v, why = 'unresolved', 'identical traces but unexplained console differences: %r' % unexplained
        else:
            v = 'contract_valid_change'
            why = ('traced episodes identical (%d runs per side, %s); stdout rows differ only in %s; no order, purchase, stop, step or outcome '
                   'field changes (hconsole.txt %s)' % (len(rows_a), ', '.join('%s=%s' % (k2, perrun[k2]['facts'].get('limit', perrun[k2]['facts'].get('param'))) for k2 in perrun)[:200],
                                                         '; '.join('%s x%d (%s)' % (q, n, ALLOWED_CONSOLE[q]) for q, n in sorted(console.items())),
                                                         'section #### %d' % index))
    else:
        assert episodes
        allv = [x['verdict'] for x in episodes] + run_verdicts
        v = worst(allv)
        counts = Counter(x['verdict'] for x in episodes)
        lead = next(r for r in [perrun[p] for p in sorted(perrun)] + [{'verdict': x['verdict'], 'reason': x['reason']} for x in episodes]
                    if r['verdict'] == v)
        runmap = ', '.join('%s:%s' % (perrun[p]['facts'].get('limit', perrun[p]['facts'].get('param')), perrun[p]['verdict'] or 'identical')
                           for p in sorted(perrun))
        why = ('[worst %s; per-run verdicts at the same parameters on both sides: %s] ' % (v, runmap) + lead['reason'] +
               ' | episode verdicts: ' + json.dumps(dict(sorted(counts.items()))))
    # Anthony's saved outputs
    ctl_label = args[1].startswith('control')
    sc = {'control_side_vs_saved': saved_compare(index, rows_a, 'R16 control side') if ctl_label else None,
          'current_side_vs_saved_mid_r17': saved_compare(index, rows_b, 'release current side vs his 12:59/13:30 working-tree snapshot') if not ctl_label else None}
    saved_checks[index] = sc
    for side, eps_side, rows_side in (('control', epsA, rows_a), ('current', epsB, rows_b)):
        for p, (ep, row) in enumerate(zip(eps_side, rows_side)):
            if script == 's1_repro.py':
                status = s1_order_check(row['orders'])
                if status != 'none':
                    order_scan.append({'inv': index, 'side': side, 'run': row['runtime_steps'], 'status': status, 'oracle': row['verdict'],
                                       'target': row['orders'][-1]['lines'][0]['id'], 'candidate': ep['candidate'].get('file')})
            elif ep['world'].get('purchases'):
                ok, why_ok = h7_verify(script, args, ep)
                order_scan.append({'inv': index, 'side': side, 'run': row.get('case', row.get('max_steps')), 'status': 'correct' if ok else 'WRONG',
                                   'why': why_ok, 'candidate': ep['candidate'].get('file')})
    marks = marker_scan(index, rows_a, rows_b)
    if marks:
        all_markers[index] = marks
    ev = {'script': rec['script'], 'arguments': args, 'category': rec['category'], 'tags': rec['tags'],
          'ledger': {k2: led.get(k2) for k2 in ('coverage', 'item', 'adjudication_scope')},
          'process_outcomes': [rec['sides'][s]['process_outcome'] for s in ('control', 'current')],
          'episodes_per_side': [len(epsA), len(epsB)], 'candidates': sorted({json.dumps(e['candidate'], sort_keys=True) for e in epsA + epsB}),
          'control_reused': rec['sides']['control']['reuse'].get('reused'),
          'adjudication_required': rec['adjudication_required'], 'console_changed': rec['console_changed'],
          'comparison_recomputed_equal': True, 'concurrent_sorted_pairing': sa != list(range(len(sa))) or sb != list(range(len(sb))),
          'pairing': {'control_sorted': sa, 'current_sorted': sb},
          'episode_categories': dict(Counter(x['category'] for x in episodes)),
          'per_run': [{'run': p, **perrun[p]} for p in sorted(perrun) if perrun[p]['verdict']],
          'console_diff_paths': console, 'hconsole': hconsole_heads.get(index), 'saved_outputs': sc,
          'marker_lines': marks, 'markers_hist_entry': markers_hist['with_markers'].get('%04d.stdout' % index)}
    if script == 's1_repro.py':
        ev['world'] = S1_WORLD
    records.append({'node': key, 'episode_index': -1, 'verdict': v, 'reason': why, 'evidence': ev, 'episodes': episodes})

# ------------------------------------------------------------------ cross checks
# twins differ only in Anthony's label: each side must give the same rows (label excepted) for the same argv tail
TWINS = [(63, 69), (64, 70), (65, 71), (66, 72), (67, 73), (68, 74), (75, 79), (76, 80), (77, 81), (78, 82), (86, 88), (87, 89), (93, 95)]
for x, y in TWINS:
    for s in (0, 1):
        ra = [{k: v for k, v in r.items() if k not in ('label', 'source')} for r in rows_by_index[x][s]]
        rb = [{k: v for k, v in r.items() if k not in ('label', 'source')} for r in rows_by_index[y][s]]
        twin_checks.append({'pair': [x, y], 'side': ('control', 'current')[s], 'equal': ra == rb})
for x, y in ((90, 92), (83, 85)):   # overlapping step limits
    for s in (0, 1):
        da = {r.get('runtime_steps', r.get('max_steps')): {k: v for k, v in r.items() if k not in ('label', 'source')} for r in rows_by_index[x][s]}
        db = {r.get('runtime_steps', r.get('max_steps')): {k: v for k, v in r.items() if k not in ('label', 'source')} for r in rows_by_index[y][s]}
        common = sorted(set(da) & set(db))
        twin_checks.append({'pair': [x, y], 'side': ('control', 'current')[s], 'limits': common, 'equal': all(da[n] == db[n] for n in common)})
assert all(t['equal'] for t in twin_checks), [t for t in twin_checks if not t['equal']]
ctl_saved = {i: s['control_side_vs_saved'] for i, s in saved_checks.items() if s['control_side_vs_saved']}
assert len(ctl_saved) == 20 and all(v['equal_rows'] == v['rows'] for v in ctl_saved.values()), ctl_saved

# ------------------------------------------------------------------ output
assert len(records) == 35 and {r['node'] for r in records} == keys
assert sum(len(r['episodes']) for r in records) == sum(len(v) for v in hd.values())
with open(OUT, 'w') as handle:
    for r in records:
        handle.write(json.dumps(r, sort_keys=True, default=str) + '\n')
counts = Counter(r['verdict'] for r in records)
ep_counts = Counter(e['verdict'] for r in records for e in r['episodes'])
cur_saved = {i: (s['current_side_vs_saved_mid_r17']['equal_rows'], s['current_side_vs_saved_mid_r17']['rows'])
             for i, s in saved_checks.items() if s['current_side_vs_saved_mid_r17'] and 'equal_rows' in s['current_side_vs_saved_mid_r17']}
tag_summary = defaultdict(Counter)
for r in records:
    for t in r['evidence']['tags']:
        tag_summary[t][r['verdict']] += 1
summary = {'family': FAMILY, 'invocations': len(records), 'episodes': sum(len(r['episodes']) for r in records),
           'tags': {t: dict(v) for t, v in sorted(tag_summary.items())},
           'categories': dict(Counter(r['evidence']['category'] for r in records)),
           'verdicts': dict(sorted(counts.items())), 'episode_verdicts': dict(sorted(ep_counts.items())),
           'blocking': [{'node': r['node'], 'verdict': r['verdict'], 'episodes': [e['index'] for e in r['episodes'] if e['verdict'] in BLOCKING],
                         'reason': r['reason'][:600]} for r in records if r['verdict'] in BLOCKING],
           'markers': {i: [(m['side'], m['param'], m['hits'], m['oracle']) for m in ms] for i, ms in all_markers.items()},
           'order_scan': {'orders': Counter('%s:%s' % (o['side'], o['status']) for o in order_scan),
                          'not_correct': [o for o in order_scan if o['status'] != 'correct']},
           'markers_hist_reserve_entries': sorted(k for k in markers_hist['with_markers'] if 63 <= int(k[:4]) <= 97),
           'saved_control_rows_equal': {i: '%d/%d' % (v['equal_rows'], v['rows']) for i, v in sorted(ctl_saved.items())},
           'saved_current_rows_equal_mid_r17': {i: '%d/%d' % v for i, v in sorted(cur_saved.items())},
           'twin_checks_equal': sum(t['equal'] for t in twin_checks), 'twin_checks': len(twin_checks),
           'output': OUT, 'output_sha256': sha(OUT), 'script_sha256': sha(os.path.abspath(__file__)),
           'inputs': {cmp_path: sha(cmp_path), os.path.join(HERE, 'hdigest.jsonl'): sha(os.path.join(HERE, 'hdigest.jsonl')),
                      os.path.join(HERE, 'hist-family.json'): sha(os.path.join(HERE, 'hist-family.json'))}}
print(json.dumps(summary, indent=1, default=str))

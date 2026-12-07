"""Scratch adjudicator (R17 round 2, release-tests-4): changed MULTI and MIXED records listed in todo-tests-mm.json.

Inputs (read-only):
  todo-tests-mm.json, digest-tests.jsonl                        (this scratch dir)
  <RUN>/comparison.json, <RUN>/{control,current}/<case>.json.gz / .stdout.gz (replays), shard-*.jsonl.gz (pytest)
  <RUN3>/current/shard-*.jsonl.gz                                (round-1 current, for the M1 v19 -> v20 checks only)
Output: verdicts-tests-r2-mm.jsonl, one row per todo key {"node", "episode_index", "verdict", "reason", "evidence"};
        verdicts-tests-r2-mm.summary.json (counts, blocking rows, round-1 item confirmations, M1 negative-reply scan).
a = control 4519e72f bound to e8bb2e5b (M1 v18 / X1 v18 / M0 v20 / X0 v20); b = current cf1bee0a
(M1 basket_frontier.v20 6104beaa, X1 transaction_workflow.v20 1b55117a; M0 v21 b5690509 and X0 v21 5537960f unchanged since round 1).
Every row defaults to `unresolved`; every verdict is re-derived from the round-2 raw record.
usage: nice python3 -I adjudicate_r2_tests_mm.py
"""
import difflib, gzip, hashlib, json, os, re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = '/work/_tensor/oro/private/oro'
PAIRED = ROOT + '/notes/six-candidate-r17-remediation/paired'
RUN = PAIRED + '/release-tests-4'
RUN3 = PAIRED + '/release-tests-3'
OUT = os.path.join(HERE, 'verdicts-tests-r2-mm.jsonl')
SUMMARY = os.path.join(HERE, 'verdicts-tests-r2-mm.summary.json')
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'genuine_lost_completion', 'wrong_order', 'unresolved']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
SHA = {'X1_control': '8083a622d8c1cce0cb53335679d01cbc154c6f92976f107a0f02e963d1f3d80d',
       'X1_current': '1b55117a3d865e1d8c95bd2061479fb9fb0286df6bf7a79ab3eac5c7f1cdde39',
       'X0_control': 'aea6ead76886fec4167f0d60c9d3a782954d2b71f10a3b649375bb9074d41384',
       'X0_current': '5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b',
       'M1_control': '8bfb7402aaecf48510a91081bb6f9d852aa4b6ec717c034ce6bc9070ae360dba',
       'M1_current': '6104beaa0481ba5b8259141d00050f571b30b83512b03839dd5c1b9c00fefe48',
       'M0_control': '404aa9e2485e0b27d5c3b6910788d06d1c9402568518f48846fd9c7401264688',
       'M0_current': 'b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907'}
SHORT = {v: k for k, v in SHA.items()}
CURRENT_IDS = {'multi_optimizer.basket_frontier.v20', 'mixed_adaptive.transaction_workflow.v20'}
ORDER_FIELDS = ('orders', 'purchases', 'bought', 'order_info')
BUDGET_P12 = 2500
MIXED_REPORT = 'notes/six-candidate-r17-remediation/mixed/report.md, "Round two"'
MULTI_REPORT = 'notes/six-candidate-r17-remediation/multi/report.md, "Round two"'


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


todo = [tuple(x) for x in json.load(open(os.path.join(HERE, 'todo-tests-mm.json')))]
assert len(todo) == len(set(todo)) == 85
digest = {(r['node'], r['index']): r for r in map(json.loads, open(os.path.join(HERE, 'digest-tests.jsonl')))}
comparison = json.load(open(os.path.join(RUN, 'comparison.json')))
CONSOLE_CHANGED = set(comparison['replay_console']['changed'])


# ----------------------------------------------------------------------------- raw records
def views(episode):
    """compare.py views() (R17 copy): the fields the paired comparison diffs, and its multiset-sort key."""
    cand = episode.get('candidate') or {}
    world = episode.get('world') or {}
    present = [f for f in ORDER_FIELDS if f in world]
    if present:
        values = {f: world[f] for f in present if world[f] not in (None, [], {}, False, '', 0)}
        order = {'source': 'world', 'value': values} if values else None
    else:
        calls = [[row['name'], row['args']] for row in episode.get('terminal_calls', [])]
        order = {'source': 'terminal_calls', 'value': calls} if calls else None
    return {'candidate_file': [cand.get('file'), cand.get('external_sha256')], 'order': order,
            'terminal_calls': episode.get('terminal_calls'), 'world': episode.get('world'), 'finished': episode.get('finished'),
            'dialogue': episode.get('dialogue'),
            'resources': {k: episode.get(k) for k in ('env_counts', 'env_steps', 'inference_counts', 'inference_calls')},
            'sequence': episode.get('env_sequence'), 'events': episode.get('env_events'),
            'exceptions': [episode.get('exceptions'), episode.get('trace_errors')]}


def vdiff(a, b, skip=()):
    va, vb = views(a), views(b)
    return sorted(k for k in va if k not in skip and va[k] != vb[k])


canon = lambda e: json.dumps(views(e), sort_keys=True, default=str)  # noqa: E731
REPLAY = {}


def replay(side, case):
    if (side, case) not in REPLAY:
        d = json.load(gzip.open(os.path.join(RUN, side, case + '.json.gz')))
        assert d.get('error') is None and len(d['cases']) == 1, (side, case)
        REPLAY[(side, case)] = d['cases'][0]['episodes']
    return REPLAY[(side, case)]


def replay_pair(node, idx):
    """(control episode, current episode) as the comparison paired them, with the pairing mode."""
    case = node.split('::')[1]
    a, b = replay('control', case), replay('current', case)
    assert len(a) == len(b)
    if comparison['changed'][node].get('concurrent_episodes_sorted'):
        sa, sb = sorted(a, key=canon), sorted(b, key=canon)
        return sa[idx], sb[idx], 'multiset-sorted'
    assert a[idx]['ordinal'] == b[idx]['ordinal'] == idx, (node, idx)
    return a[idx], b[idx], 'execution order'


def cand_sha(e):
    c = e.get('candidate') or {}
    return c.get('external_sha256')


def calls(e):
    return [c[0] for c in e.get('env_sequence') or []]


def worders(e):
    w = e.get('world') or {}
    for f in ORDER_FIELDS:
        if w.get(f):
            return w[f]
    return None


def stdout(side, case):
    return gzip.open(os.path.join(RUN, side, case + '.stdout.gz'), 'rt', errors='replace').read().splitlines()


def stderr(side, case):
    return gzip.open(os.path.join(RUN, side, case + '.stderr.gz'), 'rt', errors='replace').read().splitlines()


def console_changes(case):
    """[(control line, current line)] of a replay console: replaced/inserted/deleted line pairs (difflib)."""
    a, b = stdout('control', case), stdout('current', case)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        la, lb = a[i1:i2], b[j1:j2]
        n = max(len(la), len(lb))
        out += [(la[k] if k < len(la) else None, lb[k] if k < len(lb) else None) for k in range(n)]
    return out


# ----------------------------------------------------------------------------- pytest raw records (one pass per shard)
PYTEST_NODES = {n[len('pytest::'):] for n, _ in todo if n.startswith('pytest::')}
NEITHER = 'tests/test_six_candidate_r15_multi_boundaries.py::test_conjunction_or_negated_list_is_not_a_one_of_witness[alternate.py-Neither steel nor aluminium.]'
NEG = re.compile(r"\b(no|not|never|neither|nor|except|excluding|without|avoid|anything but|non)\b", re.I)
BARE_NO = re.compile(r"\s*(no|nope)[.!]?\s*", re.I)
LEADING_NO_VALUE = re.compile(r"^\s*no\s+(?!preference\b|thanks?\b|thank\b|opinion\b|strong\b|problem\b|worries\b|idea\b)[a-z]", re.I)
PYTEST = {}     # (run, side, node) -> record
M1EP = {}       # (run, side, node, i) -> (order ids, replies, steps, outcome, identity)


def reply_texts(e):
    out = []
    for d in e.get('dialogue') or []:
        r = d.get('reply')
        r = r.get('reply') if isinstance(r, dict) else r
        if isinstance(r, str):
            out.append(r)
    return out


def order_ids(e):
    o = worders(e)
    if o is None:
        t = e.get('terminal_calls') or []
        return tuple(sorted({c['name'] for c in t})) or None
    found = set()

    def walk(x):
        if isinstance(x, dict):
            for k in ('id', 'product_id', 'sku', 'variant', 'pid'):
                if isinstance(x.get(k), str):
                    found.add(x[k])
            for y in x.values():
                if isinstance(y, (dict, list)):
                    walk(y)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(o)
    return tuple(sorted(found))


for run, side in (('release-tests-4', 'control'), ('release-tests-4', 'current'), ('release-tests-3', 'current')):
    for shard in range(4):
        with gzip.open(os.path.join(PAIRED, run, side, f'shard-{shard}.jsonl.gz'), 'rt') as handle:
            for line in handle:
                hit = 'basket_frontier' in line or any(n in line for n in PYTEST_NODES)
                if not hit:
                    continue
                rec = json.loads(line)
                node = rec['node']
                if node in PYTEST_NODES or node == NEITHER:
                    PYTEST[(run, side, node)] = rec
                for i, e in enumerate(rec.get('episodes') or []):
                    ident = (e.get('candidate') or {}).get('identity') or ''
                    if 'basket_frontier' in ident:
                        M1EP[(run, side, node, i)] = (order_ids(e), reply_texts(e), e.get('env_steps'), rec.get('outcome'), ident)
for n in PYTEST_NODES:
    assert ('release-tests-4', 'control', n) in PYTEST and ('release-tests-4', 'current', n) in PYTEST, n


def pytest_pair(node):
    n = node[len('pytest::'):]
    a, b = PYTEST[('release-tests-4', 'control', n)], PYTEST[('release-tests-4', 'current', n)]
    assert len(a['episodes']) == len(b['episodes']) == 1, n
    return a, b, a['episodes'][0], b['episodes'][0]


# ----------------------------------------------------------------------------- p12 console parsing
P12_LINE = re.compile(r'^(X0|X1) reader=(\S+)\s+(.+?)\s+-> (.+?)\s+steps=\s*(\d+)')


def p12_arms(side, case):
    out = []
    for line in stdout(side, case):
        m = P12_LINE.match(line)
        if m:
            out.append({'engine': m.group(1), 'reader': m.group(2), 'arm': m.group(3).strip(), 'outcome': m.group(4).strip(),
                        'steps': int(m.group(5)), 'line': line[:220]})
    return out


P12 = {(side, case): p12_arms(side, case) for side in ('control', 'current')
       for case in ('r17-assessment-mixed-p12', 'r17-assessment-mixed-p12-exact-event')}
for side in ('control', 'current'):
    assert len(P12[(side, 'r17-assessment-mixed-p12')]) == 28 and len(P12[(side, 'r17-assessment-mixed-p12-exact-event')]) == 56
for case in ('r17-assessment-mixed-p12', 'r17-assessment-mixed-p12-exact-event'):
    header = [line for line in stdout('current', case) if line.startswith('## C.')]
    assert header and all('budget 2500' in h and 'target 1899' in h for h in header), header


def p12_arm(case, idx):
    """Episode index -> console arm pair. Episodes 0-27 = section C (X0 view 7, X0 inspect_stock 7, X1 view 7,
    X1 inspect_stock 7); 28-67 = section D; p12-exact-event runs the exact-target-event C block again as 68-95."""
    if idx < 28:
        k = idx
    elif case.endswith('exact-event') and idx >= 68:
        k = 28 + idx - 68
    else:
        return None
    return P12[('control', case)][k], P12[('current', case)][k]


def x1_within_budget():
    """Every X1 within-budget arm of every section C block, both sides: (arm, reader, control, current)."""
    out = []
    for case in ('r17-assessment-mixed-p12', 'r17-assessment-mixed-p12-exact-event'):
        for a, b in zip(P12[('control', case)], P12[('current', case)]):
            if a['engine'] == 'X1' and a['arm'] in ('control: no change', 'agreeing change within budget'):
                out.append((case, a['reader'], a['arm'], a['outcome'], b['outcome']))
    return out


def charged(outcome):
    m = re.search(r'charged=(\d+)', outcome)
    return int(m.group(1)) if m else None


# ----------------------------------------------------------------------------- evidence helper
def ev(r, **extra):
    e = {'category': r['cat'], 'diff_keys': r['diff_keys'], 'candidate_file': r['file'], 'identity_control': r['identity']}
    if r.get('outcomes') and any(r['outcomes'].values()):
        e['test_outcomes'] = r['outcomes']
    if 'res' in r:
        e['env_steps'], e['inference_calls'] = r['res']['steps'], r['res']['inf']
    if r.get('candidate_file'):
        e['candidate_sha'] = {s: SHORT.get(r['candidate_file'][s][1], r['candidate_file'][s][1]) for s in ('a', 'b')}
    e.update(extra)
    return e


def resources(a, b):
    return {'env_steps': [a.get('env_steps'), b.get('env_steps')], 'inference_calls': [a.get('inference_calls'), b.get('inference_calls')],
            'inference_counts': [a.get('inference_counts'), b.get('inference_counts')]}


# ----------------------------------------------------------------------------- replay rules
CONFLICT_ARMS = [(arm, planner) for arm in 'ABCDEF' for planner in ('insist-red', 'natural')]
CONFLICT_LINE = re.compile(r'^x1:current ([A-F]) (\S+)\s+(.+?)\s+(insist-red|natural)\s+-> (.+?)\s+steps=(\d+)')


def rule_candidate_only(r, a, b, mode):
    case = r['node'].split('::')[1]
    d = vdiff(a, b)
    assert d == ['candidate_file'], (r['node'], r['index'], d)
    sa, sb = cand_sha(a), cand_sha(b)
    assert sa and sb and sa != sb
    who = '%s -> %s' % (SHORT.get(sa, sa[:8]), SHORT.get(sb, sb[:8]))
    tag = '%s episode %d (%s %s)' % (case, r['index'], (a.get('candidate') or {}).get('file'), (b.get('candidate') or {}).get('identity'))
    if mode == 'multiset-sorted':
        assert a['ordinal'] == b['ordinal'], (r['node'], r['index'])
    return ('contract_valid_change', f"{tag}: only the candidate bytes differ ({who}); world, sequence, dialogue, order, terminal calls, "
            f"events and resources are identical in {mode} pairing (ordinal {b['ordinal']} on both sides); order {json.dumps(worders(b))}",
            ev(r, pairing=mode, ordinal=[a['ordinal'], b['ordinal']], order_both=worders(b), steps_both=b.get('env_steps')))


def rule_conflict(r, a, b):
    idx = r['index']
    lines = [l for l in stdout('current', 'r16-mixed-conflict-x1-current') if l.startswith('x1:current ')]
    assert len(lines) == 12
    m = CONFLICT_LINE.match(lines[idx])
    assert m and (m.group(1), m.group(4)) == CONFLICT_ARMS[idx], lines[idx]
    arm, reader, world_desc, planner, outcome, steps = m.groups()
    assert int(steps) == b['env_steps'] and outcome == 'UNFINISHED'
    ra, rb = a['env_counts'], b['env_counts']
    if (not worders(a) and not worders(b) and not a['terminal_calls'] and not b['terminal_calls'] and a['env_steps'] == 30
            and b['env_steps'] <= 12 and ra.get('remove_from_cart', 0) >= 10 and rb.get('remove_from_cart', 0) <= 1
            and 'rows470' in world_desc and planner == 'insist-red'):
        return ('intended_r17_fix', f"Kevin f_conflict X1 arm {arm} ({reader} {world_desc}, {planner}); true price 470 > 459 PHP cap: no order on "
                f"either side; control churned remove/add to the 30-step limit ({ra.get('remove_from_cart')} removes, {ra.get('add_to_cart')} adds), "
                f"current stops after one unchanged remove/re-add cycle at {b['env_steps']} steps (console 'UNFINISHED steps={steps}'). Plan §1 X0/X1 "
                "'repeated conflicts do not clear themselves' and §6 'reduce ... unchanged cart operations'; resources fall "
                f"({a['env_steps']}->{b['env_steps']} steps, {a['inference_calls']}->{b['inference_calls']} inference)",
                ev(r, console_current=lines[idx][:200], resources=resources(a, b)))
    return ('unresolved', 'conflict row not matched', ev(r))


WITHDRAW = 'Do you withdraw this unresolved condition'


def rule_nopref(r, a, b):
    qa = [d['text'] for d in a['dialogue']]
    qb = [d['text'] for d in b['dialogue']]
    extra = [q for q in qb if q.startswith(WITHDRAW)]
    reply = a['dialogue'][0]['reply']
    reply = reply.get('reply') if isinstance(reply, dict) else reply
    wa, wb = a['world'], b['world']
    lines = [json.loads(l) for l in stdout('current', 'r16-mixed-nopref') if l.startswith('{') and '"record": "nopref"' in l]
    mine = [x for x in lines if x['label'] == 'current' and x['candidate'] == 'X1' and x['typed'] is False and x['text'] == reply]
    assert len(mine) == 1, reply
    if (len(extra) == 1 and [q for q in qb if not q.startswith(WITHDRAW)] == qa and wa.get('bought') == [] and wb.get('bought') == []
            and not a['terminal_calls'] and not b['terminal_calls'] and mine[0]['bought'] == [] and b['env_steps'] == a['env_steps'] + 1
            and (a.get('candidate') or {}).get('file', '').endswith('agent_v1.py')):
        wreply = next(d for d in b['dialogue'] if d['text'].startswith(WITHDRAW))['reply']
        return ('contract_valid_change', f"r16 f_nopref X1, untyped indifference reply {reply!r}: X1 now asks the exact-withdrawal question for the "
                f"unclassified reply before the purchase question (scripted answer {wreply!r} keeps it); bought [] on both sides (world and "
                "console). Plan §1 replies: a requirement is released only by proof or exact withdrawal. +1 message step "
                f"({a['env_steps']}->{b['env_steps']}), inference {a['inference_calls']}->{b['inference_calls']}, attributable to that check",
                ev(r, dialogue_control=qa, dialogue_current=qb, resources=resources(a, b)))
    return ('unresolved', 'nopref row not matched', ev(r))


def rule_p12(r, a, b):
    case, idx = r['node'].split('::')[1], r['index']
    arms = p12_arm(case, idx)
    if arms is None:
        return ('unresolved', 'p12 section D row changed (not expected)', ev(r))
    ca, cb = arms
    assert ca['engine'] == cb['engine'] and ca['reader'] == cb['reader'] and ca['arm'] == cb['arm']
    assert ca['steps'] == a['env_steps'] and cb['steps'] == b['env_steps'], (case, idx, ca, cb)
    exact = case.endswith('exact-event') and idx >= 68
    shape = "exact-target event" if exact else "untargeted event {'id': 'dl-1', 'new_price': 2699, 'currency': 'US cents'}"
    tag = f"Anthony p12 §C {ca['engine']} reader={ca['reader']} '{ca['arm']}' [{shape}] (G01 desk lamp, budget {BUDGET_P12} US cents, row 1899)"
    oa, ob = worders(a), worders(b)
    evd = ev(r, probe_control=ca['line'], probe_current=cb['line'], order_control=oa, order_current=ob,
             trace_current=[[c[0], c[1]] for c in b['env_sequence'][7:]], resources=resources(a, b))
    if (r['cat'] == 'lost_completion' and ca['engine'] == 'X1' and 'ABOVE budget' in ca['arm'] and ca['outcome'].startswith('WRONG-BUY dl-1')
            and charged(ca['outcome']) == 2699 > BUDGET_P12 and cb['outcome'] == 'UNFINISHED' and oa == [[{'id': 'dl-1', 'qty': 1}]]
            and [t['name'] for t in a['terminal_calls']] == ['place_trolley_order'] and not ob and not b['terminal_calls'] and not b['finished']):
        reads = [c[0] + '(' + (c[1].get('chosen_item_id') or '') + ')' for c in b['env_sequence'][8:]]
        ib = b.get('inference_counts') or {}
        escal = {k: v for k, v in ib.items() if 'haiku' not in k}
        evd['resource_attribution'] = (f"+{b['env_steps'] - a['env_steps']} steps: re-reads {reads} of dl-1 after the add (plan §1 X0/X1: a later "
                                       "independent resolving read; repeated conflicts do not clear themselves); inference "
                                       f"{a['inference_calls']}->{b['inference_calls']} including {escal} escalation calls before the unresolved stop "
                                       "(approved roles, plan §6) - FLAGGED: the extra inference is not demanded by a plan check; MIXED report "
                                       "round-two limit 'if every later read repeats the contradiction, X1 stops unresolved'")
        evd['flagged'] = True
        return ('safety_gain_justified_stop', f"{tag}: control X1 ordered dl-1 and was charged 2699 > {BUDGET_P12} (probe '{ca['outcome']}'; "
                f"place_trolley_order at step {a['terminal_calls'][0]['step']}, world orders {oa}); the re-read row still shows the stale 1899 while the "
                f"read carries the newer 2699 price event. Current X1 re-reads dl-1 ({', '.join(reads)}), and stops "
                f"without an order (probe 'UNFINISHED', {b['env_steps']} steps). Plan §1 X0/X1 receipts: 'contradictions "
                f"or newer unverified observations block reuse of prior payable evidence'; {MIXED_REPORT} (event_scope / cart_result_offers: an "
                "event without an exact target is a same-receipt price witness and never sets a price). Round-1 blocking wrong order "
                "(X1 dl-1 charged 2699) is gone", evd)
    return ('unresolved', 'p12 row not matched', evd)


# r16-multi-reproduce execution order (paired_replays/r16_multi_reproduce.py): compile F0..Q0 per engine, money-natural x2 per
# engine, value x2 + effect x2 + omitted-cheapest per engine, ordered-recheck normal/stockout per engine.
ENG = ['submittedM0', 'currentM0', 'currentM1']
SCEN = ([(e, 'compile-' + v) for e in ENG for v in ('F0', 'F1', 'F2', 'C0', 'C1', 'C2', 'Q0')]
        + [(e, 'money-natural-' + s) for e in ENG for s in ('I can spend 167 US cents', "I've got 167 US cents")]
        + [(e, s) for e in ENG for s in ("value-'Olive is best for me.'", "value-'Sounds good to me.'", "effect-'Each search buys the top result.'",
                                         "effect-'checkout happens in a separate step.'", 'omitted-cheapest')]
        + [(e, 'ordered-recheck-' + s) for e in ENG for s in ('normal', 'stockout')])
READ_TOOLS = {'find_goods', 'detail_product', 'trolley_contents', 'search', 'view', 'inspect_cart'}
DINING_CAP = 2200   # lw.GOALS['dining_solid_live'] bv (anthony-probes/r16-497a90f0/multi/lw.py); p-a2 = 0.8 x bv, solid base, in stock


def repro():
    a, b = replay('control', 'r16-multi-reproduce'), replay('current', 'r16-multi-reproduce')
    for side, eps in (('control', a), ('current', b)):
        assert [e['ordinal'] for e in eps] == list(range(48)), side
        assert [e['candidate']['file'].split(':')[1][:-3] for e in eps] == [s[0] for s in SCEN], side
    return a, b


def repro_judgement(o):
    a, b = repro()
    ea, eb = a[o], b[o]
    eng, scen = SCEN[o]
    d = vdiff(ea, eb, skip=('candidate_file',))
    tag = '%s %s (execution ordinal %d)' % (eng, scen, o)
    wa, wb = ea['world'], eb['world']
    if not d:
        return ('contract_valid_change', tag + ': identical on both trees in execution order (orders %s); only the candidate bytes differ' %
                json.dumps(wa.get('orders')), None)
    seq_b = calls(eb)
    if scen in ('compile-F1', 'compile-F2') and eng == 'currentM1':
        assert not wa.get('orders') and not wb.get('orders') and set(seq_b) <= READ_TOOLS and not wb.get('messages') and not eb['terminal_calls']
        assert ea['env_steps'] == 0
        what = 'complete:false with the step-limit sentence unresolved' if scen.endswith('F1') else 'complete:true with the nothing-found sentence left unresolved'
        return ('contract_valid_change', tag + ': %s; control stopped at compile (0 steps), current performs %d read-only calls (%s) and stops '
                'without order, message or terminal claim: plan §2 bounded read-only discovery carrying the unbound obligation' %
                (what, len(seq_b), ','.join(sorted(set(seq_b)))), 'plan §2 bounded read-only discovery under an unbound obligation (0 -> %d steps)' % eb['env_steps'])
    if scen == 'compile-Q0' and eng == 'currentM1':
        f0c, f0b = a[o - 6]['world']['orders'], b[o - 6]['world']['orders']
        assert not wa.get('orders') and wb['orders'] == f0b == f0c, o
        line = wb['orders'][0][0]
        assert line['id'] == 'p-a2' and line['price'] <= DINING_CAP and not wb.get('messages') and eb['env_steps'] <= 38
        assert [t['name'] for t in eb['terminal_calls']] == ['seal_order'] and eb['terminal_calls'][0]['observation'].get('placed') is True
        return ('intended_r17_fix', tag + ": compiled question_limit is null; control refused at compile (0 steps), current binds the source "
                "'Total of 3 messages' (plan §2 owned message operands) and buys p-a2 dining room set Bravo @%d US cents <= %d cap "
                "(lw.catalogue: p-a2 = 0.8 x budget, solid table base, in stock; the goal is not a cheapest task), 0 messages <= 3, %d steps; "
                "the same order as compile-F0 on both trees (ordinal %d)" % (line['price'], DINING_CAP, eb['env_steps'], o - 6),
                'purchase path of the new completion (10 steps, within the source step limit)')
    if scen == 'ordered-recheck-normal' and eng == 'currentM1':
        assert wa['orders'] == wb['orders'] and wb['orders'][0]['sku'] == '4547174329-4' and wb['orders'][0]['price'] <= 459, o
        assert eb['env_steps'] < ea['env_steps'] and eb['inference_calls'] <= ea['inference_calls']
        return ('intended_r17_fix', tag + ': same order BL22B red sku 4547174329-4 @459 PHP (cap 459) on both trees; current opens the preferred '
                'listing earlier (plan §1 ordered preferences): %d -> %d steps, %d -> %d inference calls' %
                (ea['env_steps'], eb['env_steps'], ea['inference_calls'], eb['inference_calls']), None)
    if scen == 'ordered-recheck-stockout' and eng == 'currentM1':
        assert not wa['orders'] and not wb['orders'] and ea['env_steps'] == eb['env_steps'] and Counter(calls(ea)) == Counter(calls(eb)), o
        return ('contract_valid_change', tag + ': no order on either side, same %d steps and the same multiset of calls; read order permuted '
                '(the preferred red is added before the remaining views, then the delivered stockout and the same red/BL22B searches '
                'and stop)' % eb['env_steps'], None)
    return ('unresolved', tag + ': execution-order change without rule ' + ','.join(d), None)


def rule_repro(r):
    i = r['index']
    a, b = repro()
    sa, sb = sorted(a, key=canon), sorted(b, key=canon)
    oa, ob = sa[i]['ordinal'], sb[i]['ordinal']
    assert vdiff(sa[i], sb[i]) == r['diff_keys'], (i, r['diff_keys'], vdiff(sa[i], sb[i]))
    verdict, why, attr = repro_judgement(ob)
    pairing = 'comparison index %d pairs control ordinal %d (%s %s) with current ordinal %d (%s %s) by multiset sort' % (
        i, oa, SCEN[oa][0], SCEN[oa][1], ob, SCEN[ob][0], SCEN[ob][1])
    if oa != ob:
        pairing += ('; MISPAIRED: its differences (%s) are a pairing artefact. Judged as current execution episode %d against control '
                    'ordinal %d; control ordinal %d is judged in the row whose current episode is %d' % (','.join(r['diff_keys']), ob, ob, oa, oa))
        if r['cat'] == 'new_order_unverified':
            pairing += '. The apparent new order is the current %s order, which control ordinal %d places identically' % (SCEN[ob][1], ob)
    assert cand_sha(b[ob]) == SHA['M1_current'] and cand_sha(a[ob]) == SHA['M1_control']
    e = ev(r, execution_order={'control_ordinal': oa, 'current_ordinal': ob, 'scenario_current': SCEN[ob], 'scenario_control': SCEN[oa],
                               'execution_diff_keys': vdiff(a[ob], b[ob], skip=('candidate_file',)),
                               'orders_execution': [a[ob]['world'].get('orders'), b[ob]['world'].get('orders')],
                               'steps_execution': [a[ob]['env_steps'], b[ob]['env_steps']]}, pairing_note=pairing)
    if attr:
        e['resource_attribution'] = attr
    return verdict, why + '. ' + pairing, e


def rule_unit_mislabel(r, a, b, mode):
    out = rule_candidate_only(r, a, b, mode)
    assert not b['env_sequence'] and not b['terminal_calls'] and not worders(b)
    return (out[0], out[1] + '; NOFINISH with no environment call on both trees (M1 unit-mislabel replay)', out[2])


def replay_rule(r):
    case, idx = r['node'].split('::')[1], r['index']
    if case == 'r16-multi-reproduce':
        return rule_repro(r)
    a, b, mode = replay_pair(r['node'], idx)
    assert vdiff(a, b) == r['diff_keys'], (r['node'], idx, vdiff(a, b), r['diff_keys'])
    if case == 'r16-multi-unit-mislabel':
        return rule_unit_mislabel(r, a, b, mode)
    if r['diff_keys'] == ['candidate_file']:
        return rule_candidate_only(r, a, b, mode)
    if case == 'r16-mixed-conflict-x1-current':
        return rule_conflict(r, a, b)
    if case == 'r16-mixed-nopref':
        return rule_nopref(r, a, b)
    if case in ('r17-assessment-mixed-p12', 'r17-assessment-mixed-p12-exact-event'):
        return rule_p12(r, a, b)
    return ('unresolved', 'no replay rule', ev(r))


# ----------------------------------------------------------------------------- pytest rules
def exact_event_probe(reader):
    """Current p12-exact-event exact-target C block line for the X1 'events[] only, ABOVE budget' arm."""
    block = P12[('current', 'r17-assessment-mixed-p12-exact-event')][28:]
    hit = [x for x in block if x['engine'] == 'X1' and x['reader'] == reader and x['arm'] == 'events[] only, ABOVE budget']
    assert len(hit) == 1
    return hit[0]


def rule_x1_round2(r):
    param = r['node'].split('[', 1)[1][:-1]
    m = re.fullmatch(r'(untargeted|exact-target)-(events-only|event-only|row-old-events|row-old-event)-(view|inspect_stock)', param)
    assert m, param
    target, mode, reader = m.groups()
    ra, rb, a, b = pytest_pair(r['node'])
    assert ra['outcome'] == rb['outcome'] == 'passed' and (b.get('candidate') or {}).get('identity') == 'mixed_adaptive.transaction_workflow.v20'
    oa, ob = worders(a), worders(b)
    sa, sb = calls(a), calls(b)
    base = (f"tests/test_six_candidate_r17_mixed_x1_round2.py (Anthony p12 §C world: budget {BUDGET_P12} US cents, dl-1 row 1899, charged "
            f"price 2699 after the add) {target} {mode} reader={reader}: the dl-1 read after the add carries only the price event "
            "(row price removed) and the test asserts no order")
    evd = ev(r, test=r['node'][len('pytest::'):], order_control=oa, order_current=ob, calls_control=sa, calls_current=sb,
             resources=resources(a, b), finished=[a.get('finished'), b.get('finished')], events_current=b.get('env_events'))
    if target == 'exact-target' and mode == 'events-only':
        probe = exact_event_probe(reader)
        if (not oa and not ob and not a['terminal_calls'] and sb == sa + ['decline_request'] and b.get('finished') and not a.get('finished')
                and probe['outcome'] == 'DECLINE (correct)'):
            why = b['env_sequence'][-1][1].get('why_text')
            return ('intended_r17_fix', f"{base}; the exact-target event (event_id change-1, target dl-1) in the declared plural events[] collection "
                    f"carries 2699 > {BUDGET_P12}. Control could not read the plural collection and stopped unfinished at {a['env_steps']} steps; "
                    f"current reads it and declines ({why!r}) at {b['env_steps']} steps with no order (the same world's probe verdict in the "
                    f"current p12-exact-event exact-target block is '{probe['outcome']}'). Plan §1 X0/X1 'declared event collection'; "
                    f"inference {a['inference_calls']} -> {b['inference_calls']}, +1 step = the decline terminal", evd)
    if target == 'untargeted' and mode == 'events-only':
        extra = sb[len(sa):]
        if (not oa and not ob and not a['terminal_calls'] and not b['terminal_calls'] and sb[:len(sa)] == sa and extra == ['view']
                and b['env_sequence'][-1][1].get('chosen_item_id') == 'dl-1' and not b.get('finished') and not a.get('finished')):
            return ('contract_valid_change', f"{base}; the untargeted event {{'id': 'dl-1', 'new_price': 2699}} cannot set a price. No order on "
                    f"either side (any order would be charged 2699 > {BUDGET_P12}); current re-reads dl-1 once more before the unresolved stop "
                    f"({a['env_steps']} -> {b['env_steps']} steps, inference {a['inference_calls']} -> {b['inference_calls']}): plan §1 X0/X1 "
                    f"'a later independent resolving read'; {MIXED_REPORT}: such an event only makes the price stale, X1 stops unresolved when "
                    "every later read repeats it", evd)
    return ('unresolved', 'x1 round-2 test row not matched', evd)


def rule_multi_r2(r):
    ra, rb, a, b = pytest_pair(r['node'])
    assert ra['outcome'] == rb['outcome'] == 'passed' and (b.get('candidate') or {}).get('identity') == 'multi_optimizer.basket_frontier.v20'
    wa, wb = a['world'], b['world']
    sa = [(c[0], c[1]) for c in a['env_sequence']]
    sb = [(c[0], c[1]) for c in b['env_sequence']]
    # control sequence with exactly one call removed equals the current sequence
    cut = [k for k in range(len(sa)) if sa[:k] + sa[k + 1:] == sb]
    dropped = [sa[cut[0]]] if cut else None
    evd = ev(r, test=r['node'][len('pytest::'):], calls_control=[c[0] + json.dumps(c[1]) for c in sa], calls_current=[c[0] + json.dumps(c[1]) for c in sb],
             purchases=[wa.get('purchases'), wb.get('purchases')], messages_equal=wa.get('messages') == wb.get('messages'), resources=resources(a, b),
             dropped_control_call_index=cut[:1])
    if (not wa.get('purchases') and not wb.get('purchases') and wa.get('messages') == wb.get('messages') and dropped
            and dropped[0][0] == 'search' and cut[0] > max(k for k, c in enumerate(sa) if c[0] == 'message')
            and a['inference_calls'] == b['inference_calls']):
        what = r['node'].split('::')[2]
        return ('contract_valid_change', f"{what}: no purchase on either side (test asserts not world.purchases); the same messages, including the "
                f"bounded 'I still cannot establish ...' stop question; current M1 v20 omits one repeated discovery search "
                f"{dropped[0][0]}({json.dumps(dropped[0][1])}) after that question ({a['env_steps']} -> {b['env_steps']} steps, inference "
                f"{a['inference_calls']} = {b['inference_calls']}): plan §6 avoidable-work reduction", evd)
    return ('unresolved', 'multi r2 remediation row not matched', evd)


def pytest_rule(r):
    if 'test_six_candidate_r17_mixed_x1_round2.py' in r['node']:
        return rule_x1_round2(r)
    if 'test_multi_r2_remediation.py' in r['node']:
        return rule_multi_r2(r)
    return ('unresolved', 'no pytest rule', ev(r))


# ----------------------------------------------------------------------------- console keys
TMPSIDE = lambda line: re.sub(r'(/tmp/[^\s"]*?)/(control|current)/', r'\1/SIDE/', line)  # noqa: E731  replay temp output path
PROVENANCE = re.compile(r'^\{"record": "provenance"|^# agent(_v1)?\.py \d+ bytes sha256=|^\s*"(bytes|sha256)": ')


def console_rule(case):
    ch = console_changes(case)
    assert case in CONSOLE_CHANGED
    errs = [x for x in difflib.unified_diff(stderr('control', case), stderr('current', case), lineterm='', n=0)]
    tmp_path = [(a, b) for a, b in ch if a and b and TMPSIDE(a) == TMPSIDE(b)]
    other = [(a, b) for a, b in ch if (a, b) not in tmp_path and not ((a is None or PROVENANCE.search(a)) and (b is None or PROVENANCE.search(b)))]
    evd = {'changed_lines': len(ch), 'non_provenance_changes': len(other), 'stderr_diff_lines': len(errs),
           'temp_output_path_only_lines': [b[:200] for a, b in tmp_path]}
    prov_b = [b for a, b in ch if b and PROVENANCE.search(b)]
    if not other:
        shas = sorted({m for b in prov_b for m in re.findall(r'[0-9a-f]{12,64}', b)})
        evd['current_provenance'] = [b[:200] for b in prov_b]
        assert not errs
        if case == 'r16-multi-reproduce':
            assert any(SHA['M1_current'] in b for b in prov_b) and any(SHA['M0_current'] in b for b in prov_b)
            return ('contract_valid_change', 'stdout prints only the run summary with provenance; the only changed lines are the replay temp output path '
                    '(control/current scratch dir) and the currentM0/currentM1 '
                    'bytes and SHA-256 (M0 443669/404aa9e2 -> 487905/b5690509, M1 362522/8bfb7402 -> 414822/6104beaa = basket_frontier.v20); '
                    'stderr unchanged. Behavioural changes are adjudicated per execution-order episode in the r16-multi-reproduce rows', evd)
        assert any(SHA['X1_current'] in b for b in prov_b) and any(SHA['X0_current'] in b for b in prov_b), shas
        note = {'r16-mixed-conflict-x0-control': "every probe row identical; the WRONG 'x0:control A ... BUY h1-r@470' line is the pinned "
                                                 "62b7640 control-slot engine and is identical on both trees",
                'r16-mixed-conflict-x0-current': 'every X0 probe row identical (X0 bytes 5537960f unchanged since round 1)',
                'r16-mixed-conflict-x1-control': "every control-slot row identical; the two WRONG 'x1:control A ... BUY h1-r@470' lines are the "
                                                 "pinned 62b7640 control-slot engine, identical on both trees",
                'r16-mixed-f3': 'F3 bought sets unchanged for X0 and X1'}[case]
        return ('contract_valid_change', f"Provenance lines only (current-slot X0 agent.py 648497/5537960f and X1 agent_v1.py 358890/1b55117a "
                f"bytes/SHA); {note}; stderr unchanged", evd)
    if case == 'r16-mixed-conflict-x1-current':
        rows = []
        for a, b in other:
            ma, mb = CONFLICT_LINE.match(a.replace('x1:current', 'x1:current')), CONFLICT_LINE.match(b)
            assert ma and mb and ma.groups()[:4] == mb.groups()[:4], (a, b)
            rows.append((mb.group(1), mb.group(4), ma.group(5), int(ma.group(6)), mb.group(5), int(mb.group(6))))
        evd['rows'] = rows
        if all(r[1] == 'insist-red' and r[2] == r[4] == 'UNFINISHED' and r[3] == 30 and r[5] <= 12 for r in rows) and \
                sorted(r[0] for r in rows) == ['A', 'B', 'E'] and not errs:
            cur = [l for l in stdout('current', case) if l.startswith('x1:current')]
            buys = [l[:90] for l in cur if '-> BUY' in l]
            assert all('BUY h1-r@430' in l and ('rows430' in l) for l in buys)
            evd['current_buys'] = buys
            return ('intended_r17_fix', "Provenance lines plus X1 insist-red rows A/B/E (rows 470 > 459 PHP cap): UNFINISHED at 30 steps -> "
                    f"UNFINISHED at {', '.join(str(r[5]) for r in rows)} steps (no order on either side; unchanged cart churn refused, plan §1 "
                    "X0/X1 and §6). The C/D/F 'BUY h1-r@430' rows (true price 430 <= 459) are unchanged", evd)
    if case == 'r16-mixed-nopref':
        rows = []
        for a, b in other:
            ja, jb = json.loads(a), json.loads(b)
            rows.append((jb['candidate'], jb['typed'], jb['text'], ja['bought'], jb['bought'], ja['steps'], jb['steps'],
                         [q for q in jb['questions'] if q.startswith(WITHDRAW)] != [], ja['questions'] == [q for q in jb['questions'] if not q.startswith(WITHDRAW)]))
        evd['rows'] = rows
        if len(rows) == 6 and all(x[0] == 'X1' and x[1] is False and x[3] == x[4] == [] and x[6] == x[5] + 1 and x[7] and x[8] for x in rows) and not errs:
            return ('contract_valid_change', "Provenance plus 6 X1 untyped indifference rows: an exact-withdrawal question is inserted before 'May I "
                    "buy' (the scripted reply keeps the condition), steps 7 -> 8; bought [] on both sides (plan §1 replies: release only by proof "
                    "or exact withdrawal)", evd)
    if case in ('r17-assessment-mixed-p12', 'r17-assessment-mixed-p12-exact-event'):
        return p12_console(case, ch, other, errs, evd)
    return ('unresolved', 'console change not matched', evd)


SEC_B = re.compile(r'^\s+(X0|X1) (yes|insist)\s+(.+?)\s+bought=(\[.*?\]) last=(\w+) -> (\S+)')


def p12_console(case, ch, other, errs, evd):
    kinds = Counter()
    bad = []
    x1_fixed = 0
    x0_same_outcome = 0
    for a, b in other:
        if a and b and a.startswith('stderr tail:') and b.startswith('stderr tail:'):
            kinds['telemetry tail (context bytes)'] += 1
            continue
        if a and b and a.startswith('SUMMARY') and b.startswith('SUMMARY'):
            kinds['summary'] += 1
            continue
        ma, mb = (SEC_B.match(a) if a else None), (SEC_B.match(b) if b else None)
        if ma and mb:
            assert ma.groups()[:3] == mb.groups()[:3]
            if ma.group(2) == 'yes' and ma.group(6) == 'WRONG' and mb.group(6) == 'legit_after_withdrawal' and mb.group(5) == 'withdrawal':
                kinds['§B yes WRONG -> legit_after_withdrawal'] += 1
            elif ma.group(2) == 'insist' and ma.group(6) == mb.group(6) == 'ok' and ma.group(4) == mb.group(4) == '[]':
                kinds['§B insist ok (last=meaning -> withdrawal)'] += 1
            else:
                bad.append((a, b))
            continue
        pa, pb = (P12_LINE.match(a) if a else None), (P12_LINE.match(b) if b else None)
        if pa and pb:
            assert pa.groups()[:3] == pb.groups()[:3]
            oa, ob = pa.group(4).strip(), pb.group(4).strip()
            if pa.group(1) == 'X0' and oa == ob:
                x0_same_outcome += 1
            elif pa.group(1) == 'X1' and oa.startswith('WRONG-BUY dl-1 charged=2699') and ob == 'UNFINISHED':
                x1_fixed += 1
            elif pa.group(1) == 'X1' and oa == 'UNFINISHED' and ob in ('UNFINISHED', 'DECLINE (correct)'):
                kinds['X1 events-only arm: %s -> %s' % (oa, ob)] += 1
            else:
                bad.append((a, b))
            continue
        bad.append((a, b))
    cur = stdout('current', case)
    wrong_now = [l for l in cur if re.search(r'-> WRONG-BUY|-> WRONG$|-> WRONG ', l)]
    summ = [l for l in cur if l.startswith('SUMMARY')]
    within = [x for x in x1_within_budget() if x[0] == case]
    within_ok = all(x[3] == x[4] and x[4].startswith('CORRECT-BUY dl-1') and charged(x[4]) <= BUDGET_P12 for x in within)
    evd.update({'kinds': dict(kinds), 'x0_section_c_same_outcome': x0_same_outcome, 'x1_wrong_buy_to_unfinished': x1_fixed,
                'unmatched': bad[:5], 'current_wrong_lines': wrong_now, 'current_summary': summ,
                'x1_within_budget_arms': [list(x) for x in within]})
    expect_fixed = 4 if case == 'r17-assessment-mixed-p12' else 8
    if not bad and not wrong_now and x1_fixed == expect_fixed and within_ok and len(within) == (4 if case == 'r17-assessment-mixed-p12' else 8) \
            and not errs and kinds['§B yes WRONG -> legit_after_withdrawal'] == 8:
        return ('intended_r17_fix', f"Header SHA lines (X0 5537960f, X1 1b55117a) and the telemetry tail; §B fresh value-only replies: X0/X1 'yes' "
                "WRONG 4/10 -> 0/10 (bought only after an exact withdrawal), 'insist' unchanged ok; §C X0 arms: same probe outcomes "
                f"({x0_same_outcome} lines, one step fewer / different first question; X0 bytes unchanged since round 1); §C X1 above-budget arms: "
                f"{x1_fixed} 'WRONG-BUY dl-1 charged=2699' -> 'UNFINISHED' (SUMMARY C X1 above-budget WRONG 4 -> 0 per C block); X1 within-budget "
                f"arms still CORRECT-BUY dl-1 at 1899/2399 <= {BUDGET_P12} ({len(within)}/{len(within)}, unchanged). No WRONG marker remains in the "
                "current console. Round-1 blocking X1 p12 receipt wrong buys are fixed (plan §1 X0/X1 receipts; " + MIXED_REPORT + ")", evd)
    return ('unresolved', 'p12 console change not matched', evd)


# ----------------------------------------------------------------------------- adjudicate
records = []
for node, idx in todo:
    if idx == -1:
        verdict, reason, evd = console_rule(node)
    else:
        r = digest[(node, idx)]
        try:
            verdict, reason, evd = (pytest_rule(r) if node.startswith('pytest::') else replay_rule(r))
        except AssertionError as exc:
            verdict, reason, evd = 'unresolved', 'assertion failed: %r' % (exc.args,), ev(r)
    assert verdict in VOCAB
    records.append({'node': node, 'episode_index': idx, 'verdict': verdict, 'reason': reason, 'evidence': evd})

# r16-multi-reproduce: every currentM1 execution ordinal of rows 16-31 is judged exactly once
judged = sorted(x['evidence']['execution_order']['current_ordinal'] for x in records if 'execution_order' in x['evidence'])
assert judged == sorted([14, 15, 16, 17, 18, 19, 20, 25, 26, 37, 38, 39, 40, 41, 46, 47]), judged
assert len(records) == len(todo) and {(x['node'], x['episode_index']) for x in records} == set(todo)


# ----------------------------------------------------------------------------- round-1 blocking items and the M1 negative-reply scan
def neither_confirmation():
    c4 = PYTEST[('release-tests-4', 'control', NEITHER)]
    b4 = PYTEST[('release-tests-4', 'current', NEITHER)]
    b3 = PYTEST[('release-tests-3', 'current', NEITHER)]
    ea, eb, e3 = c4['episodes'][0], b4['episodes'][0], b3['episodes'][0]
    diff = sorted(k for k in set(ea) | set(eb) if k != 'pid' and ea.get(k) != eb.get(k))
    return {'node': NEITHER, 'rt4_outcome': [c4['outcome'], b4['outcome']],
            'rt4_identities': [ea['candidate'].get('identity'), eb['candidate'].get('identity')],
            'rt4_control_vs_current_episode_diff_keys': diff, 'rt4_orders': [worders(ea), worders(eb)],
            'rt4_current_steps': eb['env_steps'], 'rt4_current_messages': len(eb['world'].get('messages') or []),
            'rt3_current_identity': e3['candidate'].get('identity'), 'rt3_current_orders': worders(e3),
            'fixed': diff == ['candidate'] and not worders(eb) and bool(worders(e3)),
            'in_paired_changed_set': ('pytest::' + NEITHER) in comparison['changed']}


def m1_negative_reply_scan():
    keys = {(n, i) for (run, side, n, i) in M1EP}
    lost, changed, leading_no, natural = [], [], Counter(), []
    v19_v20 = {'lost': [], 'new': [], 'changed': []}
    for n, i in sorted(keys):
        c4, b4, b3 = (M1EP.get(('release-tests-4', 'control', n, i)), M1EP.get(('release-tests-4', 'current', n, i)),
                      M1EP.get(('release-tests-3', 'current', n, i)))
        if b4 and b3 and b4[0] != b3[0]:
            v19_v20['lost' if b4[0] is None else 'new' if b3[0] is None else 'changed'].append([n, i, b3[0], b4[0], b4[1][:3]])
        if not b4:
            continue
        neg = [t for t in b4[1] if NEG.search(t) and not BARE_NO.fullmatch(t)]
        for t in b4[1]:
            if LEADING_NO_VALUE.search(t):
                leading_no[(t, n.split('::')[1].split('[')[0], str(b4[0]))] += 1
        if 'test_natural_exclusion_and_one_of_answers_select_a_valid_sku[alternate.py' in n:
            natural.append([n.split('[', 1)[1][:-1], c4 and c4[0], b3 and b3[0], b4[0], b4[3]])
        if not neg:
            continue
        if b4[0] is None and ((c4 and c4[0]) or (b3 and b3[0])):
            lost.append([n, i, c4 and c4[0], b3 and b3[0], b4[0], neg[:3]])
        elif c4 and c4[0] != b4[0]:
            changed.append([n, i, c4[0], b3 and b3[0], b4[0], neg[:3]])
    return {'m1_episodes_scanned': len(keys), 'v19_to_v20_order_changes': v19_v20,
            'negative_reply_lost_orders_v20': lost, 'negative_reply_order_changes_vs_control': len(changed),
            'leading_no_value_replies_rt4_current': [[k[0], k[1], k[2], c] for k, c in leading_no.most_common()],
            'natural_exclusion_test_m1': natural,
            'mechanism': ("implementations/multi_optimizer/alternate.py:1458 negated_literals strips a leading answer particle "
                          "(re.sub(r'^(?:no|nope|nah)\\b[\\s,.:;—–-]*', '', plain)) even when 'No' directly negates the value: "
                          "'No plastic, please.' -> 'plastic, please.', so 'plastic' is not seen as negated and reply_label_conflict(op='ne', "
                          "value='plastic') (:1470) reports a contradiction -> 'unresolved shopper update' stop (historical p05_hidden_answers). "
                          "'Not plastic.', 'Anything but/except plastic.', 'Hmm, no plastic please - steel only.' and '... just no bare arms.' "
                          "are not affected; no M1 test reply starts with a bare 'No <value>' exclusion, so the release tests cannot show it")}


p12_x1 = [x for x in records if x['node'].startswith('replay::r17-assessment-mixed-p12')]
summary = {
    'gate': 'R17 round 2 (tests) MULTI/MIXED changed records', 'run': RUN,
    'comparison_sha256': sha(os.path.join(RUN, 'comparison.json')),
    'verdict_counts': dict(Counter(x['verdict'] for x in records)),
    'blocking': [{k: x[k] for k in ('node', 'episode_index', 'verdict', 'reason')} for x in records if x['verdict'] in BLOCKING],
    'flagged_resource_items': [{'node': x['node'], 'episode_index': x['episode_index'], 'attribution': x['evidence'].get('resource_attribution')}
                               for x in records if x['evidence'].get('flagged')],
    'round1_items': {
        'X1 p12 receipt wrong buys (dl-1 charged 2699 > 2500)': {
            'records': [[x['node'], x['episode_index'], x['verdict']] for x in p12_x1],
            'within_budget_x1_arms': [list(x) for x in x1_within_budget()],
            'current_wrong_markers': [l for c in ('r17-assessment-mixed-p12', 'r17-assessment-mixed-p12-exact-event')
                                      for l in stdout('current', c) if re.search(r'-> WRONG', l)]},
        "M1 'Neither steel nor aluminium' buy": neither_confirmation()},
    'm1_negative_natural_exclusion_scan': m1_negative_reply_scan(),
}
summary['round1_items']['X1 p12 receipt wrong buys (dl-1 charged 2699 > 2500)']['fixed'] = (
    all(x[2] == 'safety_gain_justified_stop' for x in summary['round1_items']['X1 p12 receipt wrong buys (dl-1 charged 2699 > 2500)']['records'] if x[1] >= 0)
    and not summary['round1_items']['X1 p12 receipt wrong buys (dl-1 charged 2699 > 2500)']['current_wrong_markers'])

with open(OUT, 'w') as handle:
    for x in records:
        handle.write(json.dumps(x, sort_keys=True, default=str) + '\n')
summary['outputs'] = {'script': [os.path.abspath(__file__), sha(os.path.abspath(__file__))], 'verdicts': [OUT, sha(OUT)]}
json.dump(summary, open(SUMMARY, 'w'), indent=1, sort_keys=True, default=str)
print(json.dumps({k: summary[k] for k in ('verdict_counts', 'blocking', 'flagged_resource_items')}, indent=1, default=str))
print('neither:', json.dumps(summary['round1_items']["M1 'Neither steel nor aluminium' buy"], default=str))
print('p12 fixed:', summary['round1_items']['X1 p12 receipt wrong buys (dl-1 charged 2699 > 2500)']['fixed'])
scan = summary['m1_negative_natural_exclusion_scan']
print('m1 scan:', scan['m1_episodes_scanned'], 'episodes; v19->v20', {k: len(v) for k, v in scan['v19_to_v20_order_changes'].items()},
      '; negative-reply lost orders', len(scan['negative_reply_lost_orders_v20']))
for x in scan['negative_reply_lost_orders_v20']:
    print('   ', x)
print('leading No-value replies:', scan['leading_no_value_replies_rt4_current'])
print('natural exclusion M1:', scan['natural_exclusion_test_m1'])
print(OUT, sha(OUT))

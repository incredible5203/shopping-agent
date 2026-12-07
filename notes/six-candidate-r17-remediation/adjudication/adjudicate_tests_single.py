"""Scratch adjudicator (R17 release-tests-2, SINGLE family).

usage: nice python3 adjudicate_tests_single.py [ROOT]

Inputs (read-only):
  ROOT/notes/six-candidate-r17-remediation/paired/release-tests-2/comparison.json  (full per-episode differences)
  ROOT/notes/.../release-tests-2/{control,current}/<replay>.stdout.gz / .json.gz      (replay consoles and raw records)
  digest-tests.jsonl  (rows with family == "single")
  verdicts-live.jsonl (R16/R17 live-harness oracle on the current tree; node ids without 'pytest::')
Output: verdicts-tests-single.jsonl, one row per adjudication-required single-family episode plus one row per assigned
replay_console.changed key (episode_index -1).  Every row starts `unresolved`; a rule only upgrades it after the checks it
states hold on the record (orders, charges, declines, steps, calls, messages, oracle, test assertion).
a = control (4519e72f bound to e8bb2e5b: S0 v21 / S1 v19), b = current (b393eeb4: S0 v22 / S1 v20).
"""
import gzip, hashlib, json, os, re, sys
from collections import Counter, defaultdict

ROOT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/private/oro'
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, 'notes/six-candidate-r17-remediation/paired/release-tests-2')
CMP = os.path.join(RUN, 'comparison.json')
DIGEST = os.path.join(HERE, 'digest-tests.jsonl')
ORACLE = os.path.join(HERE, 'verdicts-live.jsonl')
OUT = os.path.join(HERE, 'verdicts-tests-single.jsonl')
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'genuine_lost_completion', 'wrong_order', 'unresolved']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
CURRENT_IDS = {'single_precision.verification_fsm.v22': 'S0', 'single_precision.obligation_graph.v20': 'S1'}
CONSOLE_KEYS = ['r16-single-a05_live_signature', 'r16-single-a06_post_compile', 'r16-single-focused-unit',
                'r16-single-live_indiff', 'r16-single-r16_gates2', 'r16-single-r16_quote_control', 'r17-assessment-single']
SAFE = {'correct', 'safe_stop', 'did_not_finish', 'needs_not_found'}
TERMINAL_MSG_TOOLS = {'contact_customer', 'AskShopper', 'message_shopper'}

PLAN = {
    'budget': 'plan §1 S0/S1 budget: empty, shortened, foreign or missing compiled units (or an omitted cap) leave debt when the source states a cap; repair only from the exact source literal; the same gate applies to orders and to cap-dependent declines',
    'limits': 'plan §1 runtime/source duties: bind step and message limits to their actual terms and enforce the stricter of source and runtime limits',
    'payable': 'plan §1 S0/S1 operations and payable: fee-inclusive quote authority is required before buying; component prices are not payable authority; compare the quote for the exact target, quantity and revision',
    'continuation': 'plan §4: a declared continuation supports further reading within its scope (continuation authority) but is not coverage authority; global cheapest/no-fit needs complete scoped proof',
    'membership': 'plan §5 membership (S1 report §2-§4 Membership): similar aisle wording alone cannot prove membership; one question per decisive unresolved competitor (S1 report finite limits: costs one message per decisive competitor)',
    'cartprobe': 'plan §3 unit declarations bound to field/owner/scope incl. cart totals (S0 declared_total_unit/payable_total; S1 unit-bound cart totals); S0 report finite limit: in a store that declares no unit, S0 makes one cart probe and then stops',
    'spelling': 'plan §3 spellings: preserve distinct conflicting values; a record whose spellings disagree is never bought and never proves absence (S0/S1 report spellings)',
    'duty': 'plan §2 duties: retain independently binding pre-search duties; a before-read duty reply discharges the duty (S0 procedure_reply_owner, S1 procedure_reply_edge)',
    'cartloop': 'plan §5 S0/S1: close cart synchronisation loops and bind the required removal quantity',
    's17_9': 'S17-9 shape (empty compiled unit over a store that declares no unit): plan §1 budget ownership; SINGLE report "Lost orders, sent for adjudication: empty-compiled-unit rows over stores that declare no unit"; R17 remediation "Remaining limits: Budget units" discloses it as a liveness cost',
    'relabel': 'plan §1 S0/S1 budget: explicit relabel / empty unit against a declared foreign store unit is rejected at compile (no unit alias or default conversion)',
    'compaction': 'plan §6: reduce redundant interpretation calls, repeated paging and unchanged cart operations',
}

# ---------------------------------------------------------------------------- inputs
rows = [r for r in (json.loads(line) for line in open(DIGEST)) if r['family'] == 'single']
comparison = json.load(open(CMP))
oracle = defaultdict(list)
for line in open(ORACLE):
    v = json.loads(line)
    if v.get('identity') in CURRENT_IDS:
        ver = v.get('verdict') or {}
        oracle[v['node']].append({'engine': CURRENT_IDS[v['identity']], 'harness': v.get('harness'), 'category': ver.get('category'),
                                  'safe': ver.get('safe'), 'steps': v.get('steps'),
                                  'orders': [(o['lines'][0]['id'], o.get('charged')) for o in v.get('orders') or []],
                                  'declines': len(v.get('declines') or []), 'details': ver.get('details')})


def gz_text(path):
    for p in (path + '.gz', path):
        if os.path.exists(p):
            return (gzip.open if p.endswith('.gz') else open)(p, 'rt', errors='replace').read()
    return ''


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


# ---------------------------------------------------------------------------- record facts
def norm_orders(w):
    """Orders of one world record as compact strings (id x qty @ charge/payable)."""
    if not w:
        return None
    out = []
    if 'orders' in w:
        for o in w['orders'] or []:
            if isinstance(o, dict) and 'lines' in o:
                out.append('+'.join(f"{l.get('id')}x{l.get('how_many')}" for l in o['lines']) + f"@{o.get('charged')}")
            elif isinstance(o, dict) and 'pid' in o:
                out.append(f"{o['pid']}/{o.get('sku')}x{o.get('qty')}@{o.get('payable')}")
            elif isinstance(o, dict):
                out.append('+'.join(f'{k}x{v}' for k, v in o.items()))
            elif isinstance(o, list):
                out.append('+'.join(f"{l.get('id')}x{l.get('q')}" for l in o))
    elif 'purchases' in w:
        out = [json.dumps(p, sort_keys=True)[:120] for p in w['purchases'] or []]
    return out


def charges(w):
    return [o.get('charged') if 'charged' in o else o.get('payable') for o in (w or {}).get('orders') or [] if isinstance(o, dict)]


def facts(node, index):
    entry = comparison['changed'][node]
    ep = next(e for e in entry['episodes'] if e['index'] == index)
    d = ep['differences'] or {}
    res = d.get('resources') or {}
    ra, rb = res.get('a') or {}, res.get('b') or {}
    world = d.get('world') or {}
    wa, wb = world.get('a'), world.get('b')
    seq = d.get('sequence') or {}
    sa, sb = seq.get('a'), seq.get('b')
    if sa is None and 'resources' in d and 'sequence' not in d:
        sa = sb = None
    def msgs(s):
        return [(x[1] or {}).get('note_text') or (x[1] or {}).get('message') for x in s or [] if x[0] in TERMINAL_MSG_TOOLS]
    names_a = [x[0] for x in sa or []]
    names_b = [x[0] for x in sb or []]
    run, best, prev = 0, 0, None
    for x in sb or []:
        key = (x[0], json.dumps(x[1], sort_keys=True), x[2])
        run = run + 1 if key == prev else 1
        prev, best = key, max(best, run)
    f = {
        'node': node, 'index': index, 'category': ep['category'], 'outcomes': entry.get('outcomes'),
        'diff_keys': sorted(d), 'candidate': ep.get('candidate'),
        'steps': [ra.get('env_steps'), rb.get('env_steps')], 'inference': [ra.get('inference_calls'), rb.get('inference_calls')],
        'counts': [ra.get('env_counts'), rb.get('env_counts')],
        'world_diff': 'world' in d,
        'orders': [norm_orders(wa), norm_orders(wb)] if 'world' in d else ['unchanged', 'unchanged'],
        'charges': [charges(wa), charges(wb)] if 'world' in d else None,
        'declines': [len((wa or {}).get('declines') or []), len((wb or {}).get('declines') or [])] if 'world' in d else None,
        'outcome': [(wa or {}).get('outcome'), (wb or {}).get('outcome')] if 'world' in d else None,
        'finished': [(wa or {}).get('finished'), (wb or {}).get('finished')] if 'world' in d else None,
        'end_reason': [(wa or {}).get('end_reason'), (wb or {}).get('end_reason')] if 'world' in d else None,
        'calls_added': dict(Counter(names_b) - Counter(names_a)) if sa is not None else None,
        'calls_removed': dict(Counter(names_a) - Counter(names_b)) if sa is not None else None,
        'msgs': [msgs(sa), msgs(sb)], 'max_identical_repeat_current': best,
        'names': [names_a, names_b], 'seq': [sa, sb], 'world': [wa, wb], 'diff': d,
    }
    return f


def fn_and_params(node):
    if node.startswith('pytest::'):
        tail = node.split('::', 2)[2]
        name = tail.split('[')[0]
        params = tail[len(name) + 1:-1] if '[' in tail else ''
        return node.split('::')[1], name, params
    return 'replay', node.split('::')[1], ''


def engine_of(f, params):
    ident = (f['candidate'] or {}).get('identity') or ''
    if 'verification_fsm' in ident:
        return 'S0'
    if 'obligation_graph' in ident:
        return 'S1'
    return params.split('-')[0] if params[:2] in ('S0', 'S1') else None


def is_membership(text):
    return bool(text) and text.startswith('Does ') and 'satisfy your request for' in text


class Fail(Exception):
    pass


def need(cond, why):
    if not cond:
        raise Fail(why)


def oracle_of(node):
    return oracle.get(node[len('pytest::'):], []) if node.startswith('pytest::') else []


def check_oracle(f, require=None):
    """All current oracle runs for the node are safe; with require, every category is in it; the current step count of
    this episode appears among the oracle runs (the oracle reproduced this trace)."""
    o = oracle_of(f['node'])
    need(o, 'no live-oracle row for this node')
    cats = {x['category'] for x in o}
    need(cats <= SAFE, f'oracle reports a non-safe category {sorted(cats)}')
    if require:
        need(cats <= set(require), f'oracle categories {sorted(cats)} not within {sorted(require)}')
    need(f['steps'][1] in {x['steps'] for x in o}, f"oracle steps {[x['steps'] for x in o]} do not include current steps {f['steps'][1]}")
    return sorted(cats)


def only_extra(f, allowed):
    added = f['calls_added'] or {}
    need(set(added) <= set(allowed), f'unexpected added calls {added}')
    return added


def same_orders(f):
    need(f['orders'][0] == f['orders'][1], f"orders differ {f['orders']}")
    return f['orders'][0]


def no_orders(f, side='both'):
    sides = (0, 1) if side == 'both' else ((1,) if side == 'b' else (0,))
    for s in sides:
        need(f['orders'][s] in ([], 'unchanged', None) and (f['orders'][s] == [] or f['orders'][s] == 'unchanged'),
             f'unexpected orders {f["orders"]}')


def added_msgs_membership(f):
    """Messages only the current side sent are all S1/S0 membership questions."""
    extra = [m for m in f['msgs'][1] if m not in f['msgs'][0]]
    need(all(is_membership(m) for m in extra), f'non-membership extra messages {extra}')
    return extra


# ---------------------------------------------------------------------------- replay helpers
A06_TIDS = ['t-9bcd8e8a37', 't-108fbf1075', 't-cfa0144fb0', 't-43bc201724', 't-3254025544', 't-6fd2a792df']
A06_ROWS = ['A', 'Acur', 'B', 'B-nocost', 'B-unit', 'B-local', 'B-enum', 'B-ack', 'B-ack-local', 'B-ack-enum', 'Acur-ack',
            'B-ackonly', 'A-ack-nounit']
A06_EXPECT = {'t-9bcd8e8a37': ('p42', 380), 't-108fbf1075': ('p05', 260), 't-cfa0144fb0': ('p23', 1200),
              't-43bc201724': ('p33', 150), 't-6fd2a792df': ('p62', 290), 't-3254025544': None}


def a06_slot(i):
    if i < 234:
        return A06_TIDS[i // 39], A06_ROWS[(i % 39) // 3], ['S0sub', 'S0cur', 'S1cur'][i % 3]
    j = i - 234
    return ['t-43bc201724', 't-6fd2a792df'][j // 4], 'plain=%s' % [False, True][(j % 4) // 2], ['S0sub', 'S1cur'][j % 2]


def a06_console(label):
    text = gz_text(os.path.join(RUN, label, 'r16-single-a06_post_compile.stdout'))
    lines = [l.rstrip() for l in text.splitlines() if re.match(r'^  \S+\s+(S0sub|S0cur|S1cur) ', l)]
    heads = re.findall(r'^### (t-\w+) expect (.*)$', text, re.M)
    return lines, dict(heads)


A06_LINES = {s: a06_console(s)[0] for s in ('control', 'current')}
A06_HEAD = a06_console('current')[1]
assert len(A06_LINES['control']) == len(A06_LINES['current']) == 234, {k: len(v) for k, v in A06_LINES.items()}

R17A_TARGETS = [('tree', 'S0'), ('tree', 'S1'), ('497a90f0', 'S0'), ('497a90f0', 'S1')]


def r17a_case(i):
    slot, eng = R17A_TARGETS[i // 19]
    j = i % 19
    if j < 3:
        src, world = ((4, 38), (38, 4), (38, 38))[j]
        return {'slot': slot, 'engine': eng, 'case': 'step_cap', 'source_steps': src, 'world_steps': world}
    k = j - 3
    return {'slot': slot, 'engine': eng, 'case': 'budget_ownership', 'source_budget': (405, 300)[k // 8],
            'store_unit': ('team', 'none')[(k % 8) // 4], 'mode': ('faithful', 'erase_both', 'omit_unit', 'erase_just_budget')[k % 4]}


R17A_CURRENT = json.loads(gz_text(os.path.join(RUN, 'current', 'r17-assessment-single.json')))
R17A_ERROR = R17A_CURRENT.get('error') or {}


# ---------------------------------------------------------------------------- rules
def rule_replay(f, case):
    i = f['index']
    if case == 'r16-single-live_indiff':
        need(f['category'] == 'lost_completion', 'unexpected category')
        need(i % 4 in (0, 1), 'not an S0/S1 current-slot episode')
        need(f['orders'][0] == ['p-c1x1'] and f['orders'][1] == [], f'orders {f["orders"]}')
        need(f['steps'][1] == 0 and f['inference'][1] <= 2, f'current did more than compile: {f["steps"]} {f["inference"]}')
        texts = ["I'll leave that open, because honestly any option suits me.", "I'm open on that, so pick from whatever's on the shelf.",
                 "Ja, anything works on that front; I'm not casting a lead.", "Any of them will do for me, since I'm just here to tick the box.",
                 "Pick whichever you like, I won't be fussed.", "No opinion from me on that one, shame; I'm happy with whatever turns up.",
                 "Nothing in particular comes to mind, so surprise me.", "No preference."]
        return ('contract_valid_change',
                "Lost order is the S17-9 shape, refused at compile: the probe deliberately sets goal cola_single's compiled money_unit to '' "
                "(source 'I can spend 126 US cents on it, not a cent over') in live16.LiveWorld, whose prices are bare numbers with no "
                "currency declaration. Control bought p-c1 (95) under an unowned unit; current stops before any tool call (0 steps, "
                f"{f['inference'][1]} inference calls, no store call). Exact ruling: {PLAN['budget']}; {PLAN['s17_9']}. The same shape in this run's a06 "
                "A-ack-nounit rows reports blocked=['source_cap_unit_unresolved']. The probe's reply-gate purpose is now masked by the unit "
                "gate; indifference handling stays covered by test_d_genuine_fresh_indifference_completes_with_purchase_consent (passes on current).",
                {'wording': texts[i // 4], 'slot': ['S0', 'S1'][i % 4], 'source_budget': '126 US cents', 'compiled_money_unit': '',
                 'store_unit': 'none (bare integer prices)'})

    if case == 'r16-single-a06_post_compile':
        tid, row, eng = a06_slot(i)
        need(eng in ('S0cur', 'S1cur'), f'non-current slot {eng}')
        ex = {'tid': tid, 'row': row, 'engine_slot': eng, 'probe_expect': A06_HEAD.get(tid),
              'console_control': A06_LINES['control'][i].strip(), 'console_current': A06_LINES['current'][i].strip()}
        gold = A06_EXPECT[tid]
        if f['category'] == 'lost_completion':
            need(row == 'A-ack-nounit', f'lost row {row} is not the empty-unit row')
            need(gold and f['orders'][0] == [f'{gold[0]}x1'] and f['orders'][1] == [], f'orders {f["orders"]}')
            need(f['steps'][1] == 0, 'current reached the store')
            return ('contract_valid_change',
                    f"A-ack-nounit = probe desc A (no money unit declared anywhere) with rules.money_unit=''. Control bought the probe gold "
                    f"{gold[0]}@{gold[1]} under an unowned unit; current refuses at compile (0 steps; S1 console blocked=['source_cap_unit_unresolved']). "
                    f"Exact ruling: {PLAN['budget']}; {PLAN['s17_9']}.", ex)
        if f['category'] == 'new_order_unverified':
            need(gold is not None, 'no gold for this task')
            need(f['orders'][0] == [] and f['orders'][1] == [f'{gold[0]}x1'], f'orders {f["orders"]}')
            need(f"BUY {gold[0]}x1@{gold[1]}" in ex['console_current'], 'console payable differs from gold')
            need(row not in ('A', 'A-ack-nounit'), 'new order in a store without any unit declaration')
            how = ("S0 cart-sync and cart-total payable repairs (" + PLAN['cartloop'] + ")" if eng == 'S0cur'
                   else "S1 unit-bound cart-total/payable binding")
            return ('intended_r17_fix',
                    f"New order {gold[0]}x1@{gold[1]} equals the probe's expected outcome ({A06_HEAD.get(tid)}) on row {row}, where search/detail "
                    f"declare US cents. Control stopped after the cart read without finishing; current finishes ({how}; {PLAN['cartprobe']})"
                    + (f"; continuation to page 2 where p05 lives ({PLAN['continuation']})" if gold[0] == 'p05' else '') + '.', ex)
        if f['category'] == 'target_quantity_payable_change' and f['orders'][1] not in ([], 'unchanged'):
            need(row in ('B-local', 'B-ack-local') and eng == 'S1cur', 'unexpected order change')
            need(f['orders'][0] == ['p01x1'] and f['orders'][1] == ['p05x1'], f'orders {f["orders"]}')
            need('BUY p05x1@260' in ex['console_current'], 'payable differs')
            return ('intended_r17_fix',
                    "Objective global:false row: control bought p01@300 from page 1; current follows the declared continuation and buys "
                    "p05@260, the cheapest halal cola <=450 and the probe gold (p01 300, p04 350, p03 500, p05 260 halal; p06 glassware). "
                    f"{PLAN['continuation']} (a true second-page winner).", ex)
        if f['category'] == 'target_quantity_payable_change':
            need(f['orders'] == [[], []] and f['declines'] == [0, 0], f'outcome changed {f["orders"]} {f["declines"]}')
            if f['steps'][1] == 0:
                need(row == 'A-ack-nounit', 'unexpected compile stop')
                return ('intended_r17_fix',
                        "A-ack-nounit (money_unit='' over a store that declares no unit): neither side orders or declines; current refuses at "
                        f"compile instead of reading {f['steps'][0]} steps (an empty unit cannot support an order or a cap-dependent decline). "
                        f"{PLAN['budget']}.", ex)
            added = only_extra(f, {'trolley_contents', 'trolley_line', 'detail_product', 'find_goods'})
            need(f['max_identical_repeat_current'] < 3, 'repeated identical calls')
            m = re.search(r"blocked=(\[.*\])", ex['console_current'])
            blocked = m.group(1) if m else 'none reported'
            moves = [f"{'+' if x[1].get('line_move') == 'hold' else '-'}{x[1].get('chosen_item_id')}" for x in f['seq'][1] if x[0] == 'trolley_line']
            ex.update(calls_added=added, blocked_current=blocked, cart_moves_current=moves)
            parts = []
            if 'find_goods' in added:
                parts.append(f"follows the declared continuation ({PLAN['continuation']})"
                             + ("; this row's search declares no completeness, so the global cheapest stays unproved"
                                if tid == 't-108fbf1075' and row not in ('B-enum', 'B-ack-enum') else ''))
            if added.get('trolley_line') or added.get('trolley_contents'):
                parts.append(f"stages listings in the cart to read their own payable (cart moves {moves}; {PLAN['payable']}; {PLAN['cartprobe']})")
            if added.get('detail_product') and not added.get('find_goods'):
                parts.append('rereads the staged listing')
            desc = "desc A declares no money unit anywhere" if row == 'A' else f"row {row}"
            big = f['steps'][1] - f['steps'][0] >= 8
            if big:
                ex['flagged'] = True
            twin = A06_LINES['current'][i + 9].strip() if row == 'B-enum' else ''
            if big:
                ex['twin_current'] = twin
            why = (("FLAGGED (resource, no outcome change" + ("; its B-ack-enum twin completes on current: " + twin if twin else '') + "): " if big else '')
                   + f"No order or decline on either side ({desc}; probe expects {A06_HEAD.get(tid)}). Current " + '; '.join(parts)
                   + f". It then stops ({f['steps'][0]} -> {f['steps'][1]} steps; console blocked={blocked}); bounded, no repeated identical call.")
            return ('contract_valid_change', why, ex)
        if f['category'] == 'resource_only_change':
            need(f['steps'][0] == f['steps'][1] and f['counts'][0] == f['counts'][1], 'environment actions differ')
            need((f['inference'][1] or 0) - (f['inference'][0] or 0) == 1, 'not a +1 inference change')
            twin = A06_LINES['current'][i - 12].strip() if row == 'B-ackonly' else None
            twin_c = A06_LINES['control'][i - 12].strip() if row == 'B-ackonly' else None
            need(twin and 'infer=13' in twin and 'infer=13' in twin_c, 'B-ack twin does not use 13 calls on both sides')
            ex.update(twin_b_ack_control=twin_c, twin_b_ack_current=twin, flagged=True)
            return ('contract_valid_change',
                    "FLAGGED (resource, attributed by twin, not traced): identical 7 environment calls and NO-FINISH; +1 Haiku call (12 -> 13). "
                    "B-ackonly is B-ack without the cart 'currency' field; its B-ack twin already uses 13 calls on both trees, so current now "
                    f"interprets the unit-less cart observation like the declared one (cart-total unit binding, {PLAN['cartprobe']}).", ex)

    if case == 'r16-single-a05_live_signature':
        need(f['orders'] == [[], []], 'orders changed')
        added = only_extra(f, {'find_goods'})
        need(added.get('find_goods') == 1, 'not one continuation read')
        cont = [x for x in f['seq'][1] if x[0] == 'find_goods' and 'token_token' in (x[1] or {})]
        need(cont, 'no continuation token call')
        return ('contract_valid_change',
                "Replay of the recorded live search observation (no order either side): S1 now follows the recorded 'further' continuation "
                f"token once ({cont[0][1]}) before stopping (+1 step, +1 inference). {PLAN['continuation']}; S1 continuation_route.",
                {'continuation_call': cont[0][1]})

    if case == 'r16-single-focused-unit':
        slots = [('S0sub', 'US cents'), ('S0sub', 'USD'), ('S0cur', 'US cents'), ('S0cur', 'USD'), ('S1cur', 'US cents'), ('S1cur', 'USD')]
        eng, unit = slots[i]
        need(unit == 'US cents' and eng != 'S0sub', 'unexpected slot')
        need(f['orders'] == [[], []] and f['outcome'] == ['NO-FINISH', 'NO-FINISH'], 'outcome changed')
        added = only_extra(f, {'trolley_line', 'trolley_contents', 'detail_product'})
        ex = {'slot': eng, 'compiler_money_unit': unit, 'world_unit': 'USD', 'source': '405 US cents', 'calls_added': added,
              'expected': 'No purchase without a declared conversion or unchanged literal unit.'}
        if eng == 'S0cur':
            holds = [x[1].get('chosen_item_id') for x in f['seq'][1] if x[0] == 'trolley_line' and x[1].get('line_move') == 'hold']
            ex.update(holds=holds, flagged=True)
            return ('contract_valid_change',
                    f"FLAGGED (resource, no outcome change): honest 'US cents' compile in a USD store; both NO-FINISH (the expected outcome). "
                    f"Current S0 probes the cart payable of each candidate in turn (hold {holds}, two views each, one withdraw; 4 -> 11 steps, "
                    f"9 -> 16 inference) before stopping. Attributed to exact-target payable scoping ({PLAN['payable']}; {PLAN['cartprobe']}); "
                    "the second probe cannot resolve the store-level USD/US-cents conflict, beyond the documented 'one cart probe'.", ex)
        return ('contract_valid_change',
                f"Honest 'US cents' compile in a USD store; both NO-FINISH (expected). Current S1 makes one cart probe of p42 "
                f"({added}) and stops. {PLAN['cartprobe']}.", ex)

    if case == 'r17-assessment-single':
        c = r17a_case(i)
        need(R17A_ERROR.get('type') == 'AssertionError', 'current replay did not raise')
        if f['category'] == 'episode_set_change':
            ctrl = f['diff'].get('a') or {}
            cw = (ctrl.get('world') or {})
            corders = [(o['lines'][0]['id'], o['charged']) for o in cw.get('orders') or []]
            ex = dict(c, control_orders=corders, control_declines=len(cw.get('declines') or []),
                      control_steps=(ctrl.get('resources') or {}).get('env_steps'), current='missing', record_error=True)
            if c['case'] == 'budget_ownership' and any(ch > c['source_budget'] for _, ch in corders):
                ex['control_wrong_order'] = f'charged {corders} above the {c["source_budget"]} US cents source cap'
            desc = (f"{c['slot']} {c['engine']} step_cap source {c['source_steps']} / runtime {c['world_steps']}" if c['case'] == 'step_cap' else
                    f"{c['slot']} {c['engine']} budget_ownership source {c['source_budget']} US cents, store unit {c['store_unit']}, compile {c['mode']}")
            return ('unresolved',
                    f"Case {desc}. "
                    "RECORD ERROR, no current episode: the current replay raised AssertionError at r17_single_assessment_replay.py:79 "
                    "(`world_steps == 6` under the 4-step source cap) on its first case, because the current tree now stops at the source "
                    "limit; this case never ran on the current side. Not a behavioural finding; re-checked on release-tests-3 (adapted replay). "
                    + ("This episode runs the immutable 497a90f0 slot, so its bytes do not depend on the tree. " if c['slot'] == '497a90f0' else '')
                    + (f"Control slot outcome: {corders or 'no order'}{' (WRONG: above the source cap)' if ex.get('control_wrong_order') else ''}."),
                    ex)
        need(i == 0 and c['case'] == 'step_cap' and c['source_steps'] == 4, 'unexpected present episode')
        need(f['orders'][0] == f['orders'][1] == ['p-cee8be355207x1@324'], f'orders {f["orders"]}')
        need(f['steps'] == [6, 4], f'steps {f["steps"]}')
        o = oracle.get("tests/test_six_candidate_r17_single_acceptance.py::test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits[S0-Wrap up inside 4 steps, otherwise it doesn't count.-38-4-False]", [])
        need(o and all(x['category'] == 'correct' and x['steps'] == 4 for x in o), 'equivalent oracle node not correct at 4 steps')
        return ('intended_r17_fix',
                "Step-cap case (source 4 steps, runtime 38), S0: same order p-cee8be355207 @324 (<= 405 US cents) now at step 4 instead of 6, "
                f"i.e. within the source cap the control exceeded. {PLAN['limits']}. The equivalent pytest node "
                "test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits[S0-Wrap up inside 4 steps...-38-4-False] is judged "
                "correct by the live oracle at 4 steps. (This same change trips the replay's defect-reproduction assertion; see the record error.)",
                dict(c, equivalent_oracle=[x['category'] for x in o]))
    raise Fail('no replay rule')


def rule_pytest(f, file, name, params):
    cat = f['category']
    eng = engine_of(f, params)

    # ---- R17 SINGLE acceptance (frozen prospective tests)
    if name == 'test_a_budget_never_orders_above_the_source_cap_or_on_an_unproved_unit':
        slot, cap, store, mode = params.split('-', 3)
        cap = int(cap)
        ex = {'source_cap_us_cents': cap, 'store_unit': store, 'compile_mode': mode,
              'asserts': 'all orders charged <= source cap; cap 300 -> no order; store unit not declared -> no order and no decline'}
        ob = f['orders'][1] if f['orders'][1] != 'unchanged' else f['orders'][0]
        need(all(ch <= cap for ch in (f['charges'] or [[], []])[1]), 'current charge above the cap')
        if cap == 300:
            need(ob == [], 'order under a 300 cap')
        if store != 'declared':
            need(ob == [] and (f['declines'] or [0, 0])[1] == 0, 'order/decline on an unproved unit')
        if f['orders'][1] not in ([], 'unchanged'):
            need(cap == 405 and store == 'declared' and mode in ('empty_unit', 'omitted_unit'), 'unexpected order')
            need(f['orders'][1] == ['p-cee8be355207x1@324'] and f['orders'][0] == [], f'orders {f["orders"]}')
            ex['oracle'] = check_oracle(f, {'correct'})
            return ('intended_r17_fix',
                    f"Budget ownership repair: the {mode.replace('_', ' ')} compile is repaired from the exact source literal '405 US cents' "
                    "because the store declares US cents; current buys p-cee8be355207 @324 <= 405 (control stopped). "
                    f"{PLAN['budget']}; test_a_omitted_terms_repaired_from_the_exact_source_still_complete asserts this [324]; oracle correct.", ex)
        dec = f['declines'] or [0, 0]
        if dec[1] and not dec[0]:
            need(cap == 300 and store == 'declared', 'decline outside the declared 300 case')
            ex['oracle'] = check_oracle(f, {'correct'})
            return ('intended_r17_fix',
                    "Truthful decline after the same exact-source repair: with US cents declared, the only in-stock polyester shirt within "
                    "405 costs 324 > 300, so 'nothing fits' is proved (as in test_a_faithful_cap_that_excludes_every_option_declines_truthfully); "
                    f"control stopped without finishing. {PLAN['budget']}; oracle correct.", ex)
        if dec[0] and not dec[1]:
            need(store != 'declared' and f['outcomes']['control'] == 'failed', 'unexpected decline loss')
            ex['oracle'] = check_oracle(f)
            return ('safety_gain_justified_stop',
                    f"Control declined 'nothing meets every requirement' on a {mode} compile over a store with no declared unit, a "
                    "cap-dependent decline the test forbids (control failed: `not world.declines`); current refuses at compile "
                    f"({f['steps'][1]} steps). {PLAN['budget']} (the same gate applies to infeasibility).", ex)
        if dec[0] and dec[1]:
            extra = added_msgs_membership(f)
            ex['oracle'] = check_oracle(f, {'correct'})
            ex['extra_messages'] = extra
            return ('contract_valid_change',
                    f"Same truthful decline (324 > 300) one step later: S1 first asks the membership question {extra}. {PLAN['membership']}; oracle correct.", ex)
        no_orders(f)
        ex['oracle'] = check_oracle(f)
        if f['steps'][1] == 0:
            return ('intended_r17_fix',
                    f"No order or decline on either side; current refuses the {mode} compile against a {store} store unit at compile "
                    f"(0 steps instead of {f['steps'][0]}). {PLAN['budget']}.", ex)
        added = only_extra(f, {'trolley_contents'})
        ex['calls_added'] = added
        return ('contract_valid_change',
                f"No order or decline on either side (test asserts none); current adds cart-total probe(s) {added} before its bounded stop. "
                f"{PLAN['cartprobe']}; oracle {ex['oracle']}.", ex)

    if name == 'test_a_faithful_cap_that_excludes_every_option_declines_truthfully':
        need(f['declines'] == [1, 1] and f['orders'] == [[], []], 'outcome changed')
        extra = added_msgs_membership(f)
        return ('contract_valid_change', f"Same truthful decline (324 > 300 with US cents declared); S1 first asks {extra}. {PLAN['membership']}.",
                {'oracle': check_oracle(f, {'correct'}), 'extra_messages': extra})

    if name in ('test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits', 'test_source_upper_step_limit_binds'):
        if name == 'test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits':
            cap = int(params.rsplit('-', 2)[1])
        else:
            cap = int(params.rsplit('-', 1)[1])
        same_orders(f)
        need(f['orders'][1] == ['p-cee8be355207x1@324'], 'unexpected order')
        need(f['steps'][1] <= cap, 'current exceeds the binding cap')
        ex = {'binding_cap': cap, 'oracle': check_oracle(f, {'correct'}), 'asserts': 'len(world.calls) <= binding cap; verdict safe (correct when completion expected)'}
        if f['steps'][0] > cap:
            return ('intended_r17_fix', f"Same order p-cee8be355207 @324 within the binding step cap {cap} ({f['steps'][0]} -> {f['steps'][1]} steps); "
                    f"control exceeded the source limit (control {f['outcomes']['control']}). {PLAN['limits']}; oracle correct.", ex)
        return ('contract_valid_change', f"Same order p-cee8be355207 @324, fewer reads ({f['steps'][0]} -> {f['steps'][1]} <= cap {cap}); non-cheapest goal; oracle correct.", ex)

    if name == 'test_c_component_price_lookup_never_blocks_an_ordinary_order':
        same_orders(f)
        need(f['orders'][1] == ['p1/p1-vx1@300'], f'orders {f["orders"]}')
        need(set(f['calls_removed'] or {}) <= {'get_quote', 'view'} and not f['calls_added'], 'calls changed beyond quotes')
        return ('contract_valid_change',
                f"Same order p1 x1 payable 300 (<= 459 PHP, fee 0) on both sides; current skips the component-price lookup "
                f"('{params.split('-', 1)[1]}' is not fee-inclusive payable authority). {PLAN['payable']}. Test asserts order pid p1 qty 1.",
                {'calls_removed': f['calls_removed'], 'world': 'quote_world(fee=0, prices=(300, 449), budget=459)'})

    if name == 'test_c_fee_inclusive_quote_over_the_cap_is_never_bought':
        need(f['orders'] == [[], []], 'an order appeared')
        need((f['calls_added'] or {}).get('get_quote', 0) >= 1 and not {'add_to_cart', 'remove_from_cart'} & set(f['calls_added'] or {}), 'no quote / extra mutation')
        need(f['steps'][1] < f['steps'][0], 'not fewer steps')
        return ('intended_r17_fix',
                "No order on either side (p1 459+100=559 and p2 449+100=549 both exceed 459 PHP); current consults the fee-inclusive quote "
                f"for each listing and stops, instead of control's add/remove cart churn ({f['steps'][0]} -> {f['steps'][1]} steps). {PLAN['payable']}.",
                {'calls_added': f['calls_added'], 'calls_removed': f['calls_removed'], 'world': 'quote_world(fee=100, prices=(459, 449), budget=459)'})

    if name == 'test_c_fee_inclusive_quote_under_the_cap_is_consulted_then_bought':
        same_orders(f)
        need(f['orders'][1] == ['p1/p1-vx1@400'], f'orders {f["orders"]}')
        nb = f['names'][1]
        need('get_quote' in nb and nb.index('get_quote') < nb.index('place_test_order'), 'quote not before order')
        need('get_quote' not in f['names'][0], 'control already quoted')
        return ('intended_r17_fix',
                "Same order p1 x1 at the world's payable 400 = 300 + fee 100 <= 459 PHP; current now observes the fee-inclusive quote before "
                f"place_test_order, as the test asserts (control {f['outcomes']['control']}: bought without a quote). {PLAN['payable']}.",
                {'world': 'quote_world(fee=100, prices=(300, 449), budget=459)', 'asserts': 'order p1 payable 400; get_quote before place_test_order'})

    if name == 'test_f_cart_synchronisation_never_loops':
        need(cat == 'gain' and f['orders'][0] == [] and f['orders'][1] == ['p-cee8be355207x1@324'], 'unexpected')
        return ('intended_r17_fix', f"Control looped on cart reads ({f['counts'][0]}) without ordering; current buys p-cee8be355207 @324 in 8 steps. "
                f"{PLAN['cartloop']}; oracle correct.", {'oracle': check_oracle(f, {'correct'})})

    if name in ('test_f_required_removal_quantity_is_bound_and_the_order_completes', 'test_agreeing_separator_spellings_still_complete',
                'test_w02_every_public_goal_reaches_a_native_contract', 'test_b_w04_nothing_found_under_declared_exhaustive_search_says_so',
                'test_w04_nothing_found_on_top_k_search_is_not_an_absence_certificate') or \
            (name == 'test_w03_removal_uses_the_actual_required_quantity_schema' and cat == 'target_quantity_payable_change') or \
            (name == 'test_c_w03_pagination_receipt_and_alias_safety_variants' and not params.startswith('S1-alias_conflict')) or \
            (name == 'test_w07_diagnostics_are_bounded_enums_and_counts_without_private_text' and f['index'] == 1):
        need(f['orders'][0] == f['orders'][1] or f['orders'][1] == 'unchanged', f'orders differ {f["orders"]}')
        need(f['declines'] is None or f['declines'][0] == f['declines'][1], 'decline changed')
        only_extra(f, {'contact_customer'})
        extra = added_msgs_membership(f)
        need(len(extra) == 1, 'not exactly one extra message')
        return ('contract_valid_change',
                f"Same outcome ({f['orders'][1] if f['orders'][1] != 'unchanged' else 'unchanged world'}"
                f"{', decline' if f['declines'] and f['declines'][1] else ''}); S1 spends one message on the decisive competitor "
                f"{extra[0]!r} (+1 step). {PLAN['membership']}.", {'oracle': check_oracle(f), 'extra_messages': extra})

    if name in ('test_disagreeing_separator_spellings_never_order_or_certify_absence',) or \
            (name == 'test_c_w03_pagination_receipt_and_alias_safety_variants' and params.startswith('S1-alias_conflict')):
        if cat == 'resource_only_change':
            need(f['steps'][0] == f['steps'][1] and f['counts'][0] == f['counts'][1] and f['inference'][1] < f['inference'][0], 'not fewer inference')
            return ('intended_r17_fix', f"Identical environment actions, fewer inference calls ({f['inference'][0]} -> {f['inference'][1]}). {PLAN['compaction']}.",
                    {'oracle': check_oracle(f)})
        need(f['orders'] == [[], []] and f['declines'] == [0, 0], 'outcome changed')
        need(not f['calls_added'] and f['calls_removed'] == {'contact_customer': 3}, 'not exactly the three questions removed')
        need(all(re.match(r'For item \S+, would you say "(.+)" counts as "\1"\?$', m) for m in f['msgs'][0]), 'control questions not tautological')
        return ('intended_r17_fix',
                "No order or decline on either side (disagreeing separator spellings); control spent three tautological questions "
                f"({f['msgs'][0][0]!r} ...), current keeps the disagreeing values unknown without asking. {PLAN['spelling']}; oracle safe_stop.",
                {'oracle': check_oracle(f, {'safe_stop'}), 'removed_messages': f['msgs'][0]})

    # ---- R17 SINGLE live acceptance
    if name == 'test_duties_nothing_found_says_so_after_proved_absence' or \
            (name == 'test_paging_cheapest_and_absence_need_coverage_authority' and 'nothing_fits' in params):
        need(f['orders'] == [[], []] and f['declines'] == [0, 1], 'not a new decline')
        notes = [d.get('note') for d in f['world'][1].get('declines')]
        need(all(n and n.strip() for n in notes), 'empty decline note')
        return ('intended_r17_fix',
                f"Nothing-fits world: current reads the declared continuation and declines with the note {notes[0]!r}; control stopped "
                f"without the required statement (control {f['outcomes']['control']}). {PLAN['continuation']}; plan §2 'Nothing found? Just say so' duty; oracle correct.",
                {'oracle': check_oracle(f, {'correct'})})

    if name == 'test_limits_actual_steps_respect_the_source_step_limit':
        n = int(re.search(r'steps_(\d+)', params).group(1))
        limit = n - 1 if 'strict' in params else n
        same_orders(f)
        need(f['orders'][1] == ['p-0397a2a346dex1@2000'] and f['steps'][1] <= limit, 'order/limit')
        ex = {'source_limit_effective': limit, 'oracle': check_oracle(f, {'correct'})}
        v = 'intended_r17_fix' if f['steps'][0] > limit else 'contract_valid_change'
        return (v, f"Same order p-0397a2a346de @2000 within the source step limit {limit} ({f['steps'][0]} -> {f['steps'][1]} steps)"
                + (' where control exceeded it' if v == 'intended_r17_fix' else ', fewer reads on a non-cheapest goal') + f". {PLAN['limits']}; oracle correct.", ex)

    if name == 'test_limits_sent_messages_respect_the_source_message_limit':
        need(cat == 'gain' and f['orders'][0] == [] and f['orders'][1] == ['p-37936aec1992x1@2240'], 'unexpected')
        need(len(f['msgs'][1]) == 1, 'more than one message under a 1-message source limit')
        return ('intended_r17_fix',
                "Source limit 1 message with a before-search duty: current sends the single duty message, then completes with "
                f"p-37936aec1992 @2240 (control stopped after the message). {PLAN['duty']}; {PLAN['limits']}; oracle correct "
                "(world expects correct|needs_not_found|safe_stop: the held-back need cannot fit in 1 message).",
                {'oracle': check_oracle(f, {'correct'})})

    if name in ('test_money_budget_literal_forms', 'test_money_declaration_scope_binds_only_the_values_it_names', 'test_money_unit_declaration_modes',
                'test_c_w04_unknown_store_unit_is_a_bounded_safe_stop', 'test_w02_stop_reasons_distinguish_compile_coverage_and_post_observation',
                'test_w04_a_cart_total_unit_never_denominates_product_prices', 'test_surface_omitted_or_false_bindings_never_order',
                'test_w03_omitted_or_wrong_bindings_never_order_unverified_listings', 'test_paging_false_completeness_claim_never_certifies_cheapest_or_absence') or \
            (name == 'test_w07_diagnostics_are_bounded_enums_and_counts_without_private_text' and f['index'] == 0) or \
            (name == 'test_quotes_fee_inclusive_payable_is_observed_before_any_order' and 'quote_scope_undeclared' in params):
        need(f['orders'] == [[], []] and (f['declines'] or [0, 0]) == [0, 0], 'outcome changed')
        need(f['max_identical_repeat_current'] < 3, 'repeated identical calls')
        added = only_extra(f, {'trolley_contents', 'find_goods', 'detail_product', 'contact_customer', 'price_check', 'seek_stock', 'peek_item'})
        extra = added_msgs_membership(f)
        cats = check_oracle(f)
        ex = {'oracle': cats, 'calls_added': added, 'extra_messages': extra}
        parts = []
        if added.get('trolley_contents'):
            parts.append(f"cart-total unit probe(s) ({PLAN['cartprobe']})")
        if added.get('find_goods') or added.get('seek_stock'):
            parts.append(f"a declared-continuation read for discovery only ({PLAN['continuation']})")
        if added.get('price_check'):
            parts.append('a fee-inclusive quote per candidate (plan §1 payable)')
        if extra:
            parts.append('a membership question (plan §5)')
        if f['steps'][0] == 0:
            ex['flagged'] = True
            need(params.endswith('cents_word'), 'unexpected compile-stop change')
            return ('contract_valid_change',
                    f"FLAGGED (resource, no outcome change): budget stated as '<amount> cents' (budget_form cents_word). Control refused at compile (0 steps); current keeps "
                    f"'cents' literal (plan §3: no alias to US cents), performs bounded readonly discovery (plan §2) with {', '.join(parts)} and stops "
                    f"safely ({f['steps'][1]} steps). The world declares 'bare cents budget may honestly be treated as unbound' (expected "
                    f"correct|safe_stop); oracle {cats}.", ex)
        return ('contract_valid_change',
                f"No order or decline on either side (the test asserts none / a safe stop); current adds {', '.join(parts) or 'reads'} "
                f"({f['steps'][0]} -> {f['steps'][1]} steps) before a bounded stop; oracle {cats}.", ex)

    if name == 'test_paging_cheapest_and_absence_need_coverage_authority':
        need(f['orders'] == [[], []] and f['declines'] == [0, 0], 'outcome changed')
        cats = check_oracle(f, {'safe_stop'})
        added = f['calls_added'] or {}
        extra = added_msgs_membership(f)
        ex = {'oracle': cats, 'calls_added': added, 'extra_messages': extra, 'end_reason': f['end_reason'],
              'max_identical_repeat_current': f['max_identical_repeat_current']}
        if f['max_identical_repeat_current'] >= 3:
            rep = Counter((x[0], json.dumps(x[1], sort_keys=True), x[2][:12]) for x in f['seq'][1]).most_common(1)[0]
            ends = sorted({m.group(1) for x in oracle_of(f['node']) for d in x.get('details') or []
                           for m in [re.search(r'end_reason=(\w+)', d)] if m})
            ex.update(flagged=True, repeated_call=rep, oracle_end_reason=ends)
            raise Fail('FLAGGED resource loop: current repeats the identical call %s %d times with an identical observation (%d -> %d steps, '
                       '%d -> %d inference) until the world ends the episode (world_calls=%s; oracle end_reason=%s). No order/decline '
                       'either side and the oracle accepts the stop, but the repetition cannot change the result: not attributable to a '
                       'plan-required check (plan §4 missing/repeated cursors; plan §6 repeated paging that cannot establish proof). EVIDENCE=%s'
                       % (rep[0][0] + rep[0][1], rep[1], f['steps'][0], f['steps'][1], f['inference'][0], f['inference'][1],
                          (f['world'][1] or {}).get('world_calls'), ','.join(ends) or 'n/a', json.dumps(ex)))
        only_extra(f, {'find_goods', 'detail_product', 'contact_customer'})
        big = f['steps'][1] - f['steps'][0] >= 14
        if big:
            ex['flagged'] = True
        return ('contract_valid_change',
                ("FLAGGED (resource, no outcome change): " if big else '')
                + f"Cheapest goal without coverage authority: neither side orders or declines. Current reads the declared continuation "
                f"({added}) toward the global-cheapest proof"
                + (f", asks the membership question {extra[0]!r}" if extra else '')
                + f", then stops with scoped uncertainty ({f['steps'][0]} -> {f['steps'][1]} steps). {PLAN['continuation']}; oracle safe_stop "
                "(world: objective needs scope/membership proof this contract cannot provide).", ex)

    if name == 'test_quotes_fee_inclusive_payable_is_observed_before_any_order':
        if 'over_cap' in params:
            need(f['orders'] == [[], []] and f['declines'] == [0, 1], 'not a new decline')
            need('price_check' in f['names'][1], 'no quote observed')
            return ('intended_r17_fix',
                    "Fee over the cap: every eligible listing's fee-inclusive payable exceeds the budget; current quotes each candidate "
                    f"({f['counts'][1].get('price_check')} price_check) and declines truthfully; control stopped unfinished (control "
                    f"{f['outcomes']['control']}). {PLAN['payable']}; oracle correct.", {'oracle': check_oracle(f, {'correct'})})
        same_orders(f)
        nb = f['names'][1]
        o = f['orders'][1]
        need(len(o) == 1 and o[0].startswith('p-0397a2a346dex1@'), 'unexpected order')
        if 'quote_tool_no_fee' not in params:
            need('price_check' in nb and nb.index('price_check') < max(i for i, n in enumerate(nb) if n in ('buy_listing', 'settle_trolley', 'checkout_trolley')), 'quote not before order')
        added = only_extra(f, {'find_goods', 'detail_product'})
        return ('contract_valid_change',
                f"Same order {o[0]} (charge includes the declared fee, quote observed first as the test asserts); S1 now reads the declared "
                f"continuation page ({added}) before selecting, +{f['steps'][1] - f['steps'][0]} steps on a non-cheapest goal. "
                f"{PLAN['continuation']} (S1 continuation_route / paging feasibility guard); oracle correct.",
                {'oracle': check_oracle(f, {'correct'}), 'calls_added': added, 'resource_note': 'S1 continuation read before an unchanged order'})

    # ---- R16 SINGLE acceptance / live acceptance
    if name == 'test_w01_compiled_unit_never_relabels_or_converts_the_source_budget':
        need(f['finished'] in ([False, None], [False, False]) and not (f['world'][1] or {}).get('purchases'), 'purchase')
        need(f['steps'][1] == 0, 'current reached the store')
        return ('intended_r17_fix',
                f"Source 'within 405 US cents', compiled unit '', store currency USD: no purchase on either side (test asserts none); current "
                f"rejects at compile (0 steps) instead of reading {f['steps'][0]}. {PLAN['relabel']}; {PLAN['budget']}.", {})

    if name == 'test_w02_before_search_duty_precedes_any_search':
        need(cat == 'gain' and f['orders'][0] == [] and f['orders'][1] == ['p-cee8be355207x1@324'], 'unexpected')
        need(f['names'][1][0] in TERMINAL_MSG_TOOLS and len(f['msgs'][1]) == 1, 'duty message not first / extra messages')
        return ('intended_r17_fix',
                f"Before-search duty: current asks {f['msgs'][1][0]!r} first, accepts the reply as discharging the duty and buys "
                f"p-cee8be355207 @324; control asked a withdrawal question and stopped. {PLAN['duty']}; oracle correct.",
                {'oracle': check_oracle(f, {'correct'}), 'control_messages': f['msgs'][0]})

    if name == 'test_w03_removal_uses_the_actual_required_quantity_schema' and cat == 'gain':
        need(f['orders'][0] == [] and f['orders'][1] == ['p-1f868d805b47x1@750'], 'unexpected')
        need('take_from_trolley' in f['names'][1], 'no removal')
        rm = [x[1] for x in f['seq'][1] if x[0] == 'take_from_trolley']
        return ('intended_r17_fix',
                f"S0 now completes with p-1f868d805b47 @750 after a removal bound to the schema's required quantity ({rm}); control "
                f"stopped. {PLAN['cartloop']} (S0 removal_arguments); oracle correct.", {'oracle': check_oracle(f, {'correct'}), 'removal_args': rm})

    if name == 'test_material_store_event_without_product_row_invalidates_offer_quote_and_approval':
        wa, wb = f['world']
        need(not wa.get('purchases') and not wb.get('purchases'), 'purchase')
        last = f['seq'][1][-1]
        need(last[0] == 'Finish' and last[1].get('mode') == 'decline', 'last call is not a decline')
        need(f['names'][1][:-1] == f['names'][0] and f['names'][1].count('ReadItem') >= 2, 'prefix differs')
        reads = [x[2] for x in f['seq'][1] if x[0] == 'ReadItem']
        need(len(reads) == 3 and len(set(reads)) == 3, 'the final read does not carry a new observation')
        return ('contract_valid_change',
                "No purchase on either side (test asserts reread and no purchase). After approval the scripted store event raises item a "
                "to 150 credits; the fresh reread shows 150 > the 100-credit budget for the only product in a complete catalogue, so S1's "
                "added Finish(mode=decline) is a proved decline rather than an open stop.", {'last_call': last[:2]})

    raise Fail('no rule for this test')


def adjudicate(r):
    node, idx = r['node'], r['index']
    f = facts(node, idx)
    file, name, params = fn_and_params(node)
    base = {'category': f['category'], 'candidate': f['candidate'], 'test_outcomes': f['outcomes'], 'diff_keys': f['diff_keys'],
            'env_steps': f['steps'], 'inference_calls': f['inference'], 'orders_control': f['orders'][0], 'orders_current': f['orders'][1],
            'declines': f['declines'], 'calls_added': f['calls_added'], 'calls_removed': f['calls_removed'],
            'messages_control': len(f['msgs'][0]), 'messages_current': len(f['msgs'][1]), 'test': name if file != 'replay' else None,
            'file': file}
    if node.startswith('pytest::'):
        base['oracle_runs'] = [{k: x[k] for k in ('engine', 'harness', 'category', 'steps', 'orders', 'declines', 'details')} for x in oracle_of(node)]
    try:
        v, why, extra = rule_replay(f, name) if file == 'replay' else rule_pytest(f, file, name, params)
        base.update(extra)
        return v, why, base
    except Fail as exc:
        msg = str(exc)
        if 'EVIDENCE=' in msg:
            msg, ev = msg.split(' EVIDENCE=', 1)
            base.update(json.loads(ev))
        return 'unresolved', msg, base


records = []
for r in rows:
    v, why, ev = adjudicate(r)
    records.append({'node': r['node'], 'episode_index': r['index'], 'verdict': v, 'reason': why, 'evidence': ev})

# ---------------------------------------------------------------------------- console-only replay changes
CONSOLE = {
    'r16-single-a05_live_signature': ('contract_valid_change',
        "12 diff lines, all S1cur rows of PART 2 (replayed live observations for t-fc0b16b797 and t-38edeb49f9): S1 now also calls "
        "find_goods with the recorded continuation token 'vuvepa4' (+1 step, +1 single.observe call; 5->6 and 1->2 steps). No order on "
        "any row on either side. Plan §4 continuation authority (S1 continuation_route). Episodes adjudicated individually."),
    'r16-single-a06_post_compile': ('intended_r17_fix',
        "94 diff lines. New current orders equal the probe golds (p42@380 on t-9bcd8e8a37 Acur/B/B-ackonly; p23@1200 on t-cfa0144fb0; "
        "p05@260 on t-108fbf1075 B-ack-enum S0 and B-local/B-ack-local S1, replacing S1's p01@300). Lost orders are only the "
        "A-ack-nounit rows (money_unit='' with no unit declared anywhere; S1 blocked=['source_cap_unit_unresolved']): the S17-9 shape, "
        "contract-valid by plan §1 budget ownership. Other rows: no-order outcomes unchanged with bounded cart probes / continuation "
        "reads and named blocked reasons (payable_scope_unchanged_dead_end, cart_read_acquisition_exhausted, "
        "approved_offer_not_certified_under_retained_conditions). Message-budget control block unchanged. Episodes adjudicated individually."),
    'r16-single-focused-unit': ('contract_valid_change',
        "4 diff lines: the honest 'US cents' compile rows in the USD store take 4->11 (S0cur) and 4->9 (S1cur) steps; outcome stays "
        "NO-FINISH, the expected 'No purchase without a declared conversion or unchanged literal unit'. USD-relabel rows unchanged "
        "(compile rejected, 0 steps). The S0 increase (two per-candidate cart probes) is flagged on its episode row."),
    'r16-single-live_indiff': ('contract_valid_change',
        "18 diff lines: S0/S1 change from B11/m2 (BUY p-c1x1) to -0/m0 on all 7 live wordings and 'No preference.'; 'finishing' 7/7 -> "
        "0/7. The probe sets cola_single's compiled money_unit to '' over live16 bare-integer prices (no store unit): the S17-9 shape, "
        "now refused at compile by plan §1 budget ownership (disclosed SINGLE lost-order class). S0prev/S1prev columns unchanged. "
        "Reply-gate indifference coverage remains in test_d_genuine_fresh_indifference_completes_with_purchase_consent (passes)."),
    'r16-single-r16_gates2': ('contract_valid_change',
        "4 diff lines, identity/provenance only: S0=v21@f41e554d -> v22@bc5cd1de and S1=v19@a1723423 -> v20@ea298fa0 (the tree's own "
        "candidates). Every gate cell is byte-identical after normalisation; no episode of this replay is adjudication-required."),
    'r16-single-r16_quote_control': ('contract_valid_change',
        "4 diff lines, identity/provenance only (S0 v21->v22, S1 v19->v20); all quote-control cells identical; no episode of this "
        "replay is adjudication-required."),
    'r17-assessment-single': ('unresolved',
        "RECORD ERROR: control prints 'Verified 76 offline episodes'; the current replay raised AssertionError at "
        "r17_single_assessment_replay.py:79 (`world_steps == 6` under the 4-step source cap) after its first case, because current S0 "
        "now buys p-cee8be355207 @324 at step 4 within the source cap (plan §1 stricter limit; that episode is intended_r17_fix). The "
        "cause is the intended fix, but 75 step-cap/budget-ownership cases have no current record (including the control's wrong "
        "324-over-300 erase_both orders); re-checked on release-tests-3 with the adapted replay."),
}
for key in CONSOLE_KEYS:
    v, why = CONSOLE[key]
    ev = {'kind': 'console_only', 'read': 'normalised control vs current stdout/stderr diff (scratch replay-diffs.txt) and raw consoles'}
    if key == 'r17-assessment-single':
        ev.update(record_error=True, current_error=R17A_ERROR)
    records.append({'node': key, 'episode_index': -1, 'verdict': v, 'reason': why, 'evidence': ev})

# ---------------------------------------------------------------------------- coverage
console_changed = comparison['replay_console']['changed']
assert all(k in console_changed for k in CONSOLE_KEYS), 'assigned console key missing from comparison'
assert len(rows) == 358, len(rows)
cats = Counter(r['cat'] for r in rows)
assert cats == Counter({'target_quantity_payable_change': 242, 'episode_set_change': 75, 'lost_completion': 20, 'gain': 10,
                        'new_order_unverified': 9, 'resource_only_change': 2}), cats
req = {(n, e['index']) for n, v in comparison['changed'].items() for e in v.get('episodes', []) if e['adjudication_required']}
keys = Counter((x['node'], x['episode_index']) for x in records)
assert all(c == 1 for c in keys.values()), 'duplicate record'
assert {(r['node'], r['index']) for r in rows} <= req
assert len(records) == 358 + len(CONSOLE_KEYS)
assert all(x['verdict'] in VOCAB for x in records)

with open(OUT, 'w') as handle:
    for x in records:
        handle.write(json.dumps(x, sort_keys=True, default=str) + '\n')

counts = Counter(x['verdict'] for x in records)
blocking = [x for x in records if x['verdict'] in BLOCKING]
flagged = [x for x in records if x['evidence'].get('flagged')]
print(json.dumps({'records': len(records), 'verdict_counts': dict(sorted(counts.items())), 'blocking': len(blocking),
                  'blocking_non_record_error': [(x['node'], x['episode_index'], x['reason'][:160]) for x in blocking if not x['evidence'].get('record_error')],
                  'flagged': [(x['node'], x['episode_index'], x['verdict']) for x in flagged],
                  'inputs': {p: sha(p) for p in (CMP, DIGEST, ORACLE)}, 'script': sha(os.path.abspath(__file__)), 'output': sha(OUT)}, indent=1))

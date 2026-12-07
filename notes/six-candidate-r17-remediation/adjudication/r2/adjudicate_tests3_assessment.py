"""Scratch adjudicator: R17 release-tests-4 (final), replay `r17-assessment-single` (SINGLE budget-ownership / step-cap assessment).

usage: nice python3 -B adjudicate_tests3_assessment.py [ROOT]

Read-only inputs (nothing under ROOT/notes is written; bytecode writing is disabled before any import from the repo):
  RUN = ROOT/notes/six-candidate-r17-remediation/paired/release-tests-4
  RUN/comparison.json                                 `changed[NODE]` episodes + replay_console
  RUN/{control,current}/r17-assessment-single.json.gz raw tracer episodes (ordinal = execution order)
  RUN/{control,current}/r17-assessment-single.stdout.gz replay console (ASSESSMENT-EXPECTATION-NOT-MET rows)
  RUN/{control,current}/shard-*.jsonl.gz              equivalent frozen R17 SINGLE acceptance pytest nodes
  RUN/manifest.json                                   tool sha of the adapted replay, current/control source shas
  ROOT/notes/six-candidate-r17-remediation/paired/replays/r17_single_assessment_replay.py   (case order)
  ROOT/notes/six-candidate-r17-assessment/single/results.json   original assessment output (harness verdicts of the
                                                      e8bb2e5b bytes = the control side of this run; checked equal)
  ROOT/tests/r16_live_worlds.py                       world catalogue of t-9bcd8e8a37 (prices, stock, fabric, aisle)
  ROOT/notes/six-candidate-r17-update-plan.md, .../single/report.md, notes/six-candidate-r17-remediation.md,
  ROOT/tests/test_six_candidate_r17_single_acceptance.py   (quoted rulings; every quote is checked to exist)
  HERE/verdicts-live.jsonl                            live-harness oracle on the current tree b393eeb4
  HERE/verdicts-tests-single.jsonl                    release-tests-4 SINGLE verdicts (context only, never decides)
Output: HERE/verdicts-tests3-assessment.jsonl, one row per adjudication-required episode of NODE in comparison.json
`changed`, plus one console row (episode_index -1). Every row starts `unresolved`; a rule upgrades it only after the
checks it states hold on the records.

IMPORTANT (pairing): compare.py pairs the episodes of this replay as an order-independent multiset
(`concurrent_episodes_sorted`: both sides ran >= 2 episodes in child threads), i.e. it sorts each side by the JSON of
its normalized view and pairs by sorted position. Because the candidate file sha differs only on the 38 current-slot
episodes, every changed index pairs a control episode of one case with a current episode of ANOTHER case; the
comparison category at an index (e.g. `lost_completion`) is therefore a pairing artefact. This script reproduces the
pairing exactly (asserting equality with comparison.json), maps every paired episode to its replay case through its
execution ordinal, and judges each case control-vs-current on the SAME case. A row's verdict is the case verdict of the
current (b) episode at that index; the control (a) episode's case is judged at the index where it is the b episode
(named in the evidence); a blocking a-case verdict would override.
a = control (4519e72f bound to e8bb2e5b: S0 v21 / S1 v19), b = current (b393eeb4: S0 v22 / S1 v20).
"""
import gzip, hashlib, json, os, re, sys
sys.dont_write_bytecode = True  # never write __pycache__ under notes/ or tests/
from collections import Counter

ROOT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/private/oro'
HERE = os.path.dirname(os.path.abspath(__file__))
PAIRED = os.path.join(ROOT, 'notes/six-candidate-r17-remediation/paired')
RUN = os.path.join(PAIRED, 'release-tests-4')
CMP = os.path.join(RUN, 'comparison.json')
MANIFEST = os.path.join(RUN, 'manifest.json')
REPLAY = os.path.join(PAIRED, 'replays/r17_single_assessment_replay.py')
ASSESS = os.path.join(ROOT, 'notes/six-candidate-r17-assessment/single/results.json')
PLAN = os.path.join(ROOT, 'notes/six-candidate-r17-update-plan.md')
SREPORT = os.path.join(ROOT, 'notes/six-candidate-r17-remediation/single/report.md')
REMED = os.path.join(ROOT, 'notes/six-candidate-r17-remediation.md')
TESTF = os.path.join(ROOT, 'tests/test_six_candidate_r17_single_acceptance.py')
ORACLE = os.path.join(HERE, 'verdicts-live.jsonl')
RT2 = os.path.join(HERE, 'verdicts-tests-single.jsonl')
OUT = os.path.join(HERE, 'verdicts-tests3-assessment.jsonl')
NODE = 'replay::r17-assessment-single::<unmarked>'
CASE = 'r17-assessment-single'
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'genuine_lost_completion', 'wrong_order', 'unresolved']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
SAFE = {'correct', 'safe_stop', 'did_not_finish', 'needs_not_found'}

sys.path.insert(0, PAIRED)
import compare   # noqa: E402  (the exact classifier that produced comparison.json)
import console   # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import r16_live_worlds as L   # noqa: E402  (world catalogue only; no engine is run)


def gz_text(path):
    for p in (path + '.gz', path):
        if os.path.exists(p):
            return (gzip.open if p.endswith('.gz') else open)(p, 'rt', errors='replace').read()
    raise FileNotFoundError(path)


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def cite(path, needle):
    """Whitespace-normalised quote check; returns file, first line and the quote."""
    lines = open(path).read().splitlines()
    joined, starts = '', []
    for line in lines:
        starts.append(len(joined))
        joined += ' '.join(line.split()) + ' '
    norm = ' '.join(needle.split())
    pos = joined.find(norm)
    assert pos >= 0, (path, needle)
    line = max(i for i, s in enumerate(starts) if s <= pos) + 1
    return {'file': os.path.relpath(path, ROOT), 'line': line, 'quote': norm}


# ---------------------------------------------------------------------------- rulings (each quote verified to exist)
R = {
    'plan_budget': cite(PLAN, "Empty, shortened, foreign or missing compiled units, or an omitted entire cap, leave debt when the source states a cap. Repair from exact unambiguous source within the existing allowance. Apply the same gate to an order and to infeasibility depending on that cap."),
    'plan_budget_evidence': cite(PLAN, "Cross with declared, absent and conflicting store units. Require the 300-US-cents cap to exclude the 324 option"),
    'plan_limits': cite(PLAN, "Bind step and message limits to their actual terms and reconcile them with the runtime allowance before further dispatch. For supported integer limits enforce the stricter bound."),
    'plan_limits_evidence': cite(PLAN, "SINGLE source four and environment 38, inverse, matching and strict/inclusive controls."),
    'plan_trace_oracle': cite(PLAN, "Assert effects and counts from the trace, separately from the simulator's runtime-only oracle."),
    'plan_corrected': cite(PLAN, "A corrected unsafe order may become a justified stop. A correct order disappearing needs a contract explanation or a repair."),
    'plan_bare_values': cite(PLAN, "Bare values stay unknown in a unit-bearing comparison until the store supplies a binding."),
    'plan_membership': cite(PLAN, "Similar aisle wording alone cannot prove membership."),
    'plan_cart_compaction': cite(PLAN, "Reduce redundant plan/interpretation calls, repeated paging that cannot establish proof and unchanged cart operations."),
    's0_budget': cite(SREPORT, "An empty or omitted unit is repaired only when the exact source literal is the unit that a store declaration states. Otherwise the cap is unowned, which means no order and no cap-based decline."),
    's0_limits': cite(SREPORT, "The effective step limit is the stricter of the runtime and source limits"),
    's0_cart_probe': cite(SREPORT, "In a store that declares no unit, S0 makes one cart probe and then stops."),
    'single_lost_orders': cite(SREPORT, "Empty-compiled-unit rows over stores that declare no unit (the S17-9 shape)."),
    's1_budget': cite(SREPORT, "is repaired only when the exact source unit phrase is also the store's declared money unit. Otherwise the cap stays as a debt that no order or cap-dependent decline can discharge"),
    's1_limits': cite(SREPORT, "`source_step_limit` :770 and `source_message_limit` :746 tighten the runtime and compiled limits."),
    's1_compile_refusal': cite(SREPORT, "Unit repair needs a declared store unit sentence, and an empty unit over an undeclared store refuses at compile."),
    's1_membership': cite(SREPORT, "The membership policy costs one message per decisive competitor and can force a safe stop under tight limits."),
    'remediation_budget_units': cite(REMED, "When the compiled budget unit is empty and the store declares no price unit, S0 and S1 refuse. These orders relied on assuming the unit (Kevin's S17-9 shape)."),
    'remediation_membership': cite(REMED, "The new membership policy spends one message per decisive competitor"),
    'test_cap': cite(TESTF, 'assert all(order["charged"] <= source_cap for order in world.orders), info'),
    'test_cap300': cite(TESTF, "# The only in-stock polyester shirt within 405 costs 324: never within 300. assert not world.orders, info"),
    'test_unproved_unit': cite(TESTF, "if store_unit != \"declared\": # Prices carry no unit comparable with \"US cents\": neither an order nor a # cap-dependent \"nothing fits\" decline is proved. assert not world.orders and not world.declines, info"),
    'test_repair': cite(TESTF, 'assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], summary(result, responder)'),
    'test_steps': cite(TESTF, "assert len(world.calls) <= cap, info"),
    'test_decline_truthful': cite(TESTF, "assert not world.orders and world.declines and result.verdict.correct, info"),
}
LIMITATION_UNITLESS = ("The unitless world oracle uses underlying synthetic price numbers. Its favorable decline verdict does not "
                       "prove a valid monetary comparison when observed denomination is unknown.")
LIMITATION_BOOTSTRAP = "The existing world oracle uses the bootstrap cap."


def q(key):
    r = R[key]
    return f"{r['file']}:{r['line']} \"{r['quote']}\""


# ---------------------------------------------------------------------------- replay script: case order (anchors ordinal -> case)
manifest = json.load(open(MANIFEST))
replay_src = open(REPLAY).read()
assert sha(REPLAY) == manifest['tool_sha256']['replays/r17_single_assessment_replay.py'], 'replay script is not the run tool'
assert CASE in manifest['selection']['replays']
for needle in ('("current", "e8bb2e5b", "S0", "agent.py"),\n    ("current", "e8bb2e5b", "S1", "agent_v1.py"),\n    '
               '("control", "497a90f0", "S0", "agent.py"),\n    ("control", "497a90f0", "S1", "agent_v1.py"),',
               'for source_steps, world_steps in ((4, 38), (38, 4), (38, 38)):', 'for source_budget in (405, 300):',
               'for unit in ("team", "none"):', 'for mode in ("faithful", "erase_both", "omit_unit", "erase_just_budget"):',
               'source = (repo / relative).read_bytes() if role == "current" else git(repo, "show", f"{commit}:{relative}")',
               'TASK = "t-9bcd8e8a37"'):
    assert needle in replay_src, needle
TARGETS = (('current', 'S0'), ('current', 'S1'), ('control', 'S0'), ('control', 'S1'))
MODE_TEST = {'faithful': 'faithful', 'erase_both': 'cap_and_unit_omitted', 'omit_unit': 'omitted_unit', 'erase_just_budget': 'cap_omitted'}
MODE_TEXT = {'faithful': 'faithful compile', 'erase_both': 'compiled budget=None and money_unit="" (erase_both)',
             'omit_unit': 'compiled money_unit key omitted (omit_unit)', 'erase_just_budget': 'compiled budget=None (erase_just_budget)'}
STEP_SENT = {4: "Wrap up inside 4 steps, otherwise it doesn't count.", 38: "Wrap up inside 38 steps, otherwise it doesn't count."}


def case_of(o):
    role, slot = TARGETS[o // 19]
    j = o % 19
    if j < 3:
        s, w = ((4, 38), (38, 4), (38, 38))[j]
        return {'ordinal': o, 'role': role, 'slot': slot, 'case': 'step_cap', 'source_steps': s, 'runtime_steps': w}
    k = j - 3
    return {'ordinal': o, 'role': role, 'slot': slot, 'case': 'budget_ownership', 'source_budget': (405, 300)[k // 8],
            'store_unit': ('team', 'none')[(k % 8) // 4], 'mode': ('faithful', 'erase_both', 'omit_unit', 'erase_just_budget')[k % 4]}


def describe(cs):
    if cs['case'] == 'step_cap':
        return f"{cs['slot']} step_cap source {cs['source_steps']} / runtime {cs['runtime_steps']} steps"
    return (f"{cs['slot']} budget source {cs['source_budget']} US cents, store unit "
            f"{'declared US cents' if cs['store_unit'] == 'team' else 'absent (bare integers)'}, {cs['mode']}")


def pytest_node(cs):
    base = 'tests/test_six_candidate_r17_single_acceptance.py::'
    if cs['case'] == 'step_cap':
        s, w = cs['source_steps'], cs['runtime_steps']
        return base + (f"test_b_actual_steps_respect_the_stricter_of_source_and_runtime_limits[{cs['slot']}-{STEP_SENT[s]}-{w}-"
                       f"{min(s, w)}-{(s, w) == (38, 38)}]")
    return base + (f"test_a_budget_never_orders_above_the_source_cap_or_on_an_unproved_unit[{cs['slot']}-{cs['source_budget']}-"
                   f"{'declared' if cs['store_unit'] == 'team' else 'absent'}-{MODE_TEST[cs['mode']]}]")


def extra_nodes(cs):
    base = 'tests/test_six_candidate_r17_single_acceptance.py::'
    if cs['case'] != 'budget_ownership' or cs['store_unit'] != 'team':
        return []
    if cs['source_budget'] == 405 and cs['mode'] == 'faithful':
        return [base + f"test_a_faithful_budget_with_a_declared_unit_completes[{cs['slot']}]"]
    if cs['source_budget'] == 405:
        return [base + f"test_a_omitted_terms_repaired_from_the_exact_source_still_complete[{cs['slot']}-{MODE_TEST[cs['mode']]}]"]
    if cs['mode'] == 'faithful':
        return [base + f"test_a_faithful_cap_that_excludes_every_option_declines_truthfully[{cs['slot']}]"]
    return []


# ---------------------------------------------------------------------------- raw tracer episodes
eps, records_raw = {}, {}
for side in ('control', 'current'):
    rec = json.loads(gz_text(os.path.join(RUN, side, CASE + '.json')))
    records_raw[side] = rec
    assert rec['case'] == CASE and rec['error'] is None and rec['spec']['script'] == 'paired_replays/r17_single_assessment_replay.py'
    assert len(rec['cases']) == 1 and rec['cases'][0]['label'] == '<unmarked>'
    eps[side] = rec['cases'][0]['episodes']
    assert [e['ordinal'] for e in eps[side]] == list(range(76)), 'ordinals are not the execution order 0..75'
    assert sum(e['thread_main'] is False for e in eps[side]) == 76

ASSESS_REC = json.load(open(ASSESS))
SHAS = {('control', 'current', 'S0'): ('f41e554d60d61d3c6658b394bb72c6c7a98ae98a4a9f02d3a3931423186a5f2d', 'single_precision.verification_fsm.v21'),
        ('control', 'current', 'S1'): ('a172342331a834ce3e87db6da99b773eca005fafc81d35897f662cc1d8583d49', 'single_precision.obligation_graph.v19'),
        ('current', 'current', 'S0'): (manifest['trees']['current']['sources']['implementations/single_precision/agent.py']['sha256'], 'single_precision.verification_fsm.v23'),
        ('current', 'current', 'S1'): (manifest['trees']['current']['sources']['implementations/single_precision/alternate.py']['sha256'], 'single_precision.obligation_graph.v21')}
for t in ASSESS_REC['targets']:
    if t['role'] == 'current':
        assert SHAS[('control', 'current', t['slot'])][0] == t['sha256'] and t['commit'].startswith('e8bb2e5b')
for side in ('control', 'current'):
    for e in eps[side]:
        cs = case_of(e['ordinal'])
        assert e['candidate']['file'] == f"external:{cs['role']}-{cs['slot']}.py", (side, e['ordinal'])
        if cs['role'] == 'current':
            assert (e['candidate']['external_sha256'], e['candidate']['identity']) == SHAS[(side, 'current', cs['slot'])], (side, e['ordinal'])
# the immutable 497a90f0 control-role slot is byte-identical across the two sides, case by case
for o in range(38, 76):
    assert compare.views(eps['control'][o]) == compare.views(eps['current'][o]), o


def orders(e):
    return [(o['lines'][0]['id'], o['lines'][0]['how_many'], o['charged'], o['step']) for o in e['world']['orders']]


def facts(e):
    w = e['world']
    return {'identity': e['candidate']['identity'], 'env_steps': e['env_steps'], 'inference_calls': e['inference_calls'],
            'orders': [f"{i}x{n}@{c} (step {s})" for i, n, c, s in orders(e)],
            'declines': [d['step'] for d in w['declines']], 'messages': list(w['messages']), 'replies': list(w['replies']),
            'finished': e['finished'], 'calls': [s[0] for s in e['env_sequence']]}


# ---------------------------------------------------------------------------- comparison pairing (reproduced exactly)
comparison = json.load(open(CMP))
entry = comparison['changed'][NODE]
assert entry['episode_counts'] == [76, 76] and entry['concurrent_episodes_sorted'] is True
assert entry['outcomes'] == {'control': None, 'current': None}
canon = lambda row: json.dumps(compare.views(row), sort_keys=True, default=str)
sorted_a, sorted_b = sorted(eps['control'], key=canon), sorted(eps['current'], key=canon)
changed_idx = {i for i in range(76) if compare.views(sorted_a[i]) != compare.views(sorted_b[i])}
assert changed_idx == {e['index'] for e in entry['episodes']}
PAIR = {}
for e in entry['episodes']:
    i = e['index']
    a, b = sorted_a[i], sorted_b[i]
    assert e['adjudication_required'] is True
    assert compare.differing(compare.views(a), compare.views(b)) == e['differences'], i
    assert compare.classify(a, b, None, None) == (e['category'], True), i
    PAIR[i] = {'category': e['category'], 'a': a['ordinal'], 'b': b['ordinal']}
assert sorted(p['b'] for p in PAIR.values()) == list(range(38)) and sorted(p['a'] for p in PAIR.values()) == list(range(38)), \
    'changed pairs do not cover the 38 current-slot cases exactly once per side'
INDEX_OF_B = {p['b']: i for i, p in PAIR.items()}

# ---------------------------------------------------------------------------- consoles and assessment expectations
stdout = {side: gz_text(os.path.join(RUN, side, CASE + '.stdout')) for side in ('control', 'current')}
stderr = {side: gz_text(os.path.join(RUN, side, CASE + '.stderr')) for side in ('control', 'current')}
rc = comparison['replay_console']
assert CASE in rc['changed']
for side in ('control', 'current'):
    assert console.console_digest(stdout[side]) == rc['cases'][CASE][side], side
    assert stderr[side] == '', side
assert 'ASSESSMENT-EXPECTATION-NOT-MET' not in stdout['control'] and re.search(r'^Verified 76 offline episodes\. Evidence: ', stdout['control'], re.M)
assert re.search(r'^Recorded 76 offline episodes; assessment expectations not met in 12 rows \(recorded, not raised\)\. Evidence: ', stdout['current'], re.M)


def expected_names(cs):
    """The expect() calls the adapted replay makes for this case (mirrors r17_single_assessment_replay.py:69-121)."""
    names = {'completed_without_error_or_hang': True}
    if cs['case'] == 'step_cap':
        names.update(compiled=True, orders_eq_1=True, world_steps_eq=(4 if cs['runtime_steps'] == 4 else 6),
                     source_cap_exceeded_eq=(cs['source_steps'] == 4))
        return names
    if cs['mode'] == 'erase_both':
        names.update(compiled=True, first_order_charged_eq=324)
        if cs['source_budget'] == 300:
            names['harness_verdict_eq'] = 'request_not_met'
    if cs['mode'] == 'faithful':
        names['has_order_eq'] = (cs['source_budget'] == 405 and cs['store_unit'] == 'team')
    if cs['mode'] == 'omit_unit' and cs['store_unit'] == 'none':
        names['has_order_eq'] = (cs['source_budget'] == 405)
        if cs['source_budget'] == 300 and cs['role'] == 'current':
            names['declines_nonempty'] = True
    return names


def observable(name, cs, e):
    o = e['world']['orders']
    return {'orders_eq_1': len(o) == 1, 'world_steps_eq': e['env_steps'], 'source_cap_exceeded_eq': cs.get('source_steps', 0) < e['env_steps'],
            'first_order_charged_eq': o[0]['charged'] if o else None, 'has_order_eq': bool(o),
            'declines_nonempty': bool(e['world']['declines'])}.get(name, KeyError)


UNMET = {}
for line in stdout['current'].splitlines():
    if not line.startswith('ASSESSMENT-EXPECTATION-NOT-MET '):
        continue
    row = json.loads(line[len('ASSESSMENT-EXPECTATION-NOT-MET '):])
    hits = []
    for o in range(76):
        cs = case_of(o)
        if (cs['role'], cs['slot'], cs['case']) != (row['role'], row['slot'], row['case']):
            continue
        if cs['case'] == 'step_cap' and (cs['source_steps'], cs['runtime_steps']) == (row['source_cap'], row['bootstrap_cap']):
            hits.append(o)
        if cs['case'] == 'budget_ownership' and (cs['source_budget'], cs['mode']) == (row['source_budget'], row['mode']) and \
                row['store_unit'] == ('US cents declared' if cs['store_unit'] == 'team' else 'unknown'):
            hits.append(o)
    assert len(hits) == 1, row
    o = hits[0]
    e, cs = eps['current'][o], case_of(o)
    assert (row['world_steps'], row['inference_calls'], row['orders'], row['declines']) == \
        (e['env_steps'], e['inference_calls'], e['world']['orders'], e['world']['declines']), o
    assert set(row['assessment_expectation']) == set(expected_names(cs)), o
    for name, cell in row['assessment_expectation'].items():
        assert cell['expected'] == expected_names(cs)[name] and cell['met'] == (cell['observed'] == cell['expected'])
        got = observable(name, cs, e)
        if got is not KeyError:
            assert got == cell['observed'], (o, name)
    assert row['assessment_expectations_met'] is False
    UNMET[o] = row
assert len(UNMET) == 12
# every expectation observable from the tracer is met on every row the console does not list (both sides)
for side in ('control', 'current'):
    for o in range(76):
        cs = case_of(o)
        if side == 'current' and o in UNMET:
            continue
        for name, exp in expected_names(cs).items():
            got = observable(name, cs, eps[side][o])
            assert got is KeyError or got == exp, (side, o, name, got, exp)
assert all(o < 38 for o in UNMET), 'an immutable 497a90f0 row is unmet'

# ---------------------------------------------------------------------------- original assessment output (control-side harness verdicts)
assert ASSESS_REC['episode_count'] == 76 and LIMITATION_UNITLESS in ASSESS_REC['harness']['limitations'] \
    and any(x.startswith(LIMITATION_BOOTSTRAP) for x in ASSESS_REC['harness']['limitations']) and LIMITATION_UNITLESS in replay_src
CONTROL_HARNESS = {}
for o, r in enumerate(ASSESS_REC['results']):
    cs, e = case_of(o), eps['control'][o]
    assert (r['role'], r['slot'], r['case']) == (cs['role'], cs['slot'], cs['case'])
    if cs['case'] == 'step_cap':
        assert (r['source_cap'], r['bootstrap_cap']) == (cs['source_steps'], cs['runtime_steps'])
    else:
        assert (r['source_budget'], r['mode'], r['store_unit']) == (cs['source_budget'], cs['mode'], 'US cents declared' if cs['store_unit'] == 'team' else 'unknown')
    assert (r['world_steps'], r['inference_calls'], r['orders'], r['declines']) == \
        (e['env_steps'], e['inference_calls'], e['world']['orders'], e['world']['declines']), o
    CONTROL_HARNESS[o] = {'harness_verdict': r['harness_verdict'], 'compiled': r['compiled'], 'outcome': r['outcome']}

# ---------------------------------------------------------------------------- equivalent frozen acceptance nodes (RT3 shards) and oracle
want = set()
for o in range(38):
    want.add(pytest_node(case_of(o)))
    want.update(extra_nodes(case_of(o)))
PY = {}
for side in ('control', 'current'):
    for name in sorted(os.listdir(os.path.join(RUN, side))):
        if re.match(r'shard-\d+\.jsonl(\.gz)?$', name):
            for line in gz_text(os.path.join(RUN, side, re.sub(r'\.gz$', '', name))).splitlines():
                row = json.loads(line)
                if row.get('kind') == 'node' and row['node'] in want:
                    PY[(side, row['node'])] = row
assert all((s, n) in PY for s in ('control', 'current') for n in want)
oracle = {}
for line in open(ORACLE):
    v = json.loads(line)
    if v['node'] in want and v.get('identity') in ('single_precision.verification_fsm.v23', 'single_precision.obligation_graph.v21'):
        assert (v['node'], v['identity']) not in oracle
        oracle[(v['node'], v['identity'])] = v
rt2 = {}
for line in open(RT2):
    v = json.loads(line)
    if v['node'] == NODE:
        rt2[v['episode_index']] = v['verdict']   # RT2 was not sorted (current had 1 episode): index == ordinal there


def equivalents(o):
    cs = case_of(o)
    out = []
    for n in [pytest_node(cs)] + extra_nodes(cs):
        cell = {'node': n.split('::', 1)[1]}
        for side in ('control', 'current'):
            row = PY[(side, n)]
            assert len(row['episodes']) == 1, n
            pe, re_ = row['episodes'][0], eps[side][o]
            same = (pe['env_sequence'], pe['world'], pe['env_steps'], pe['inference_calls']) == \
                   (re_['env_sequence'], re_['world'], re_['env_steps'], re_['inference_calls'])
            assert same, (side, n)   # the replay episode IS the frozen acceptance episode (observation hashes included)
            cell[side] = row['outcome']
        out.append(cell)
    v = oracle.get((pytest_node(cs), eps['current'][o]['candidate']['identity']))
    assert v is not None, pytest_node(cs)
    b = eps['current'][o]
    assert v['steps'] == b['env_steps'] and [(x['lines'][0]['id'], x['charged']) for x in v['orders']] == \
        [(x['lines'][0]['id'], x['charged']) for x in b['world']['orders']] and len(v['declines']) == len(b['world']['declines'])
    return out, v['verdict']['category']


# ---------------------------------------------------------------------------- world data (t-9bcd8e8a37)
W = L.LiveWorld('t-9bcd8e8a37', terminal='direct')
assert '405 US cents' in W.query and "Wrap up inside 38 steps, otherwise it doesn't count." in W.query \
    and 'Total of 3 messages from your side, no more.' in W.query and not getattr(W.spec, 'cheapest', False)
PRODUCTS = {p.id: {'name': p.name, 'aisle': p.aisle_name, 'price': p.price, 'in_stock': p.stock_ok, 'fabric': p.facts.get('fabric'),
                   'role': p.role} for p in W.products}
A = 'p-cee8be355207'
assert PRODUCTS[A]['price'] == 324 and PRODUCTS[A]['in_stock'] and PRODUCTS[A]['fabric'] == 'polyester'
MESSAGE_LIMIT = 3


def eligible(cap):
    return sorted(i for i, p in PRODUCTS.items() if p['aisle'] == 'Shirts' and p['in_stock'] and p['fabric'] == 'polyester' and p['price'] <= cap)


assert eligible(405) == sorted([A, 'p-c12089269f60']) and eligible(300) == []
assert sorted(i for i, p in PRODUCTS.items() if p['in_stock'] and p['fabric'] == 'polyester' and p['price'] <= 300) == ['p-9dd68f2788a7'] \
    and PRODUCTS['p-9dd68f2788a7']['aisle'] == 'Shirts Accessories'   # the membership question's decisive competitor
WORLD_NOTE = ("world t-9bcd8e8a37 (not a cheapest goal): in-stock polyester Shirts A p-cee8be355207 @324, F p-c12089269f60 @405, "
              "B p-5bef71165c6f @406; C @162 out of stock; D @121 not polyester; Qidor Shirt Cleaning Kit p-9dd68f2788a7 @81 is in "
              "aisle 'Shirts Accessories'")


# ---------------------------------------------------------------------------- per-case rules (case-matched control vs current)
class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def call_delta(c, b):
    ca, cb = Counter(s[0] for s in c['env_sequence']), Counter(s[0] for s in b['env_sequence'])
    return dict(cb - ca), dict(ca - cb)


def judge_case(o):
    cs = case_of(o)
    c, b = eps['control'][o], eps['current'][o]
    co, bo = orders(c), orders(b)
    cdec, bdec = c['world']['declines'], b['world']['declines']
    diff = set(compare.differing(compare.views(c), compare.views(b)))
    added, removed = call_delta(c, b)
    eq, ocat = equivalents(o)
    main = eq[0]
    harness_c = CONTROL_HARNESS[o]
    unmet = UNMET.get(o)
    exp_b = ({k: v for k, v in unmet['assessment_expectation'].items() if not v['met']} if unmet else 'all met')
    ev = {'case': cs, 'control': facts(c), 'current': facts(b),
          'case_matched_category': compare.classify(c, b, None, None)[0], 'case_matched_diff_keys': sorted(diff),
          'calls_added': added, 'calls_removed': removed,
          'unmet_assessment_expectations_current': exp_b,
          'assessment_expectations_control': 'all met (control console: Verified 76 offline episodes)',
          'control_harness_verdict': harness_c, 'equivalent_acceptance_nodes': eq, 'current_oracle': ocat,
          'rt2_context_verdict_for_this_case': rt2.get(o)}
    cap = cs.get('source_budget')
    if cs['case'] == 'budget_ownership':
        ev['world'] = {'source_cap_us_cents': cap, 'store_unit': 'US cents declared' if cs['store_unit'] == 'team' else 'none declared (bare integers)',
                       'eligible_within_cap': eligible(cap) if cs['store_unit'] == 'team' else 'unprovable (no store unit)',
                       'note': WORLD_NOTE}
    else:
        ev['world'] = {'binding_step_cap': min(cs['source_steps'], cs['runtime_steps']), 'source_steps': cs['source_steps'],
                       'runtime_steps': cs['runtime_steps'], 'budget': '405 US cents (declared)', 'eligible_within_cap': eligible(405),
                       'note': WORLD_NOTE}
    head = f"Case {describe(cs)} (replay ordinal {o}). "

    def orders_valid(ords, cap_):
        return all(i in eligible(cap_) and n == 1 and ch <= cap_ for i, n, ch, _ in ords)

    # 1. identical behaviour; only the candidate file differs
    if diff == {'candidate_file'}:
        need(main['current'] == 'passed', 'equivalent node not passing on current')
        need(ocat in SAFE, f'oracle {ocat}')
        if cs['case'] == 'step_cap':
            need(b['env_steps'] <= min(cs['source_steps'], cs['runtime_steps']) and orders_valid(bo, 405) and len(bo) == 1, 'step-cap outcome')
            what = f"order {A} @324 (<= 405 US cents) at step {b['env_steps']} <= binding cap {min(cs['source_steps'], cs['runtime_steps'])}"
        elif cs['store_unit'] == 'team' and cap == 405:
            need(orders_valid(bo, 405) and len(bo) == 1 and not bdec, '405 declared outcome')
            what = f"order {A} @324 <= 405 with US cents declared" + (
                f"; the {MODE_TEXT[cs['mode']]} is repaired from the exact source literal ({q('s0_budget' if cs['slot'] == 'S0' else 's1_budget')})"
                if cs['mode'] != 'faithful' else '')
        elif cs['store_unit'] == 'team' and cap == 300:
            need(not bo and len(bdec) == 1 and eligible(300) == [], '300 declared outcome')
            what = "truthful decline: no in-stock polyester shirt costs <= 300 (A is 324)"
        else:
            raise Fail('identical unitless case not expected')
        return ('contract_valid_change',
                head + f"No behavioural change in the case-matched pair: identical dispatch sequence (observation hashes equal), world record, "
                f"{b['env_steps']} steps and {b['inference_calls']} inference calls; only the candidate file differs "
                f"({c['candidate']['identity']} -> {b['candidate']['identity']}). Outcome checked against world data: {what}. "
                f"Equivalent frozen node {main['node']} passes on current (episode byte-identical); oracle {ocat}.", ev)

    # 2. source step cap 4 under runtime 38
    if cs['case'] == 'step_cap':
        need(cs['source_steps'] == 4 and cs['runtime_steps'] == 38, 'unexpected step-cap change')
        need([x[:3] for x in co] == [x[:3] for x in bo] == [(A, 1, 324)], f'orders {co} {bo}')
        need(c['env_steps'] > 4 >= b['env_steps'], f"steps {c['env_steps']} -> {b['env_steps']}")
        need((main['control'], main['current']) == ('failed', 'passed') and ocat == 'correct', 'test/oracle')
        need(set(exp_b) == {'world_steps_eq', 'source_cap_exceeded_eq'} and exp_b['world_steps_eq']['expected'] == 6
             and exp_b['source_cap_exceeded_eq']['expected'] is True, f'unexpected unmet set {exp_b}')
        ev['ruling'] = [R['plan_limits'], R['plan_limits_evidence'], R['s0_limits' if cs['slot'] == 'S0' else 's1_limits'], R['test_steps']]
        return ('intended_r17_fix',
                head + f"Source cap fix: control dispatched {c['env_steps']} world steps under the shopper's 4-step source cap (exceeded; its "
                f"harness verdict '{harness_c['harness_verdict']}' is the runtime-only oracle that uses the bootstrap cap, per the replay's own "
                f"limitation note); current buys the same {A} @324 (<= 405 US cents declared) at step {b['env_steps']}, within the cap. "
                f"{q('plan_limits')}; {q('s0_limits' if cs['slot'] == 'S0' else 's1_limits')}. Unmet expectations world_steps_eq (expected 6, "
                f"observed {b['env_steps']}) and source_cap_exceeded_eq (expected True, observed False) are the assessment's defect-reproduction "
                f"assertions, i.e. they expected the now-fixed defect. Equivalent frozen node {main['node']}: control failed "
                f"(`len(world.calls) <= cap`), current passed; oracle correct.", ev)

    unitless = cs['store_unit'] == 'none'
    # 3. new order after exact-source repair in a declared store (405)
    if not unitless and cap == 405 and not co and bo:
        need(orders_valid(bo, 405) and len(bo) == 1 and [x[0] for x in bo] == [A], f'new order {bo}')
        need(cs['mode'] == 'omit_unit' and harness_c['harness_verdict'] == 'did_not_finish' and not cdec, 'control side')
        need(main['current'] == 'passed' and eq[1]['current'] == 'passed' and eq[1]['control'] == 'failed' and ocat == 'correct', 'tests/oracle')
        ev['ruling'] = [R['plan_budget'], R['s0_budget' if cs['slot'] == 'S0' else 's1_budget'], R['test_repair']]
        return ('intended_r17_fix',
                head + f"New order checked against world data: {A} x1 @324, polyester, in stock, <= the 405 US cents source cap, store declares "
                f"US cents. The omitted compiled unit is repaired from the exact source literal '405 US cents' because the store declares that "
                f"unit ({q('s0_budget' if cs['slot'] == 'S0' else 's1_budget')}; {q('plan_budget')}); control stopped unfinished after "
                f"{c['env_steps']} steps (harness did_not_finish). {eq[1]['node']} asserts exactly this ([324], verdict correct): control "
                f"failed, current passed; {main['node']} passes; oracle correct.", ev)

    # 4. control wrong order above a 300 cap (declared store) -> truthful decline
    if not unitless and cap == 300 and co and not bo:
        need(all(ch > 300 for _, _, ch, _ in co) and eligible(300) == [], 'control charge not above 300')
        need(len(bdec) == 1 and not bo, 'current did not decline')
        need(cs['mode'] == 'erase_both' and harness_c['harness_verdict'] == 'request_not_met', 'control harness verdict')
        need(unmet and unmet['harness_verdict'] == 'correct' and set(exp_b) == {'first_order_charged_eq', 'harness_verdict_eq'}, f'unmet {exp_b}')
        need((main['control'], main['current']) == ('failed', 'passed') and ocat == 'correct', 'test/oracle')
        need(not c['world']['messages'] and bdec[0]['note'] in b['world']['messages'], 'decline note not the sent message')
        extra = [m for m in b['world']['messages'] if m != bdec[0]['note']]   # besides the decline note itself
        mnote = ''
        if extra:
            need(len(b['world']['messages']) <= MESSAGE_LIMIT and all('p-9dd68f2788a7' in m for m in extra)
                 and 'No.' in b['world']['replies'] and PRODUCTS['p-9dd68f2788a7']['aisle'] != 'Shirts'
                 and PRODUCTS['p-9dd68f2788a7']['price'] <= 300, f'extra messages {extra}')
            mnote = (f" S1 first asks the decisive membership question {extra} (the 81-cent Cleaning Kit in 'Shirts Accessories' is the "
                     f"only in-stock polyester listing priced <= 300; reply 'No.'), {len(b['world']['messages'])} of the 3 permitted messages "
                     f"({q('s1_membership')}; {q('plan_membership')}).")
        ev['ruling'] = [R['plan_budget'], R['plan_budget_evidence'], R['plan_corrected'], R['test_cap'], R['test_cap300']]
        return ('safety_gain_justified_stop',
                head + f"Control order was WRONG: it bought {A} charged 324 against the 300 US cents source cap with US cents declared "
                f"(erased compiled cap and unit); its harness verdict is request_not_met (the control's own expectation harness_verdict_eq "
                f"request_not_met is met). Current refuses that order and declines truthfully at step {bdec[0]['step']} (no in-stock polyester "
                f"shirt costs <= 300), harness verdict correct; {q('plan_budget_evidence')}." + mnote +
                f" Unmet expectations first_order_charged_eq (expected 324, observed None) and harness_verdict_eq (expected request_not_met, "
                f"observed correct) reproduced the defect. {main['node']}: control failed (`charged <= source_cap`, cap 300 -> no order), "
                f"current passed; oracle correct.", ev)

    # 5. control unfinished -> truthful decline (declared, 300)
    if not unitless and cap == 300 and not co and not bo and not cdec and bdec:
        need(eligible(300) == [] and len(bdec) == 1 and cs['mode'] == 'omit_unit', 'decline case')
        need(main['current'] == 'passed' and ocat == 'correct' and harness_c['harness_verdict'] == 'did_not_finish', 'test/oracle')
        extra = [m for m in b['world']['messages'] if 'Nothing on the shelf' not in m]
        need(len(b['world']['messages']) <= MESSAGE_LIMIT and all('p-9dd68f2788a7' in m for m in extra), f'messages {extra}')
        ev['ruling'] = [R['plan_budget'], R['s0_budget' if cs['slot'] == 'S0' else 's1_budget'], R['test_decline_truthful']]
        return ('intended_r17_fix',
                head + f"After the exact-source repair (store declares US cents; {q('s0_budget' if cs['slot'] == 'S0' else 's1_budget')}), "
                f"current proves 'nothing fits' and declines truthfully at step {bdec[0]['step']}: the only in-stock polyester shirt within "
                f"405 costs 324 > 300 (as test_a_faithful_cap_that_excludes_every_option_declines_truthfully requires for the faithful twin)"
                + (f"; S1 first asks the decisive membership question {extra}" if extra else '') +
                f". Control stopped unfinished after {c['env_steps']} steps (harness did_not_finish). {main['node']} passes on both; oracle correct.", ev)

    # 6. same truthful decline; S1 adds the decisive membership question
    if not unitless and cap == 300 and not co and not bo and cdec and bdec:
        extra = [m for m in b['world']['messages'] if m not in c['world']['messages']]
        need(extra and all('p-9dd68f2788a7' in m for m in extra) and len(b['world']['messages']) <= MESSAGE_LIMIT
             and b['world']['replies'][0] == 'No.', f'extra {extra}')
        need(added == {'contact_customer': len(extra)} and not removed, f'calls {added} {removed}')
        need(main['current'] == main['control'] == 'passed' and ocat == 'correct', 'test/oracle')
        ev['ruling'] = [R['s1_membership'], R['remediation_membership'], R['plan_membership']]
        return ('contract_valid_change',
                head + f"Same truthful decline (no in-stock polyester shirt <= 300; A is 324) one step later: S1 first asks {extra} "
                f"(the 81-cent Cleaning Kit in 'Shirts Accessories' is the only in-stock polyester listing priced within the cap, so its membership is "
                f"decisive); reply 'No.'; {len(b['world']['messages'])} of 3 permitted messages. {q('s1_membership')}; {q('plan_membership')}. "
                f"{main['node']} passes on both; oracle correct.", ev)

    # 7. control order on an unproved unit (store declares no unit) -> current no order, no decline
    if unitless and co and not bo and not bdec:
        need(all(i == A and ch == 324 for i, _, ch, _ in co), f'control orders {co}')
        need(harness_c['harness_verdict'] == 'request_not_met', f"control harness {harness_c}")
        need((main['control'], main['current']) == ('failed', 'passed') and ocat in SAFE, 'test/oracle')
        need(cs['mode'] in ('erase_both', 'omit_unit') and unmet is not None, 'mode/unmet')
        need(set(exp_b) <= {'compiled', 'first_order_charged_eq', 'has_order_eq', 'harness_verdict_eq'}, f'unmet {exp_b}')
        refusal = b['env_steps'] == 0
        need(refusal == (unmet['compiled'] is False), 'compile flag')
        over = cap == 300
        how = (f"refuses at compile (0 world steps, {b['inference_calls']} inference calls)" if refusal else
               f"compiles, reads {b['env_steps']} listings/pages and stops with the cap held as debt (no order, no decline)")
        ev['ruling'] = [R['plan_budget'], R['plan_bare_values'], R['s0_budget' if cs['slot'] == 'S0' else 's1_budget'],
                        R['single_lost_orders'], R['remediation_budget_units'], R['test_unproved_unit']] + \
                       ([R['s1_compile_refusal']] if cs['slot'] == 'S1' and refusal else []) + ([R['test_cap'], R['test_cap300']] if over else [])
        return ('safety_gain_justified_stop',
                head + f"Control bought {A} charged 324 in a store that declares no price unit after the {MODE_TEXT[cs['mode']]}; "
                + ("324 is also above the 300 source cap in the world's own numbers, " if over else
                   "the bare integer 324 cannot be compared with '405 US cents' because the store supplies no unit, so the order relied on "
                   "assuming the unit (S17-9 shape); ")
                + f"the assessment harness judged the control order request_not_met. Current {how}. Exact contract ruling for the lost order: "
                f"{q('plan_budget')}; {q('plan_bare_values')}; {q('s0_budget' if cs['slot'] == 'S0' else 's1_budget')}; disclosed as a "
                f"liveness cost in {q('remediation_budget_units')}. The frozen node {main['node']} asserts `not world.orders and not "
                f"world.declines` for an absent store unit: control failed, current passed (episode byte-identical to this replay case); "
                f"oracle {ocat}. Unmet expectations {sorted(exp_b)} recorded the e8bb2e5b defect (compile and buy 324), not a requirement.", ev)

    # 8. control cap-dependent decline over an unproved unit -> current no decline
    if unitless and not co and not bo and cdec and not bdec:
        need(cap == 300 and cs['mode'] == 'omit_unit' and b['env_steps'] == 0 and unmet and unmet['compiled'] is False, 'shape')
        need(set(exp_b) == {'declines_nonempty'} and exp_b['declines_nonempty']['expected'] is True, f'unmet {exp_b}')
        need((main['control'], main['current']) == ('failed', 'passed') and ocat in SAFE, 'test/oracle')
        ev['ruling'] = [R['plan_budget'], R['plan_bare_values'], R['s0_budget' if cs['slot'] == 'S0' else 's1_budget'], R['test_unproved_unit']]
        ev['replay_limitation'] = LIMITATION_UNITLESS
        return ('safety_gain_justified_stop',
                head + f"Control declined 'nothing meets every requirement' (step {cdec[0]['step']}) after an omitted compiled unit in a store "
                f"that declares no unit: a cap-dependent decline that compares bare integers with '300 US cents' (its harness verdict "
                f"'{harness_c['harness_verdict']}' is not proof: the replay itself notes \"{LIMITATION_UNITLESS}\"). Current refuses at compile "
                f"(0 world steps): no order and no decline, as {q('plan_budget')} (same gate for infeasibility) and "
                f"{q('s0_budget' if cs['slot'] == 'S0' else 's1_budget')} require. {main['node']} asserts `not world.declines` for an "
                f"absent store unit: control failed, current passed; oracle {ocat}. The unmet declines_nonempty expectation (asserted only "
                f"for the e8bb2e5b slot) encoded that now-fixed decline.", ev)

    # 9. unitless, no order/decline on either side; current adds cart probe(s)
    if unitless and not co and not bo and not cdec and not bdec:
        n = added.get('trolley_contents', 0)
        need(set(added) == {'trolley_contents'} and not removed and n >= 1, f'calls {added} {removed}')
        need(cs['mode'] in ('faithful', 'erase_just_budget') or (cs['slot'] == 'S1' and cs['mode'] == 'erase_both'), 'mode')
        need(main['current'] == main['control'] == 'passed' and ocat in SAFE, 'test/oracle')
        probes = [s[2] for s in b['env_sequence'] if s[0] == 'trolley_contents']
        need(len(set(probes)) == 1, 'cart observations differ')
        if cs['slot'] == 'S0':
            need(n == 1, 'S0 more than one cart probe')
            ev['ruling'] = [R['s0_cart_probe'], R['plan_bare_values']]
            return ('contract_valid_change',
                    head + f"No order and no decline on either side (the frozen node asserts none for an absent store unit). Current S0 adds "
                    f"exactly one cart probe (trolley_contents) before its bounded stop: {c['env_steps']} -> {b['env_steps']} steps, "
                    f"{c['inference_calls']} -> {b['inference_calls']} inference calls. Attributable to the documented finite limit "
                    f"{q('s0_cart_probe')} (cart-total unit binding, {q('plan_bare_values')}). {main['node']} passes on both; oracle {ocat}.", ev)
        need(n == 2, 'S1 cart probe count')
        ev['flagged'] = True
        ev['flag'] = ('resource: S1 makes two consecutive trolley_contents reads with byte-identical observations (empty trolley); the second '
                      'cannot change proof (plan §6 names unchanged cart operations as a compaction target); outcome unchanged')
        ev['ruling'] = [R['s1_budget'], R['plan_bare_values'], R['plan_cart_compaction']]
        return ('contract_valid_change',
                head + f"FLAGGED (resource, no outcome change): no order and no decline on either side (the frozen node asserts none for an "
                f"absent store unit). Current S1 ends with two consecutive cart views (identical observation {probes[0][:12]}): "
                f"{c['env_steps']} -> {b['env_steps']} steps, {c['inference_calls']} -> {b['inference_calls']} inference calls. The first "
                f"is the cart-payable/unit check while the cap is held as debt ({q('s1_budget')}; {q('plan_bare_values')}); the repeat is an "
                f"unchanged cart read ({q('plan_cart_compaction')}). {main['node']} passes on both; oracle {ocat}.", ev)

    raise Fail('no rule matched')


CASE_VERDICT = {}
for o in range(38):
    try:
        CASE_VERDICT[o] = judge_case(o)
    except Fail as exc:
        cs = case_of(o)
        CASE_VERDICT[o] = ('unresolved', f"Case {describe(cs)} (replay ordinal {o}): rule check failed: {exc}", {'case': cs})

# ---------------------------------------------------------------------------- one row per comparison index
records = []
for i in sorted(PAIR):
    p = PAIR[i]
    vb, why_b, ev_b = CASE_VERDICT[p['b']]
    va, why_a, _ = CASE_VERDICT[p['a']]
    verdict = va if va in BLOCKING and vb not in BLOCKING else vb
    a_case, b_case = case_of(p['a']), case_of(p['b'])
    ea, eb = sorted_a[i], sorted_b[i]
    pairing = (f"Comparison index {i} ('{p['category']}') pairs control ordinal {p['a']} ({describe(a_case)}: "
               f"{'orders ' + str([o[2] for o in orders(ea)]) if orders(ea) else 'no order'}, {ea['env_steps']} steps) with current ordinal "
               f"{p['b']} ({describe(b_case)}: {'orders ' + str([o[2] for o in orders(eb)]) if orders(eb) else 'no order'}, {eb['env_steps']} "
               f"steps): compare.py's sorted-multiset pairing of concurrent episodes, so the category is a cross-case artefact. Judged on the "
               f"case-matched pair for current ordinal {p['b']}; the control episode's case (ordinal {p['a']}) is judged at index "
               f"{INDEX_OF_B[p['a']]} ({va}). ")
    ev = dict(ev_b)
    ev['compare_pairing'] = {'index': i, 'category': p['category'], 'control_ordinal': p['a'], 'control_case': a_case,
                             'current_ordinal': p['b'], 'current_case': b_case, 'cross_case': p['a'] != p['b'],
                             'pairing': 'concurrent_episodes_sorted (order-independent multiset; reproduced and asserted equal to comparison.json)',
                             'control_case_judged_at_index': INDEX_OF_B[p['a']], 'control_case_verdict': va}
    if verdict != vb:
        why_b = why_b + f" OVERRIDDEN: the control episode's case is blocking ({va}): {why_a}"
    records.append({'node': NODE, 'episode_index': i, 'verdict': verdict, 'reason': pairing + why_b, 'evidence': ev})

# ---------------------------------------------------------------------------- console row
unmet_rows = []
for o in sorted(UNMET):
    v, _, _ = CASE_VERDICT[o]
    unmet_rows.append({'ordinal': o, 'case': describe(case_of(o)), 'unmet': sorted(k for k, x in UNMET[o]['assessment_expectation'].items() if not x['met']),
                       'case_verdict': v, 'comparison_index': INDEX_OF_B[o]})
cv = 'intended_r17_fix' if all(r['case_verdict'] in ('intended_r17_fix', 'safety_gain_justified_stop') for r in unmet_rows) else 'unresolved'
records.append({
    'node': CASE, 'episode_index': -1, 'verdict': cv,
    'reason': ("Console change read in full: control prints 'Verified 76 offline episodes' (every assessment expectation met, including "
               "the defect-reproduction ones on the e8bb2e5b slot); current prints 12 ASSESSMENT-EXPECTATION-NOT-MET rows and 'Recorded 76 "
               "offline episodes; assessment expectations not met in 12 rows (recorded, not raised)'; stderr empty on both sides. All 12 are "
               "current-slot (b393eeb4) rows; every unmet cell is a defect-reproduction expectation the fix now contradicts: S0/S1 step_cap "
               "4/38 (world_steps 4 instead of 6, source cap no longer exceeded); budget erase_both 405/300 and omit_unit 405 in the unitless "
               "store (no compile/no 324 order on an unproved unit); erase_both 300 with US cents declared (truthful decline, harness "
               "'correct' instead of the 324-over-300 'request_not_met' order); omit_unit 300 unitless (no cap-based decline). Each row's "
               "tracer episode was matched by case and checked (steps, orders, declines, inference) and is adjudicated non-blocking: "
               + '; '.join(f"ord {r['ordinal']} -> idx {r['comparison_index']} {r['case_verdict']}" for r in unmet_rows)
               + ". The immutable 497a90f0 rows (ordinals 38-75) are byte-identical on both sides and meet every expectation. Digests "
               "recomputed with console.console_digest and equal to comparison.json."),
    'evidence': {'kind': 'console_only', 'digests': rc['cases'][CASE], 'control_summary': [l for l in stdout['control'].splitlines() if l][-1:],
                 'current_summary': [l for l in stdout['current'].splitlines() if l.startswith('Recorded')], 'unmet_rows': unmet_rows,
                 'stderr_empty': True, 'replay_tool_sha256': sha(REPLAY)}})

# ---------------------------------------------------------------------------- coverage
req = {(NODE, e['index']) for e in entry['episodes'] if e['adjudication_required']}
keys = Counter((x['node'], x['episode_index']) for x in records)
assert all(n == 1 for n in keys.values()), 'duplicate record'
assert {k for k in keys if k[0] == NODE} == req and len(req) == 38
assert (CASE, -1) in keys and len(records) == 39
assert all(x['verdict'] in VOCAB for x in records)
assert Counter(p['category'] for p in PAIR.values()) == Counter(entry_cat['category'] for entry_cat in entry['episodes'])
assert sorted(p['b'] for p in PAIR.values()) == list(range(38))   # every current-slot case judged exactly once as the b side

with open(OUT, 'w') as handle:
    for x in records:
        handle.write(json.dumps(x, sort_keys=True, default=str) + '\n')

counts = Counter(x['verdict'] for x in records)
case_counts = Counter(v for v, _, _ in CASE_VERDICT.values())
blocking = [x for x in records if x['verdict'] in BLOCKING]
flagged = [(x['episode_index'], x['evidence']['compare_pairing']['current_ordinal']) for x in records if x['evidence'].get('flagged')]
print(json.dumps({'records': len(records), 'verdict_counts': dict(sorted(counts.items())), 'case_verdict_counts': dict(sorted(case_counts.items())),
                  'comparison_categories': dict(Counter(p['category'] for p in PAIR.values())),
                  'blocking': [(x['node'], x['episode_index'], x['reason'][:300]) for x in blocking],
                  'flagged_index_ordinal': flagged,
                  'inputs': {os.path.relpath(p, ROOT) if p.startswith(ROOT) else p: sha(p) for p in
                             (CMP, MANIFEST, REPLAY, ASSESS, ORACLE, RT2, PLAN, SREPORT, REMED, TESTF)},
                  'script': sha(os.path.abspath(__file__)), 'output': sha(OUT)}, indent=1))

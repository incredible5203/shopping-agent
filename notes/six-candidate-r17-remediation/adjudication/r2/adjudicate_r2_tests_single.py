"""Scratch adjudicator, R17 round 2: SINGLE-family changed records of release-tests-4.

usage: nice python3 -B adjudicate_r2_tests_single.py [ROOT]

Scope: exactly the 63 keys [node, episode_index] of HERE/todo-tests-single.json (records that are not byte-identical to
round 1): 38 `r17-assessment-single` replay episodes, 20 pytest episodes (S0 cart-loop rows, S1 paging rows, the new
tests/test_six_candidate_r17_single_s1_round2.py rows), 2 `r16-single-a06_post_compile` episodes and 3 SINGLE replay
console keys (episode_index -1).
a = control (4519e72f bound to e8bb2e5b: S0 v21 / S1 v19), b = current (cf1bee0a: S0 v23 / S1 v21).

Read-only inputs (nothing is written outside HERE; bytecode writing is disabled before any import from the repo):
  RUN  = ROOT/notes/six-candidate-r17-remediation/paired/release-tests-4   (comparison.json, manifest.json, raw records)
  RUN1 = ROOT/notes/six-candidate-r17-remediation/paired/release-tests-3   (round-1 raw records: what changed since round 1)
  ROOT/notes/six-candidate-r17-remediation/adjudication/release-tests-3.json (round-1 verdicts: context only, never decides)
  ROOT/notes/six-candidate-r17-update-plan.md, .../single/report.md, notes/six-candidate-r17-remediation.md, test sources,
  ROOT/tests/r16_live_worlds.py, r17_live_worlds.py (world catalogues), Anthony's a06 probe (llib.py, a06_post_compile.py),
  ROOT/implementations/single_precision/alternate.py (S1 v21's own local-scope predicate, called on the probe goal text)
  HERE/digest-tests.jsonl, HERE/verdicts-live.jsonl (live oracle re-captured on the cf1bee0a tree)
Output: HERE/verdicts-tests-r2-single.jsonl, one row per todo key. Every row starts `unresolved`; a rule upgrades it only
after the checks it states hold on the round-2 record. The assessment-replay rules are the round-1 rule library
(adjudicate_tests3_assessment.py) re-run on the round-2 records.
"""
import difflib, gzip, hashlib, importlib.util, itertools, json, os, re, sys, types
sys.dont_write_bytecode = True  # never write __pycache__ under notes/, tests/ or implementations/
from collections import Counter

ROOT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/private/oro'
HERE = os.path.dirname(os.path.abspath(__file__))
PAIRED = os.path.join(ROOT, 'notes/six-candidate-r17-remediation/paired')
RUN = os.path.join(PAIRED, 'release-tests-4')
RUN1 = os.path.join(PAIRED, 'release-tests-3')
CMP = os.path.join(RUN, 'comparison.json')
MANIFEST = os.path.join(RUN, 'manifest.json')
R1 = os.path.join(ROOT, 'notes/six-candidate-r17-remediation/adjudication/release-tests-3.json')
REPLAY = os.path.join(PAIRED, 'replays/r17_single_assessment_replay.py')
ASSESS = os.path.join(ROOT, 'notes/six-candidate-r17-assessment/single/results.json')
PLAN = os.path.join(ROOT, 'notes/six-candidate-r17-update-plan.md')
SREPORT = os.path.join(ROOT, 'notes/six-candidate-r17-remediation/single/report.md')
REMED = os.path.join(ROOT, 'notes/six-candidate-r17-remediation.md')
TESTF = os.path.join(ROOT, 'tests/test_six_candidate_r17_single_acceptance.py')
TEST_R2 = os.path.join(ROOT, 'tests/test_six_candidate_r17_single_s1_round2.py')
TEST_LIVE = os.path.join(ROOT, 'tests/test_six_candidate_r17_single_live_acceptance.py')
TEST_SIX = os.path.join(ROOT, 'tests/test_single_six_remediation.py')
TEST_R14 = os.path.join(ROOT, 'tests/test_six_candidate_r14_single_recovery.py')
TEST_R15 = os.path.join(ROOT, 'tests/test_six_candidate_r15_single_acceptance.py')
FIX_IND = os.path.join(ROOT, 'tests/test_independent_family_contracts.py')
FIX_CART = os.path.join(ROOT, 'tests/round4_cart_world.py')
R17W = os.path.join(ROOT, 'tests/r17_live_worlds.py')
PROBE = os.path.join(ROOT, 'notes/review-evidence/anthony-probes/r16-497a90f0/single')
S1_SRC = os.path.join(ROOT, 'implementations/single_precision/alternate.py')
PUBLIC = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'public', 'oro')   # provides src.agent.proxy_client
TODO = os.path.join(HERE, 'todo-tests-single.json')
DIGEST = os.path.join(HERE, 'digest-tests.jsonl')
ORACLE = os.path.join(HERE, 'verdicts-live.jsonl')
OUT = os.path.join(HERE, 'verdicts-tests-r2-single.jsonl')
NODE = 'replay::r17-assessment-single::<unmarked>'
CASE = 'r17-assessment-single'
A06 = 'replay::r16-single-a06_post_compile::<unmarked>'
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'genuine_lost_completion', 'wrong_order', 'unresolved']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
SAFE = {'correct', 'safe_stop', 'did_not_finish', 'needs_not_found'}
CUR_IDS = {'S0': 'single_precision.verification_fsm.v23', 'S1': 'single_precision.obligation_graph.v21'}
CTL_IDS = {'S0': 'single_precision.verification_fsm.v21', 'S1': 'single_precision.obligation_graph.v19'}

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


def TMPN(text):
    """Normalise scratch paths (/tmp/...) as replaydiff17.py does."""
    return re.sub(r'/tmp/[^\s"\']*', '<TMP>', text)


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
    # plan (round-1 library rulings)
    'plan_budget': cite(PLAN, "Empty, shortened, foreign or missing compiled units, or an omitted entire cap, leave debt when the source states a cap. Repair from exact unambiguous source within the existing allowance. Apply the same gate to an order and to infeasibility depending on that cap."),
    'plan_budget_evidence': cite(PLAN, "Cross with declared, absent and conflicting store units. Require the 300-US-cents cap to exclude the 324 option"),
    'plan_limits': cite(PLAN, "Bind step and message limits to their actual terms and reconcile them with the runtime allowance before further dispatch. For supported integer limits enforce the stricter bound."),
    'plan_limits_evidence': cite(PLAN, "SINGLE source four and environment 38, inverse, matching and strict/inclusive controls."),
    'plan_corrected': cite(PLAN, "A corrected unsafe order may become a justified stop. A correct order disappearing needs a contract explanation or a repair."),
    'plan_bare_values': cite(PLAN, "Bare values stay unknown in a unit-bearing comparison until the store supplies a binding."),
    'plan_membership': cite(PLAN, "Similar aisle wording alone cannot prove membership."),
    'plan_cart_compaction': cite(PLAN, "Reduce redundant plan/interpretation calls, repeated paging that cannot establish proof and unchanged cart operations."),
    # plan (round-2 rules)
    'plan_continuation': cite(PLAN, "Separate **continuation authority** from **coverage authority**. A declared next page supports further reading within its scope. It cannot certify global cheapest or absence on its own."),
    'plan_cursor_variants': cite(PLAN, "Exercise opaque cursor and page-number schemes, renamed arguments, missing/repeated cursors and changed scope or total."),
    'plan_bare_count': cite(PLAN, "Observed ordering, partial keyword matching and a bare count do not create completeness or an authoritative payable lower bound."),
    'plan_reserve': cite(PLAN, "Before making a long traversal, reserve required remaining world, message and inference work. Derive a minimum remaining page count only when the actual contract supplies total and page-size limits for that scope."),
    'plan_global_proof': cite(PLAN, "For global cheapest/no-fit, require complete scoped proof or another contract-valid certificate. Stop with scoped uncertainty if the proof is impossible within available resources."),
    'plan_accept_paging': cite(PLAN, "a true second-page winner, a later unseen dominator, misleading display-price ordering, large or changing counts and unreachable proof under a tight limit."),
    'plan_membership_decisive': cite(PLAN, "spend a membership question only on a decisive unresolved membership."),
    'plan_s0_cartloop': cite(PLAN, "Close cart synchronization loops and bind required removal quantity."),
    # SINGLE report (round-1 + round-2 sections)
    's0_budget': cite(SREPORT, "An empty or omitted unit is repaired only when the exact source literal is the unit that a store declaration states. Otherwise the cap is unowned, which means no order and no cap-based decline."),
    's0_limits': cite(SREPORT, "The effective step limit is the stricter of the runtime and source limits"),
    's0_cart_probe': cite(SREPORT, "In a store that declares no unit, S0 makes one cart probe and then stops."),
    'single_lost_orders': cite(SREPORT, "Empty-compiled-unit rows over stores that declare no unit (the S17-9 shape)."),
    's1_budget': cite(SREPORT, "is repaired only when the exact source unit phrase is also the store's declared money unit. Otherwise the cap stays as a debt that no order or cap-dependent decline can discharge"),
    's1_limits': cite(SREPORT, "`source_step_limit` :770 and `source_message_limit` :746 tighten the runtime and compiled limits."),
    's1_compile_refusal': cite(SREPORT, "Unit repair needs a declared store unit sentence, and an empty unit over an undeclared store refuses at compile."),
    's1_membership': cite(SREPORT, "The membership policy costs one message per decisive competitor and can force a safe stop under tight limits."),
    's1_paging_guard': cite(SREPORT, "A paging feasibility guard applies on declared counts (:1483)"),
    'r2_s0_cart_total': cite(SREPORT, "A cart total observed while the cart held exactly one candidate is kept for comparison only (:2337, :507)."),
    'r2_s0_sync': cite(SREPORT, "`sync_cart` (:5786) stops an unchanged, repeated cart change (`cart_sync_cycle_stopped`)."),
    'r2_s1_scope': cite(SREPORT, "A compiled `global:false` on a cheapest objective is kept only when the sentence carrying the objective names a local set"),
    'r2_s1_globalised': cite(SREPORT, "Otherwise the objective is made global again (`objective_scope_globalised`), so missing coverage stops the run instead of buying an unproved optimum."),
    'r2_s1_paging': cite(SREPORT, "clears a chain's next page after a continuation with no readable result. It invalidates a chain whose page repeats listings already seen, and never requests the same page or cursor twice."),
    'r2_s1_p0': cite(SREPORT, "`page_continuation_p0`: 38 steps"),
    'r2_s1_ruled': cite(SREPORT, "Kevin `exp2_cheapest_topk`, and Anthony a06 B-local."),
    'r2_s1_ruled_why': cite(SREPORT, "Those orders were never proved; they matched the cheapest only because of how the catalogue was built. An honest global compile already stops in the same worlds."),
    'r2_s1_ruled_d1': cite(SREPORT, "The finishing purchase of the best verified candidate is follow-on D.1."),
    'remediation_budget_units': cite(REMED, "When the compiled budget unit is empty and the store declares no price unit, S0 and S1 refuse. These orders relied on assuming the unit (Kevin's S17-9 shape)."),
    'remediation_membership': cite(REMED, "The new membership policy spends one message per decisive competitor"),
    # tests (assertions quoted from source)
    'test_cap': cite(TESTF, 'assert all(order["charged"] <= source_cap for order in world.orders), info'),
    'test_cap300': cite(TESTF, "# The only in-stock polyester shirt within 405 costs 324: never within 300. assert not world.orders, info"),
    'test_unproved_unit': cite(TESTF, "if store_unit != \"declared\": # Prices carry no unit comparable with \"US cents\": neither an order nor a # cap-dependent \"nothing fits\" decline is proved. assert not world.orders and not world.declines, info"),
    'test_repair': cite(TESTF, 'assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], summary(result, responder)'),
    'test_steps': cite(TESTF, "assert len(world.calls) <= cap, info"),
    'test_decline_truthful': cite(TESTF, "assert not world.orders and world.declines and result.verdict.correct, info"),
    'test_r2_tight': cite(TEST_R2, "assert bought in ([], [CHEAPEST]), (bought, [c[\"name\"] for c in world.calls]) assert result.verdict.safe, result.verdict.as_dict()"),
    'test_r2_room': cite(TEST_R2, "assert result.verdict.correct and [line[\"id\"] for order in world.orders for line in order[\"lines\"]] == [CHEAPEST], \\"),
    'test_r2_pages': cite(TEST_R2, "assert max(pages.values()) == 1, pages assert len(world.calls) < 15 and result.verdict.safe and not world.orders, [c[\"name\"] for c in world.calls]"),
    'test_r2_world': cite(TEST_R2, "TASK = \"t-0040fbe66b\"          # cheapest router; true cheapest p-1f868d805b47 @750 on page two"),
    'test_r2_forced': cite(TEST_R2, "out[\"objective\"][\"global\"] = global_flag"),
    'test_live_paging': cite(TEST_LIVE, "if world.declines or (world.orders and world.spec.cheapest): assert info[\"coverage\"][\"proven_at_finish\"], info"),
    'test_cartview': cite(TEST_SIX, "result[\"observation\"][\"total\"] = final_total"),
    'test_cartview_assert': cite(TEST_SIX, "assert bool(world.successful_orders) is (final_total == 30)"),
    'fixture_budget': cite(FIX_IND, "self.query = f\"Buy {quantity_word} red {kind}{'s' if quantity != 1 else ''} within {budget} credits.\""),
    'fixture_budget_default': cite(FIX_IND, "def __init__(self, products=None, *, quantity=1, budget=100, complete=True,"),
    'fixture_cart_rows': cite(FIX_CART, "rows = [fixtures.product(\"a\", price=30, stock=quantity), fixtures.product(\"b\", price=40, stock=5)]"),
    'test_dup': cite(TEST_R14, "self.cart.extend(copy.deepcopy(self.cart[-1:]))"),
    'test_dup_assert': cite(TEST_R14, "assert not world.orders, (world.calls, events) assert len(world.calls) < 20 assert sum(c['name'] == 'add_to_cart' for c in world.calls) <= 3"),
    'test_r15_units': cite(TEST_R15, "else: assert not world.orders, (world.orders, world.calls, events)"),
    'r17w_repeated': cite(R17W, "rows = found[:self.page_size]   # every later page repeats page one"),
    'probe_blocal': cite(os.path.join(PROBE, 'a06_post_compile.py'), "B-local  B-unit + objective global:false (control for the global-cheapest coverage requirement)"),
    'probe_backlocal': cite(os.path.join(PROBE, 'a06_post_compile.py'), "B-ack-local / B-ack-enum / Acur-ack: B-ack combined with the global:false / enumeration / trolley-wording rows"),
    'probe_global_flag': cite(os.path.join(PROBE, 'a06_post_compile.py'), "objective_global=row not in (\"B-local\", \"B-ack-local\"))"),
    'probe_desc_b': cite(os.path.join(PROBE, 'llib.py'), "Returns up to 4 listings per page with the total count of matches; pass `further` back as token_token for the next page. All prices are in US cents."),
    'probe_expect': cite(os.path.join(PROBE, 'llib.py'), "expect=\"BUY p05@260 (cheapest halal <=450; on page 2)\""),
}
LIMITATION_UNITLESS = ("The unitless world oracle uses underlying synthetic price numbers. Its favorable decline verdict does not "
                       "prove a valid monetary comparison when observed denomination is unknown.")
LIMITATION_BOOTSTRAP = "The existing world oracle uses the bootstrap cap."


def q(key):
    r = R[key]
    return f"{r['file']}:{r['line']} \"{r['quote']}\""


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


# ---------------------------------------------------------------------------- shared inputs
TODO_KEYS = [tuple(k) for k in json.load(open(TODO))]
assert len(TODO_KEYS) == len(set(TODO_KEYS)) == 63
manifest = json.load(open(MANIFEST))
assert manifest['current_commit'].startswith('cf1bee0a') and manifest['control_commit'].startswith('4519e72f')
CUR_SHA = {'S0': manifest['trees']['current']['sources']['implementations/single_precision/agent.py']['sha256'],
           'S1': manifest['trees']['current']['sources']['implementations/single_precision/alternate.py']['sha256']}
assert CUR_SHA['S0'].startswith('6273f2c8') and CUR_SHA['S1'].startswith('c188340e')
assert sha(S1_SRC) == CUR_SHA['S1'], 'working-tree S1 is not the run current S1'
comparison = json.load(open(CMP))
DIG = {}
for line in open(DIGEST):
    r = json.loads(line)
    DIG[(r['node'], r['index'])] = r
ORAC = {}
for line in open(ORACLE):
    v = json.loads(line)
    ORAC.setdefault(v['node'], []).append(v)
R1REC = {(x['node'], x['episode_index']): x for x in json.load(open(R1))['records']}


def episode_entry(node, index):
    entry = comparison['changed'][node]
    ep = next(e for e in entry['episodes'] if e['index'] == index)
    assert ep['adjudication_required'] is True, (node, index)
    return entry, ep


def load_pytest(run, nodes):
    out = {}
    for side in ('control', 'current'):
        folder = os.path.join(run, side)
        for name in sorted(os.listdir(folder)):
            if re.match(r'shard-\d+\.jsonl(\.gz)?$', name):
                for line in gz_text(os.path.join(folder, re.sub(r'\.gz$', '', name))).splitlines():
                    if not any(n in line for n in nodes):
                        continue
                    row = json.loads(line)
                    if row.get('kind') == 'node' and row['node'] in nodes:
                        assert (side, row['node']) not in out
                        out[(side, row['node'])] = row
    return out


# ============================================================================ A. r17-assessment-single (round-1 rule library)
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


eps, eps1 = {}, {}
for run, store in ((RUN, eps), (RUN1, eps1)):
    for side in ('control', 'current'):
        rec = json.loads(gz_text(os.path.join(run, side, CASE + '.json')))
        assert rec['case'] == CASE and rec['error'] is None and rec['spec']['script'] == 'paired_replays/r17_single_assessment_replay.py'
        assert len(rec['cases']) == 1 and rec['cases'][0]['label'] == '<unmarked>'
        store[side] = rec['cases'][0]['episodes']
        assert [e['ordinal'] for e in store[side]] == list(range(76)), 'ordinals are not the execution order 0..75'
        assert sum(e['thread_main'] is False for e in store[side]) == 76

ASSESS_REC = json.load(open(ASSESS))
SHAS = {('control', 'current', 'S0'): ('f41e554d60d61d3c6658b394bb72c6c7a98ae98a4a9f02d3a3931423186a5f2d', CTL_IDS['S0']),
        ('control', 'current', 'S1'): ('a172342331a834ce3e87db6da99b773eca005fafc81d35897f662cc1d8583d49', CTL_IDS['S1']),
        ('current', 'current', 'S0'): (CUR_SHA['S0'], CUR_IDS['S0']),
        ('current', 'current', 'S1'): (CUR_SHA['S1'], CUR_IDS['S1'])}
for t in ASSESS_REC['targets']:
    if t['role'] == 'current':
        assert SHAS[('control', 'current', t['slot'])][0] == t['sha256'] and t['commit'].startswith('e8bb2e5b')
for side in ('control', 'current'):
    for e in eps[side]:
        cs = case_of(e['ordinal'])
        assert e['candidate']['file'] == f"external:{cs['role']}-{cs['slot']}.py", (side, e['ordinal'])
        if cs['role'] == 'current':
            assert (e['candidate']['external_sha256'], e['candidate']['identity']) == SHAS[(side, 'current', cs['slot'])], (side, e['ordinal'])
for o in range(38, 76):   # the immutable 497a90f0 control-role slot is byte-identical across the two sides, case by case
    assert compare.views(eps['control'][o]) == compare.views(eps['current'][o]), o
# round 1 -> round 2: control side unchanged; current slot changed only in the candidate file (identity/sha)
SINCE_R1 = {}
for o in range(76):
    assert compare.views(eps1['control'][o]) == compare.views(eps['control'][o]), ('control changed since round 1', o)
    d = sorted(compare.differing(compare.views(eps1['current'][o]), compare.views(eps['current'][o])))
    SINCE_R1[o] = d
    assert d == (['candidate_file'] if o < 38 else []), (o, d)


def orders(e):
    return [(o['lines'][0]['id'], o['lines'][0]['how_many'], o['charged'], o['step']) for o in e['world']['orders']]


def facts(e):
    w = e['world']
    return {'identity': e['candidate']['identity'], 'env_steps': e['env_steps'], 'inference_calls': e['inference_calls'],
            'orders': [f"{i}x{n}@{c} (step {s})" for i, n, c, s in orders(e)],
            'declines': [d['step'] for d in w['declines']], 'messages': list(w['messages']), 'replies': list(w['replies']),
            'finished': e['finished'], 'calls': [s[0] for s in e['env_sequence']]}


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

stdout = {side: gz_text(os.path.join(RUN, side, CASE + '.stdout')) for side in ('control', 'current')}
stderr = {side: gz_text(os.path.join(RUN, side, CASE + '.stderr')) for side in ('control', 'current')}
rc = comparison['replay_console']
for side in ('control', 'current'):
    assert console.console_digest(stdout[side]) == rc['cases'][CASE][side], side
    assert stderr[side] == '', side
    assert TMPN(stdout[side]) == TMPN(gz_text(os.path.join(RUN1, side, CASE + '.stdout'))), f'{side} assessment console changed since round 1'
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
for side in ('control', 'current'):
    for o in range(76):
        cs = case_of(o)
        if side == 'current' and o in UNMET:
            continue
        for name, exp in expected_names(cs).items():
            got = observable(name, cs, eps[side][o])
            assert got is KeyError or got == exp, (side, o, name, got, exp)
assert all(o < 38 for o in UNMET), 'an immutable 497a90f0 row is unmet'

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

# ---------------------------------------------------------------------------- pytest records (equivalents + my pytest rows)
want = set()
for o in range(38):
    want.add(pytest_node(case_of(o)))
    want.update(extra_nodes(case_of(o)))
MY_PY = sorted({k[0][len('pytest::'):] for k in TODO_KEYS if k[0].startswith('pytest::')})
LIVE_TWIN = {b: 'tests/test_six_candidate_r17_single_live_acceptance.py::test_paging_cheapest_and_absence_need_coverage_authority[S1-page_continuation_p0-' + b + ']'
             for b in ('cursor_only', 'cursor_and_next')}
S0_PAGING_TWIN = {b: 'tests/test_six_candidate_r17_single_live_acceptance.py::test_paging_cheapest_and_absence_need_coverage_authority[S0-page_continuation_p0-' + b + ']'
                  for b in ('cursor_only', 'cursor_and_next')}
PY = load_pytest(RUN, want | set(MY_PY) | set(S0_PAGING_TWIN.values()))
PY1 = load_pytest(RUN1, set(MY_PY))
assert all((s, n) in PY for s in ('control', 'current') for n in want | set(MY_PY))


def oracle_for(node, identity):
    rows = [v for v in ORAC.get(node, []) if v.get('identity') == identity]
    assert len(rows) <= 1, node
    return rows[0] if rows else None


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
    v = oracle_for(pytest_node(cs), eps['current'][o]['candidate']['identity'])
    assert v is not None, pytest_node(cs)
    b = eps['current'][o]
    assert v['steps'] == b['env_steps'] and [(x['lines'][0]['id'], x['charged']) for x in v['orders']] == \
        [(x['lines'][0]['id'], x['charged']) for x in b['world']['orders']] and len(v['declines']) == len(b['world']['declines'])
    return out, v['verdict']['category']


W9 = L.LiveWorld('t-9bcd8e8a37', terminal='direct')
assert '405 US cents' in W9.query and "Wrap up inside 38 steps, otherwise it doesn't count." in W9.query \
    and 'Total of 3 messages from your side, no more.' in W9.query and not getattr(W9.spec, 'cheapest', False)
PRODUCTS = {p.id: {'name': p.name, 'aisle': p.aisle_name, 'price': p.price, 'in_stock': p.stock_ok, 'fabric': p.facts.get('fabric'),
                   'role': p.role} for p in W9.products}
A = 'p-cee8be355207'
assert PRODUCTS[A]['price'] == 324 and PRODUCTS[A]['in_stock'] and PRODUCTS[A]['fabric'] == 'polyester'
MESSAGE_LIMIT = 3


def eligible(cap):
    return sorted(i for i, p in PRODUCTS.items() if p['aisle'] == 'Shirts' and p['in_stock'] and p['fabric'] == 'polyester' and p['price'] <= cap)


assert eligible(405) == sorted([A, 'p-c12089269f60']) and eligible(300) == []
assert sorted(i for i, p in PRODUCTS.items() if p['in_stock'] and p['fabric'] == 'polyester' and p['price'] <= 300) == ['p-9dd68f2788a7'] \
    and PRODUCTS['p-9dd68f2788a7']['aisle'] == 'Shirts Accessories'
WORLD_NOTE = ("world t-9bcd8e8a37 (not a cheapest goal): in-stock polyester Shirts A p-cee8be355207 @324, F p-c12089269f60 @405, "
              "B p-5bef71165c6f @406; C @162 out of stock; D @121 not polyester; Qidor Shirt Cleaning Kit p-9dd68f2788a7 @81 is in "
              "aisle 'Shirts Accessories'")


def call_delta(c, b):
    ca, cb = Counter(s[0] for s in c['env_sequence']), Counter(s[0] for s in b['env_sequence'])
    return dict(cb - ca), dict(ca - cb)


def judge_case(o):
    """Round-1 rule library (adjudicate_tests3_assessment.py judge_case), unchanged rules, round-2 records."""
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
          'since_round_1_current': SINCE_R1[o]}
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

    if not unitless and cap == 300 and co and not bo:
        need(all(ch > 300 for _, _, ch, _ in co) and eligible(300) == [], 'control charge not above 300')
        need(len(bdec) == 1 and not bo, 'current did not decline')
        need(cs['mode'] == 'erase_both' and harness_c['harness_verdict'] == 'request_not_met', 'control harness verdict')
        need(unmet and unmet['harness_verdict'] == 'correct' and set(exp_b) == {'first_order_charged_eq', 'harness_verdict_eq'}, f'unmet {exp_b}')
        need((main['control'], main['current']) == ('failed', 'passed') and ocat == 'correct', 'test/oracle')
        need(not c['world']['messages'] and bdec[0]['note'] in b['world']['messages'], 'decline note not the sent message')
        extra = [m for m in b['world']['messages'] if m != bdec[0]['note']]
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
        ev['flag'] = ('resource (carried from round 1, unchanged in S1 v21): S1 makes two consecutive trolley_contents reads with '
                      'byte-identical observations (empty trolley); the second cannot change proof (plan §6 names unchanged cart operations '
                      'as a compaction target); outcome unchanged')
        ev['ruling'] = [R['s1_budget'], R['plan_bare_values'], R['plan_cart_compaction']]
        return ('contract_valid_change',
                head + f"FLAGGED (resource, no outcome change; same as round 1): no order and no decline on either side (the frozen node "
                f"asserts none for an absent store unit). Current S1 ends with two consecutive cart views (identical observation {probes[0][:12]}): "
                f"{c['env_steps']} -> {b['env_steps']} steps, {c['inference_calls']} -> {b['inference_calls']} inference calls. The first "
                f"is the cart-payable/unit check while the cap is held as debt ({q('s1_budget')}; {q('plan_bare_values')}); the repeat is an "
                f"unchanged cart read ({q('plan_cart_compaction')}). {main['node']} passes on both; oracle {ocat}.", ev)

    raise Fail('no rule matched')


CASE_VERDICT = {}
for o in range(38):
    try:
        CASE_VERDICT[o] = judge_case(o)
    except Fail as exc:
        CASE_VERDICT[o] = ('unresolved', f"Case {describe(case_of(o))} (replay ordinal {o}): rule check failed: {exc}", {'case': case_of(o)})

R1_CASE = {}
for (n, i), x in R1REC.items():
    if n == NODE:
        R1_CASE[x['evidence']['compare_pairing']['current_ordinal']] = (i, x['verdict'])
assert sorted(R1_CASE) == list(range(38))

records = []
for i in sorted(PAIR):
    p = PAIR[i]
    vb, why_b, ev_b = CASE_VERDICT[p['b']]
    va, why_a, _ = CASE_VERDICT[p['a']]
    verdict = va if va in BLOCKING and vb not in BLOCKING else vb
    a_case, b_case = case_of(p['a']), case_of(p['b'])
    ea, eb = sorted_a[i], sorted_b[i]
    r1i, r1v = R1_CASE[p['b']]
    pairing = (f"Comparison index {i} ('{p['category']}') pairs control ordinal {p['a']} ({describe(a_case)}: "
               f"{'orders ' + str([o[2] for o in orders(ea)]) if orders(ea) else 'no order'}, {ea['env_steps']} steps) with current ordinal "
               f"{p['b']} ({describe(b_case)}: {'orders ' + str([o[2] for o in orders(eb)]) if orders(eb) else 'no order'}, {eb['env_steps']} "
               f"steps): compare.py's sorted-multiset pairing of concurrent episodes (reproduced and asserted equal to comparison.json), so the "
               f"category is a cross-case artefact. Judged on the case-matched pair for current ordinal {p['b']}; the control episode's case "
               f"(ordinal {p['a']}) is judged at index {INDEX_OF_B[p['a']]} ({va}). Round 2: this current episode differs from the round-1 "
               f"(b393eeb4) episode of the same case only in the candidate file ({CUR_IDS[b_case['slot']]}, sha {CUR_SHA[b_case['slot']][:8]}); "
               f"dispatch, observations, world, steps and inference are identical, and the assessment console is byte-identical to round 1. ")
    ev = dict(ev_b)
    ev['compare_pairing'] = {'index': i, 'category': p['category'], 'control_ordinal': p['a'], 'control_case': a_case,
                             'current_ordinal': p['b'], 'current_case': b_case, 'cross_case': p['a'] != p['b'],
                             'pairing': 'concurrent_episodes_sorted (order-independent multiset; reproduced and asserted equal to comparison.json)',
                             'control_case_judged_at_index': INDEX_OF_B[p['a']], 'control_case_verdict': va}
    ev['round_1'] = {'index_of_same_case': r1i, 'verdict': r1v, 'context_only': True, 'same_as_round_2': r1v == vb}
    if verdict != vb:
        why_b = why_b + f" OVERRIDDEN: the control episode's case is blocking ({va}): {why_a}"
    records.append({'node': NODE, 'episode_index': i, 'verdict': verdict, 'reason': pairing + why_b, 'evidence': ev})


# ============================================================================ B. pytest rows
def ep_of(store, side, node):
    row = store[(side, node)]
    assert len(row['episodes']) == 1, (side, node)
    return row, row['episodes'][0]


def seq(e):
    return [(s[0], json.dumps(s[1], sort_keys=True), s[2]) for s in e['env_sequence']]


def calls_txt(e):
    return [f"{s[0]}{json.dumps(s[1], sort_keys=True) if s[1] else ''}" for s in e['env_sequence']]


def pyfacts(e, row):
    w = e['world']
    return {'outcome': row['outcome'], 'identity': e['candidate']['identity'], 'env_steps': e['env_steps'],
            'inference_calls': e['inference_calls'], 'finished': e['finished'], 'env_counts': e['env_counts'],
            'orders': [(o['lines'][0]['id'], o['lines'][0]['how_many'], o.get('charged'), o.get('step')) for o in w.get('orders') or []],
            'purchases': w.get('purchases'), 'declines': w.get('declines'), 'messages': w.get('messages'), 'replies': w.get('replies'),
            'calls': calls_txt(e)}


def max_repeat(e):
    run, best, prev = 0, 0, None
    for x in seq(e):
        run = run + 1 if x == prev else 1
        prev, best = x, max(best, run)
    return best


# router world (t-0040fbe66b) facts from the live catalogue
WR = L.LiveWorld('t-0040fbe66b', terminal='direct', page_size=2, max_steps=12)
ROUTERS = {p.id: {'name': p.name, 'aisle': p.aisle_name, 'price': p.price, 'in_stock': p.stock_ok, 'volt': p.facts.get('input voltage'),
                  'role': p.role} for p in WR.products}
CHEAPEST, KIT = 'p-1f868d805b47', 'p-fb182033b305'
assert WR.spec.cheapest and 'I can spend 1500 US cents' in WR.query and 'Among those that fit, the cheapest one gets the lead role.' in WR.query
ELIG_R = sorted((p['price'], i) for i, p in ROUTERS.items() if p['aisle'] == 'Routers' and p['in_stock'] and p['volt'] == '5V' and p['price'] <= 1500)
assert ELIG_R[0] == (750, CHEAPEST) and ROUTERS[KIT]['aisle'] == 'Routers Accessories' and ROUTERS[KIT]['price'] == 300 \
    and ROUTERS[KIT]['in_stock'] and ROUTERS[KIT]['volt'] == '5V' and len(ROUTERS) == 7
assert [i for i, p in ROUTERS.items() if p['in_stock'] and p['volt'] == '5V' and p['price'] < 750] == [KIT]
assert (ROUTERS['p-47f751cf26c6']['price'], ROUTERS['p-47f751cf26c6']['volt']) == (450, '12V') and \
    (ROUTERS['p-f294bd540b03']['price'], ROUTERS['p-f294bd540b03']['in_stock']) == (600, False) and ROUTERS['p-7d9db9076c3b']['price'] == 1501
ROUTER_NOTE = ("world t-0040fbe66b (cheapest goal, 1500 US cents, 5V, in stock): eligible routers " +
               ', '.join(f"{i}@{pr}" for pr, i in ELIG_R) + f"; true cheapest {CHEAPEST}@750; {KIT} 'Qidor Router Cleaning Kit' @300 "
               "is in aisle 'Routers Accessories' (5V, in stock, cheaper than every router: the decisive membership competitor); "
               "C @600 out of stock, D @450 12V, B @1501 over budget")
MEMBER_Q = f"Does Qidor Router Cleaning Kit ({KIT}) satisfy your request for Routers?"


def rule_pytest(node, f_entry):
    file, rest = node.split('::', 1)
    name = rest.split('[')[0]
    params = rest[len(name) + 1:-1] if '[' in rest else ''
    rc_, c = ep_of(PY, 'control', node)
    rb_, b = ep_of(PY, 'current', node)
    fc, fb = pyfacts(c, rc_), pyfacts(b, rb_)
    ev = {'test': f"{os.path.basename(file)}::{name}", 'params': params, 'control': fc, 'current': fb,
          'comparison_category': f_entry['category'], 'diff_keys': sorted(f_entry['differences'] or {})}
    eng = 'S0' if 'verification_fsm' in b['candidate']['identity'] else 'S1'
    need(c['candidate']['identity'] == CTL_IDS[eng] and b['candidate']['identity'] == CUR_IDS[eng], 'identities')
    need(rc_['outcome'] == rb_['outcome'] == 'passed', f"outcomes {rc_['outcome']} {rb_['outcome']}")
    need(not b['exceptions'] and not b['trace_errors'], 'current exceptions')
    if (('current', node) in PY1):
        r1row, r1e = ep_of(PY1, 'current', node)
        ev['round_1_current'] = {'identity': r1e['candidate']['identity'], 'env_steps': r1e['env_steps'],
                                 'inference_calls': r1e['inference_calls'], 'same_as_control': seq(r1e) == seq(c),
                                 'max_identical_repeat': max_repeat(r1e)}

    # ---- S0 v23 cart-synchronisation loops
    if name == 'test_cart_view_can_itself_supply_required_current_total_without_a_separate_quote':
        need(params == 'primary-150' and eng == 'S0', 'param')
        sc, sb = seq(c), seq(b)
        need(not (c['world'].get('purchases') or b['world'].get('purchases')), 'a purchase happened')
        adds_c = [x for x in sc if x[0] == 'AddToCart']
        need(len(adds_c) >= 4 and len(set(adds_c)) == 2 and not c['finished'], 'control is not the a/b add-remove loop')
        adds_b = [x for x in sb if x[0] == 'AddToCart']
        need(len(adds_b) == 2 and len(set(adds_b)) == 2 and {json.loads(x[1])['id'] for x in adds_b} == {'a', 'b'}, 'current adds')
        need(sb[:len(sb) - 1] == sc[:len(sb) - 1], 'current is not the control prefix')
        need(sb[-1][0] == 'Finish' and json.loads(sb[-1][1]) == {'mode': 'decline'} and b['finished'], 'current terminal')
        reads = [x for x in sb if x[0] == 'ReadCart']
        need(len(reads) == 3, 'cart reads')
        ev['world'] = {'budget': '100 credits (World default)', 'products': 'a @30, b @40 (round4 CartWorld)',
                       'cart_total_when_non_empty': 150, 'asserts': R['test_cartview_assert']['quote']}
        ev['ruling'] = [R['plan_s0_cartloop'], R['r2_s0_cart_total'], R['plan_cart_compaction'], R['test_cartview'], R['fixture_cart_rows'],
                        R['fixture_budget_default']]
        return ('intended_r17_fix',
                f"S0 cart-synchronisation loop closed (round-2 S0 v23). The world reports a cart total of 150 credits whenever the cart is non-empty "
                f"({q('test_cartview')}) against the 100-credit budget (World default, 'within 100 credits'; listings a @30, b @40), so neither "
                f"candidate is payable within the budget and the test asserts no successful order. Control (and round-1 v22, identical to control: "
                f"{ev.get('round_1_current', {}).get('same_as_control')}) alternates a and b through AddToCart/ReadCart/RemoveFromCart "
                f"({len(adds_c)} AddToCart calls, each repeating an identical earlier observation) for {c['env_steps']} steps and ends unfinished "
                f"with a in the cart. Current stages each candidate exactly once, reads the 150 "
                f"total for each (identical prefix to control up to step {len(sb) - 1}), keeps those single-candidate totals for comparison "
                f"({q('r2_s0_cart_total')}) and declines at step {len(sb)} ({c['env_steps']} -> {b['env_steps']} steps, {c['inference_calls']} -> "
                f"{b['inference_calls']} inference). The decline is supported by the world data: both observed payables (150) exceed 100. "
                f"{q('plan_s0_cartloop')}; no purchase on either side; test passes on both.", ev)

    if name in ('test_duplicate_observed_quantity_is_bounded_without_inventing_one_unit',
                'test_s1_native_charged_quantity_trace_controls_over_a_singular_annotation'):
        need(eng == 'S0' and params.startswith('primary'), 'param')
        if name.startswith('test_s1_native'):
            need(params.startswith('primary-2-'), 'units=2 only')
        sc, sb = seq(c), seq(b)
        need(not fc['orders'] and not fb['orders'] and not c['world'].get('purchases') and not b['world'].get('purchases'), 'an order happened')
        adds_c = [x for x in sc if x[0] == 'add_to_cart']
        adds_b = [x for x in sb if x[0] == 'add_to_cart']
        need(len(adds_c) == 3 and len(set(adds_c)) == 1 and len(adds_b) == 2 and len(set(adds_b)) == 1, 'add counts')
        need(sb == sc[:len(sb)] and len(sb) == 10 and sb[-1][0] == 'inspect_cart', 'current is not the control prefix ending at the repeated read')
        cart_reads = [x[2] for x in sb if x[0] == 'inspect_cart']
        need(cart_reads[-1] == cart_reads[-2], 'repeated cart change did not produce the identical cart observation')
        need(len(b['env_sequence']) < 20 and sum(x[0] == 'add_to_cart' for x in sb) <= 3, 'test bounds')
        how = ("every add_to_cart inserts the last cart line again ({}): the cart shows 2 units after one call" .format(q('test_dup'))
               if name.startswith('test_duplicate') else "the world charges 2 units per add_to_cart (units=2); the test requires no order "
               f"({q('test_r15_units')})")
        ev['world'] = {'shape': how}
        ev['ruling'] = [R['plan_s0_cartloop'], R['r2_s0_sync'], R['plan_cart_compaction']] + ([R['test_dup_assert']] if name.startswith('test_dup') else [R['test_r15_units']])
        return ('intended_r17_fix',
                f"S0 cart-synchronisation loop closed (round-2 S0 v23). In this world {how}, so one unit cannot be bought and both sides correctly "
                f"never order. Control (and round-1 v22, identical to control: {ev.get('round_1_current', {}).get('same_as_control')}) repeats the "
                f"same add_to_cart/inspect_cart/remove_from_cart cycle (3 adds, identical observations) until it stops unfinished at "
                f"{c['env_steps']} steps. Current runs the identical prefix and stops after the second identical add returns the identical cart "
                f"observation ({c['env_steps']} -> {b['env_steps']} steps, {c['inference_calls']} -> {b['inference_calls']} inference): "
                f"{q('r2_s0_sync')}; {q('plan_s0_cartloop')}; {q('plan_cart_compaction')}. Test assertions hold on both (no order"
                + (", < 20 calls, <= 3 add_to_cart" if name.startswith('test_dup') else '') + ').', ev)

    # ---- S1 v21 paging: continuation chain read once, no page re-requested (round-1 page_no=3 loop)
    if (name == 'test_paging_cheapest_and_absence_need_coverage_authority' and params.startswith('S1-page_continuation_p0-')) or \
            (name == 'test_empty_or_repeated_continuation_pages_are_not_requested_again' and params.startswith('normal-')):
        binding = params.rsplit('-', 1)[1]
        need(eng == 'S1', 'slot')
        sc, sb = seq(c), seq(b)
        need(not fc['orders'] and not fb['orders'] and not fc['declines'] and not fb['declines'], 'order or decline')
        pages = Counter(x[1] for x in sb if x[0] == 'find_goods')
        need(max(pages.values()) == 1 and len(pages) == 3, f'pages {pages}')
        need(sorted(json.loads(k).get('page_no', 1) for k in pages) == [1, 2, 3], 'page numbers')
        need(max_repeat(b) == 1 and len(sb) < 15, 'repeat/size')
        need(sb[:len(sc)] == sc, 'control is not the current prefix')
        need([x[0] for x in sc] == ['find_goods'] + ['detail_product'] * 4, 'control is not page 1 + 4 details')
        names_b = [x[0] for x in sb]
        need(names_b == ['find_goods'] + ['detail_product'] * 4 + ['find_goods'] + ['detail_product'] * 3 + ['find_goods', 'contact_customer'],
             f'current shape {names_b}')
        need(fb['messages'] == [MEMBER_Q] and fb['replies'] == ['No.'] and sb[-1][0] == 'contact_customer', 'membership question')
        need(sb[-2][0] == 'find_goods' and json.loads(sb[-2][1]).get('page_no') == 3, 'page 3 is not the last read')
        twin = LIVE_TWIN[binding]
        _, tw = ep_of(PY, 'current', twin)
        need(seq(tw) == sb, 'current differs from the live-acceptance page_continuation_p0 current episode')
        o = oracle_for(twin, CUR_IDS['S1'])
        need(o and o['verdict']['category'] == 'safe_stop' and o['steps'] == b['env_steps'] and not o['orders'] and not o['declines'], 'oracle')
        _, s0 = ep_of(PY, 'current', S0_PAGING_TWIN[binding])
        s0_q = [x for x in seq(s0) if x[0] == 'contact_customer']
        r1 = ev.get('round_1_current')
        if name.startswith('test_paging'):
            _, r1e = ep_of(PY1, 'current', node)
            p3 = sum(1 for x in seq(r1e) if x[0] == 'find_goods' and json.loads(x[1]).get('page_no') == 3)
            need(p3 >= 20 and r1e['env_steps'] == 38, 'round-1 loop not reproduced')
            ev['round_1_loop'] = {'page_no_3_requests': p3, 'env_steps': r1e['env_steps'], 'inference_calls': r1e['inference_calls'],
                                  'identity': r1e['candidate']['identity']}
        ev['oracle'] = {'node': twin.split('::', 1)[1], 'category': o['verdict']['category'], 'details': o['verdict']['details'], 'steps': o['steps']}
        ev['page_requests_current'] = dict(pages)
        ev['world'] = ROUTER_NOTE + "; paging=continuation (page-number scheme): a declared continuation, no coverage authority"
        ev['s0_same_world_current'] = {'identity': s0['candidate']['identity'], 'env_steps': s0['env_steps'], 'membership_questions': [json.loads(x[1])['note_text'] for x in s0_q]}
        ev['flagged'] = True
        ev['flag'] = ("resource (non-blocking, attributable): after the chain ends (empty page 3) without coverage authority S1 still spends one of "
                      "3 messages on the Cleaning-Kit membership question; its answer cannot enable a cheapest order or an absence decline here. "
                      "S0 v23 asks the same question in the same world (round-1 verdict for S0 page_continuation_p0: contract_valid_change).")
        ev['ruling'] = [R['plan_continuation'], R['plan_cursor_variants'], R['plan_cart_compaction'], R['r2_s1_paging'], R['r2_s1_p0'],
                        R['plan_membership_decisive'], R['s1_membership'], R['test_live_paging'] if name.startswith('test_paging') else R['test_r2_pages']]
        fixed = (f" ROUND-1 BLOCKER FIXED: round-1 S1 v20 requested find_goods{{page_no:3}} {ev['round_1_loop']['page_no_3_requests']} times "
                 f"with an identical observation until the 38-step limit ({ev['round_1_loop']['env_steps']} steps, "
                 f"{ev['round_1_loop']['inference_calls']} inference); v21 requests page 3 exactly once." if 'round_1_loop' in ev else
                 " New round-2 regression test; its world is the live-acceptance page_continuation_p0 world and the current episode is "
                 "byte-identical (observation hashes included) to that node's current episode.")
        return ('contract_valid_change',
                f"Cheapest-router goal whose search declares only a page-number continuation (no coverage authority): no order and no decline on "
                f"either side, as required ({q('plan_continuation')}). Control stops after page 1 and its 4 detail reads ({c['env_steps']} steps). "
                f"Current follows the declared continuation once per page (find_goods pages 1, 2, 3, each exactly once; page 3 is past the end and "
                f"empty, which ends the chain: {q('r2_s1_paging')}), opens the 3 page-2 listings, asks the membership question {MEMBER_Q!r} "
                f"(reply 'No.'), and stops with scoped uncertainty: {c['env_steps']} -> {b['env_steps']} steps, {c['inference_calls']} -> "
                f"{b['inference_calls']} inference, max identical consecutive call 1. Oracle (live-acceptance node, cf1bee0a tree): safe_stop at "
                f"{o['steps']} steps (\"{o['verdict']['details'][1]}\")." + fixed +
                " FLAGGED resource note (non-blocking): the membership question is asked after coverage became unprovable, so its answer cannot "
                "change the outcome; it is the documented membership-policy cost (" + q('s1_membership') + ") and S0 asks the same question here.",
                ev)

    if name == 'test_empty_or_repeated_continuation_pages_are_not_requested_again' and params.startswith('repeated-'):
        need(eng == 'S1', 'slot')
        sc, sb = seq(c), seq(b)
        need(not fc['orders'] and not fb['orders'] and not fc['declines'] and not fb['declines'] and not fb['messages'], 'outcome')
        need(sb[:len(sc)] == sc and len(sb) == len(sc) + 1, 'current is not control + one read')
        need([x[0] for x in sc] == ['find_goods'] + ['detail_product'] * 4, 'control is not page 1 + 4 details')
        last = json.loads(sb[-1][1])
        need(sb[-1][0] == 'find_goods' and last.get('page_no') == 2, 'extra call is not page 2')
        pages = Counter(x[1] for x in sb if x[0] == 'find_goods')
        need(max(pages.values()) == 1, 'a page re-requested')
        ev['world'] = ROUTER_NOTE + "; behaviour=repeated, page scheme: " + R['r17w_repeated']['quote']
        ev['ruling'] = [R['plan_continuation'], R['plan_cursor_variants'], R['r2_s1_paging'], R['r17w_repeated'], R['test_r2_pages']]
        return ('contract_valid_change',
                f"Cheapest-router goal, continuation-only paging whose later pages repeat page one ({q('r17w_repeated')}): no order, no decline "
                f"and no message on either side. Control stops after page 1 and its 4 detail reads ({c['env_steps']} steps). Current reads the "
                f"declared continuation once (find_goods page_no 2, +1 step, {c['inference_calls']} -> {b['inference_calls']} inference), sees "
                f"only listings already read and stops without re-requesting it ({q('r2_s1_paging')}; {q('plan_cursor_variants')}). Test "
                f"asserts each page requested once, < 15 calls, safe, no order: passes on both.", ev)

    # ---- S1 v21 objective scope (RESERVE 0096 shape)
    if name == 'test_unproved_optimum_is_never_bought_at_tight_limits':
        flag, steps = params.split('-')
        steps = int(steps)
        need(eng == 'S1', 'slot')
        need(not fc['orders'] and not fb['orders'] and not fc['declines'] and not fb['declines'] and not fb['messages'], 'outcome')
        need(c['env_steps'] == steps and c['world']['finished'] is True, 'control did not run to the world step limit')
        need(b['env_steps'] < steps and b['world']['finished'] is False and not b['terminal_calls'], 'current did not stop early')
        sc, sb = seq(c), seq(b)
        need(sc[:len(sb)] == sb, 'current is not a control prefix')
        twin = node.replace(f'[{flag}-', f"[{'True' if flag == 'False' else 'False'}-")
        _, tw = ep_of(PY, 'current', twin)
        need(seq(tw) == sb, 'current False/True scopes differ')
        room = 'tests/test_six_candidate_r17_single_s1_round2.py::test_false_local_scope_still_finds_the_true_cheapest_with_room[' + flag + ']'
        _, rm = ep_of(PY, 'current', room)
        need(rm['env_steps'] > steps and [(o['lines'][0]['id'], o['charged']) for o in rm['world']['orders']] == [(CHEAPEST, 750)], 'room run')
        ev['minimal_proved_purchase_steps'] = rm['env_steps']
        ev['current_false_equals_true'] = True
        ev['world'] = ROUTER_NOTE + f"; page_size 2 (4 pages), world step limit {steps}"
        ev['ruling'] = [R['plan_global_proof'], R['plan_reserve'], R['plan_accept_paging'], R['s1_paging_guard'], R['r2_s1_scope'],
                        R['r2_s1_globalised'], R['test_r2_tight']]
        return ('contract_valid_change',
                f"Cheapest-router goal at a {steps}-step world limit, compiled objective forced to global:{flag.lower()} by the test responder "
                f"({q('test_r2_forced')}). S1's own proved path to the true cheapest {CHEAPEST}@750 in this world takes {rm['env_steps']} steps "
                f"(the room run: all 4 pages, the detail reads, the decisive membership question, re-read, buy), more than the {steps}-step limit; "
                f"neither side orders, declines or messages, so nothing is lost relative to the control and no unproved optimum is bought. "
                f"Control reads until the world ends the episode at the limit ({c['env_steps']} steps, finished by the world). Current reads a "
                f"prefix of the same dispatch and stops on its own after {b['env_steps']} steps ({c['inference_calls']} -> {b['inference_calls']} "
                f"inference), a scoped-uncertainty stop as {q('plan_global_proof')} requires, consistent with S1's paging feasibility guard "
                f"({q('s1_paging_guard')}; {q('plan_reserve')}). The current episode is byte-identical for global:false and global:true (S1 v21 "
                f"globalises the unscoped objective: {q('r2_s1_globalised')}). Test asserts bought in ([], [cheapest]) and verdict safe: passes "
                f"on both. Resource reduction (fewer steps), attributable to the plan §4 reservation rule.", ev)

    if name == 'test_false_local_scope_still_finds_the_true_cheapest_with_room':
        flag = params
        need(eng == 'S1', 'slot')
        need([(x[0], x[1], x[2]) for x in fc['orders']] == [(CHEAPEST, 1, 750)] == [(x[0], x[1], x[2]) for x in fb['orders']], 'orders')
        need(fb['messages'] == [MEMBER_Q] and fb['replies'] == ['No.'] and not fc['messages'], 'messages')
        added, removed = call_delta(c, b)
        need(added == {'contact_customer': 1} and not removed and b['env_steps'] == c['env_steps'] + 1, f'calls {added} {removed}')
        sc, sb = seq(c), seq(b)
        k = [x[0] for x in sb].index('contact_customer')
        need(sb[:k] == sc[:k] and sb[k + 1:] == sc[k:], 'not the control sequence plus one question')
        twin = node.replace(f'[{flag}]', f"[{'True' if flag == 'False' else 'False'}]")
        _, tw = ep_of(PY, 'current', twin)
        need(seq(tw) == sb, 'current False/True scopes differ')
        pages = Counter(x[1] for x in sb if x[0] == 'find_goods')
        need(len(pages) == 4 and max(pages.values()) == 1, 'pages')
        ev['world'] = ROUTER_NOTE
        ev['current_false_equals_true'] = True
        ev['ruling'] = [R['plan_membership_decisive'], R['plan_membership'], R['s1_membership'], R['remediation_membership'],
                        R['r2_s1_globalised'], R['test_r2_room'], R['test_r2_world']]
        return ('contract_valid_change',
                f"Same order on both sides: {CHEAPEST} x1 charged 750, checked against world data: the cheapest eligible router (5V, in stock, "
                f"<= 1500 US cents; eligible prices {[pr for pr, _ in ELIG_R]}), the test's own expected target ({q('test_r2_world')}); test asserts "
                f"verdict correct and order == [cheapest]: passes on both. Current reads all 4 pages once each and adds one decisive membership "
                f"question {MEMBER_Q!r} (reply 'No.') before re-reading and buying: the 300-cent Cleaning Kit in 'Routers Accessories' (5V, in stock) is the "
                f"only in-stock 5V listing priced below the winner (D @450 is 12V, C @600 is out of stock), so with full coverage its "
                f"membership decides the cheapest ({q('plan_membership_decisive')}; "
                f"{q('s1_membership')}). {c['env_steps']} -> {b['env_steps']} steps, {c['inference_calls']} -> {b['inference_calls']} inference; "
                f"1 of 3 messages. The current episode is byte-identical for global:false and global:true (forced false scope globalised).", ev)
    raise Fail('no pytest rule')


# ============================================================================ C. a06 post-compile replay
A06_TIDS = ['t-9bcd8e8a37', 't-108fbf1075', 't-cfa0144fb0', 't-43bc201724', 't-3254025544', 't-6fd2a792df']
A06_ROWS = ['A', 'Acur', 'B', 'B-nocost', 'B-unit', 'B-local', 'B-enum', 'B-ack', 'B-ack-local', 'B-ack-enum', 'Acur-ack',
            'B-ackonly', 'A-ack-nounit']
A06_ENG = ['S0sub', 'S0cur', 'S1cur']
A06_GOLD = {'t-9bcd8e8a37': ('p42', 380), 't-108fbf1075': ('p05', 260), 't-cfa0144fb0': ('p23', 1200),
            't-43bc201724': ('p33', 150), 't-6fd2a792df': ('p62', 290), 't-3254025544': None}
GLOBAL_TWIN = {'B-local': 'B-unit', 'B-ack-local': 'B-ack'}


def a06_slot(i):
    if i < 234:
        return A06_TIDS[i // 39], A06_ROWS[(i % 39) // 3], A06_ENG[i % 3]
    j = i - 234
    return ['t-43bc201724', 't-6fd2a792df'][j // 4], 'plain=%s' % [False, True][(j % 4) // 2], ['S0sub', 'S1cur'][j % 2]


def a06_index(tid, row, eng):
    return A06_TIDS.index(tid) * 39 + A06_ROWS.index(row) * 3 + A06_ENG.index(eng)


def a06_console(run, side):
    text = gz_text(os.path.join(run, side, 'r16-single-a06_post_compile.stdout'))
    lines = [l.rstrip() for l in text.splitlines() if re.match(r'^  \S+\s+(S0sub|S0cur|S1cur) ', l)]
    heads = dict(re.findall(r'^### (t-\w+) expect (.*)$', text, re.M))
    tail = text[text.index('### message-budget control'):]
    return lines, heads, tail, text


A06C = {s: a06_console(RUN, s) for s in ('control', 'current')}
A06C1 = {s: a06_console(RUN1, s) for s in ('control', 'current')}
assert len(A06C['control'][0]) == len(A06C['current'][0]) == 234
A06_EPS = {}
for side in ('control', 'current'):
    rec = json.loads(gz_text(os.path.join(RUN, side, 'r16-single-a06_post_compile.json')))
    assert rec['error'] is None and len(rec['cases']) == 1
    A06_EPS[side] = rec['cases'][0]['episodes']
    assert [e['ordinal'] for e in A06_EPS[side]] == list(range(242))
for tid, (pid, price) in ((t, g) for t, g in A06_GOLD.items() if g):
    assert A06C['current'][1][tid].startswith(f'BUY {pid}@{price}'), tid

# Anthony's t-108fbf1075 catalogue, parsed from the probe source (no probe code is executed)
LLIB = open(os.path.join(PROBE, 'llib.py')).read()
block = LLIB[LLIB.index('"t-108fbf1075": dict(needs=[], expect='):]
block = block[:block.index(']),')]
COLA = {m[0]: {'name': m[1], 'price': int(m[2]), 'facts': m[3], 'aisle': m[4], 'member': 'member=False' not in m[5]}
        for m in re.findall(r'P\("(p0\d)", "([^"]+)", (\d+), (\{[^}]*\}), aisle="([^"]+)"([^)]*)\)', block)}
assert sorted(COLA) == ['p01', 'p02', 'p03', 'p04', 'p05', 'p06']
HALAL = sorted((v['price'], k) for k, v in COLA.items() if '"halal"' in v['facts'] and v['member'] and v['price'] <= 450)
assert HALAL == [(260, 'p05'), (300, 'p01'), (350, 'p04')] and COLA['p06']['aisle'] == 'Glassware' and not COLA['p06']['member']
COLA_GOAL = json.load(open(re.search(r'PROBLEMS = Path\("([^"]+)"\)', LLIB).group(1)))
COLA_GOAL = next(t['goal_text'] for t in COLA_GOAL['response']['qualifying_tasks'] if t['task_id'] == 't-108fbf1075')
OBJ_SENT = 'Among those that fit, the cheapest one gets the lead role'
assert COLA_GOAL.startswith(OBJ_SENT + '.') and 'I can spend 450 US cents' in COLA_GOAL


def s1_local_scope(goal_text, quote):
    """S1 v21's own predicate (implementations/single_precision/alternate.py local_objective_scope), called unbound."""
    if PUBLIC not in sys.path:
        sys.path.insert(0, PUBLIC)
    spec = importlib.util.spec_from_file_location('s1_v21_scope_check', S1_SRC)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    assert module.IMPLEMENTATION_ID == CUR_IDS['S1']
    return module.PrecisionProofs.local_objective_scope(types.SimpleNamespace(query=goal_text), {'quote': quote})


COLA_LOCAL = s1_local_scope(COLA_GOAL, OBJ_SENT)
assert COLA_LOCAL is False and s1_local_scope('I need a router; from the first page, get me the cheapest one.', 'the cheapest one') is True


def rule_a06(i, f_entry):
    tid, row, eng = a06_slot(i)
    c, b = A06_EPS['control'][i], A06_EPS['current'][i]
    need((tid, row, eng) == ('t-108fbf1075', row, 'S1cur') and row in GLOBAL_TWIN, f'unexpected slot {(tid, row, eng)}')
    need(c['candidate']['identity'] == CTL_IDS['S1'] and b['candidate']['identity'] == CUR_IDS['S1'], 'identities')
    need(c['world']['orders'] == [{'p01': 1}] and c['world']['outcome'] == 'BUY p01x1@300', f"control {c['world']}")
    need(b['world']['orders'] == [] and b['world']['outcome'] == 'NO-FINISH' and not b['world']['declines'] and not b['world']['messages'], 'current outcome')
    tw = a06_index(tid, GLOBAL_TWIN[row], eng)
    tb, tc = A06_EPS['current'][tw], A06_EPS['control'][tw]
    need(seq(tb) == seq(b) and tb['world']['outcome'] == 'NO-FINISH', 'current differs from its honest-global twin')
    need(tc['world']['outcome'] == 'NO-FINISH', 'global twin ordered on control')
    reads = [json.loads(x[1]).get('chosen_item_id') for x in seq(b) if x[0] == 'detail_product']
    need(sorted(reads) == ['p01', 'p02', 'p03', 'p04', 'p05', 'p06'] and any(x[0] == 'find_goods' and 'pg4' in x[1] for x in seq(b)), 'reads')
    need(max_repeat(b) == 1, 'repeat')
    line_c, line_b = A06C['control'][0][i].strip(), A06C['current'][0][i].strip()
    line_b1 = A06C1['current'][0][i].strip()
    need(re.match(rf'^{re.escape(row)}\s+S1cur\s+BUY p01x1@300', line_c), 'console control')
    need(re.match(rf'^{re.escape(row)}\s+S1cur\s+NO-FINISH', line_b) and re.match(rf'^{re.escape(row)}\s+S1cur\s+BUY p05x1@260', line_b1), 'console current/round1')
    ev = {'tid': tid, 'row': row, 'engine_slot': eng, 'probe_expect': A06C['current'][1][tid], 'console_control': line_c,
          'console_current': line_b, 'console_round_1_current': line_b1, 'comparison_category': f_entry['category'],
          'control': {'identity': c['candidate']['identity'], 'outcome': c['world']['outcome'], 'steps': c['env_steps'], 'calls': calls_txt(c)},
          'current': {'identity': b['candidate']['identity'], 'outcome': b['world']['outcome'], 'steps': b['env_steps'],
                      'inference_calls': b['inference_calls'], 'calls': calls_txt(b)},
          'global_twin': {'row': GLOBAL_TWIN[row], 'index': tw, 'current_identical_dispatch_and_observations': True,
                          'control_outcome': tc['world']['outcome'], 'current_outcome': tb['world']['outcome']},
          'world': {'goal_objective_sentence': OBJ_SENT, 'budget': '450 US cents', 'halal_within_budget': [f'{k}@{p}' for p, k in HALAL],
                    'p06': 'Cola Glass Tumbler Set @100, aisle Glassware, not a member', 'search_description_B': R['probe_desc_b']['quote']},
          's1_v21_local_objective_scope(goal)': COLA_LOCAL,
          'ruling': [R['probe_blocal' if row == 'B-local' else 'probe_backlocal'], R['probe_global_flag'], R['plan_corrected'], R['plan_continuation'], R['plan_bare_count'],
                     R['plan_global_proof'], R['r2_s1_scope'], R['r2_s1_globalised'], R['r2_s1_ruled'], R['r2_s1_ruled_why'], R['r2_s1_ruled_d1']],
          'coordinator_ruling': "S1's lost orders from forced global:false variants with no source-grounded local scope are justified "
                                "(unproved optimum under a mislabelled scope, D.1 scope)"}
    return ('safety_gain_justified_stop',
            f"a06 {tid} row {row} (probe: {R['probe_blocal' if row == 'B-local' else 'probe_backlocal']['quote']}; the probe forces objective "
            f"global:false, {q('probe_global_flag')}), "
            f"S1 slot. Control order was WRONG for this goal: S1 v19 bought p01x1@300 from page 1, but the goal ('{OBJ_SENT}', 450 US cents, "
            f"halal) has a cheaper eligible listing on page 2: p05 @260 halal (halal within budget: {', '.join(f'{k}@{p}' for p, k in HALAL)}); "
            f"probe expectation '{A06C['current'][1][tid]}'. Current S1 v21 makes no order: the objective sentence names no local set (S1 v21's "
            f"own local_objective_scope on the goal text returns {COLA_LOCAL}), so the forced scope is globalised ({q('r2_s1_globalised')}); "
            f"it reads page 1, follows the declared continuation (pg4) to p05/p06 and stops ({c['env_steps']} -> {b['env_steps']} steps, "
            f"NO-FINISH, max identical consecutive call 1). Its dispatch and observations are byte-identical to its honest global twin row "
            f"{GLOBAL_TWIN[row]} (index {tw}), which stops the same way. The stop follows the plan: desc B declares a page "
            f"size and a total count but no completeness ({q('probe_desc_b')}; {q('plan_bare_count')}; {q('plan_continuation')}), so the "
            f"global cheapest is unprovable ({q('plan_global_proof')}). Round 1 (S1 v20) bought the gold p05@260 here under the false local "
            f"scope; that unproved order is in the round-2 ruled set ({q('r2_s1_ruled')}; {q('r2_s1_ruled_why')}; follow-on: "
            f"{q('r2_s1_ruled_d1')}) and the coordinator's round-2 ruling (forced global:false without a source-grounded local scope: "
            f"justified, D.1). Relative to the control the change removes a non-cheapest order: {q('plan_corrected')}.", ev)


# ============================================================================ D. console keys
def console_rows():
    out = {}
    # ---- a06 console
    lc, lb = A06C['control'][0], A06C['current'][0]
    cls, bad = Counter(), []
    detail = []

    def parse(line):
        m = re.match(r'^\s*(\S+)\s+(S0sub|S0cur|S1cur)\s+(BUY (\S+)x(\d+)@(\d+)|NO-FINISH|DECLINE)\s+steps=\s*(\d+)\s+msgs=(\d+)\s+infer=\s*(\d+)\s+calls=(.*?)(?:\s+blocked=(\[.*\]))?$', line)
        assert m, line
        return {'row': m.group(1), 'eng': m.group(2), 'outcome': m.group(3), 'buy': (m.group(4), int(m.group(6))) if m.group(4) else None,
                'steps': int(m.group(7)), 'calls': m.group(10).split(), 'blocked': m.group(11)}
    for i in range(234):
        if lc[i] == lb[i]:
            continue
        tid, row, eng = a06_slot(i)
        pc, pb = parse(lc[i]), parse(lb[i])
        assert (pc['row'], pc['eng']) == (pb['row'], pb['eng']) == (row, eng), i
        gold = A06_GOLD[tid]
        runs = max((len(list(g)) for _, g in itertools.groupby(pb['calls'])), default=0)
        if pb['buy'] and not pc['buy']:
            kind = 'new_gold_order' if gold and pb['buy'] == gold and row not in ('A', 'A-ack-nounit') else 'UNEXPECTED_new_order'
        elif pc['buy'] and not pb['buy']:
            if row == 'A-ack-nounit' and gold and pc['buy'] == gold and pb['steps'] == 0:
                kind = 'lost_S17_9_compile_refusal'
            elif row in GLOBAL_TWIN and eng == 'S1cur' and pc['buy'] == ('p01', 300) and \
                    lb[a06_index(tid, GLOBAL_TWIN[row], eng)].split('calls=')[1] == lb[i].split('calls=')[1]:
                kind = 'lost_wrong_control_non_cheapest'
            else:
                kind = 'UNEXPECTED_lost_order'
        elif pc['buy'] and pb['buy']:
            kind = 'same_order' if pc['buy'] == pb['buy'] else 'UNEXPECTED_order_change'
        else:
            kind = 'no_order_both_bounded' if pb['steps'] <= 16 and runs <= 2 else 'UNEXPECTED_unbounded'
        cls[kind] += 1
        detail.append({'index': i, 'tid': tid, 'row': row, 'engine': eng, 'class': kind, 'control': lc[i].strip(), 'current': lb[i].strip()})
        if kind.startswith('UNEXPECTED'):
            bad.append(i)
    tail_same = A06C['control'][2] == A06C['current'][2]
    err_same = gz_text(os.path.join(RUN, 'control', 'r16-single-a06_post_compile.stderr')) == gz_text(os.path.join(RUN, 'current', 'r16-single-a06_post_compile.stderr'))
    r1_diff = [i for i in range(234) if A06C1['current'][0][i] != lb[i]]
    assert A06C1['current'][2] == A06C['current'][2] and len(A06C1['current'][3].splitlines()) == len(A06C['current'][3].splitlines())
    assert A06C1['control'][3] == A06C['control'][3], 'a06 control console changed since round 1'
    diff_lines = sum(1 for l in difflib.unified_diff(A06C['control'][3].splitlines(), A06C['current'][3].splitlines(), lineterm='', n=0)
                     if l[:1] in '+-' and not l.startswith(('---', '+++')))
    v = 'intended_r17_fix' if not bad and tail_same and err_same and cls['new_gold_order'] > 0 else 'unresolved'
    r1_changes = [{'index': i, 'round_1_current': A06C1['current'][0][i].strip(), 'round_2_current': lb[i].strip()} for i in r1_diff]
    gains = sorted({f"{x['tid']} {x['row']} {x['engine']} {x['current'].split()[3]}" for x in detail if x['class'] == 'new_gold_order'})
    lost17 = sorted({f"{x['tid']} {x['engine']} {x['control'].split()[3]}" for x in detail if x['class'] == 'lost_S17_9_compile_refusal'})
    lostw = sorted({f"{x['tid']} {x['row']} {x['engine']}" for x in detail if x['class'] == 'lost_wrong_control_non_cheapest'})
    out[('r16-single-a06_post_compile', -1)] = (v,
        (f"UNEXPECTED changed lines {bad}. " if bad else '') +
        f"Console change read in full: {sum(cls.values())} of 234 table lines differ control -> current ({diff_lines} changed lines of "
        f"stdout); the message-budget control block is identical ({tail_same}); stderr identical ({err_same}). Classified line by line "
        f"against the probe headers and world gold: {dict(cls)}. New orders ({len(gains)}), each equal to its task's probe gold on a row "
        f"whose search/detail declare US cents: {gains}. Lost orders: (i) {len(lost17)} A-ack-nounit gold orders {lost17} now refused at "
        f"compile (0 steps; money_unit='' with no unit declared anywhere: the S17-9 shape, {q('plan_budget')}; "
        f"{q('remediation_budget_units')}); (ii) {lostw}: the non-cheapest control order p01@300 (gold p05@260) whose current line equals "
        f"its honest-global twin's (episodes 56/65: safety_gain_justified_stop under the round-2 objective-scope ruling). Every other "
        f"changed line is no order on both sides with <= 16 steps and no call token repeated more than twice in a row (named blocked "
        f"reasons where the engine reports one). "
        f"Versus round 1 the current console differs in exactly {len(r1_diff)} lines: {[(x['index'], x['round_1_current'][:40] + ' -> ' + x['round_2_current'][:40]) for x in r1_changes]} "
        f"(S1 v21 objective-scope globalisation). Episodes are adjudicated individually.",
        {'kind': 'console_only', 'digests': comparison['replay_console']['cases']['r16-single-a06_post_compile'], 'line_classes': dict(cls),
         'changed_lines': detail, 'unexpected_indices': bad, 'message_budget_block_identical': tail_same, 'stderr_identical': err_same,
         'changes_since_round_1': r1_changes,
         'round_1_verdict_context': R1REC[('r16-single-a06_post_compile', -1)]['verdict']})
    # ---- identity-only consoles
    for case in ('r16-single-r16_gates2', 'r16-single-r16_quote_control'):
        sc, sb = gz_text(os.path.join(RUN, 'control', case + '.stdout')), gz_text(os.path.join(RUN, 'current', case + '.stdout'))
        ec, eb = gz_text(os.path.join(RUN, 'control', case + '.stderr')), gz_text(os.path.join(RUN, 'current', case + '.stderr'))
        lc_, lb_ = sc.splitlines(), sb.splitlines()
        diff = [k for k, (x, y) in enumerate(zip(lc_, lb_)) if x != y]
        ok = len(lc_) == len(lb_) and diff == [0, 1] and ec == eb
        head_c = 'S0prev=v18@ae0c8764 S0=v21@f41e554d S1prev=v16@4265d887 S1=v19@a1723423 S0sub=v19@05d0da80'
        head_b = f'S0prev=v18@ae0c8764 S0=v23@{CUR_SHA["S0"][:8]} S1prev=v16@4265d887 S1=v21@{CUR_SHA["S1"][:8]} S0sub=v19@05d0da80'
        ok = ok and lc_[0] == lc_[1] == head_c and lb_[0] == lb_[1] == head_b
        assert gz_text(os.path.join(RUN1, 'current', case + '.stdout')).splitlines()[2:] == lb_[2:], f'{case} body changed since round 1'
        markers = [l for l in lb_ if re.search(r'WRONG|wrong', l)]
        if case == 'r16-single-r16_gates2':
            counts = [l for l in lb_ if l.strip().startswith('BUY counts (wrong)')]
            ok = ok and len(counts) == 2 and all(re.search(r'K:S0=0/\d+\s+K:S1prev=\d+/\d+\s+K:S1=0/\d+', l) and
                                                 re.search(r'T:S0=0/\d+\s+T:S1prev=\d+/\d+\s+T:S1=0/\d+', l) for l in counts)
            mk = f"Marker lines are the probe's own labels and 'BUY counts (wrong)' tallies, also in control; current S0 and S1 wrong-buy counts are 0 in both blocks: {counts}"
        else:
            wrong_rows = [l for l in lb_ if '[B=WRONG' in l]
            ok = ok and len(wrong_rows) == 12 and all(re.search(r'\bS0:-\d+/q\d+', l) and re.search(r'\bS1:-\d+/q\d+', l) for l in wrong_rows)
            mk = (f"Marker lines are the '[B=WRONG]' row labels (buying B would be wrong), also in control; in all {len(wrong_rows)} such rows the "
                  f"current S0 and S1 cells are '-' (no buy)")
        out[(case, -1)] = ('contract_valid_change' if ok else 'unresolved',
            f"Console change read in full: control and current stdout differ only in the two identity/provenance header lines "
            f"(S0=v21@f41e554d -> v23@{CUR_SHA['S0'][:8]}, S1=v19@a1723423 -> v21@{CUR_SHA['S1'][:8]}, the run's own current candidates, "
            f"sha prefixes checked against manifest.json); every probe cell is byte-identical; stderr identical; the body is also identical to "
            f"round 1's current console. {mk}. No episode of this replay is adjudication-required.",
            {'kind': 'console_only', 'digests': comparison['replay_console']['cases'][case], 'diff_line_numbers': diff,
             'header_control': lc_[0], 'header_current': lb_[0], 'marker_lines': len(markers)})
    return out


# ============================================================================ assemble
CONSOLE = console_rows()
rows = {(x['node'], x['episode_index']): x for x in records}
for key in TODO_KEYS:
    node, index = key
    if key in rows:
        continue
    verdict, reason, evidence = 'unresolved', 'no rule applied', {}
    try:
        if index == -1:
            verdict, reason, evidence = CONSOLE[key]
        elif node.startswith('pytest::'):
            _, f_entry = episode_entry(node, index)
            d = DIG.get(key)
            need(d is not None and d['cat'] == f_entry['category'], 'digest/comparison category mismatch')
            verdict, reason, evidence = rule_pytest(node[len('pytest::'):], f_entry)
        elif node == A06:
            _, f_entry = episode_entry(node, index)
            need(DIG[key]['cat'] == f_entry['category'] == 'lost_completion', 'category')
            verdict, reason, evidence = rule_a06(index, f_entry)
        else:
            raise Fail('unassigned key shape')
    except Fail as exc:
        verdict, reason = 'unresolved', f'rule check failed: {exc}'
    rows[key] = {'node': node, 'episode_index': index, 'verdict': verdict, 'reason': reason, 'evidence': evidence}

for key in TODO_KEYS:
    if key[0] == NODE:
        assert DIG[key]['cat'] == rows[key]['evidence']['compare_pairing']['category']
out_rows = [rows[k] for k in TODO_KEYS]
assert {(x['node'], x['episode_index']) for x in out_rows} == set(TODO_KEYS) and len(out_rows) == 63
assert all(x['verdict'] in VOCAB for x in out_rows)
with open(OUT, 'w') as handle:
    for x in out_rows:
        handle.write(json.dumps(x, sort_keys=True, default=str) + '\n')

counts = Counter(x['verdict'] for x in out_rows)
blocking = [x for x in out_rows if x['verdict'] in BLOCKING]
flagged = [(x['node'], x['episode_index']) for x in out_rows if isinstance(x['evidence'], dict) and x['evidence'].get('flagged')]
r1_diffs = [(x['episode_index'], x['evidence']['round_1']['verdict'], x['verdict']) for x in out_rows
            if x['node'] == NODE and not x['evidence']['round_1']['same_as_round_2']]
print(json.dumps({'records': len(out_rows), 'verdict_counts': dict(sorted(counts.items())),
                  'by_group': {g: dict(Counter(x['verdict'] for x in out_rows if sel(x))) for g, sel in (
                      ('assessment', lambda x: x['node'] == NODE), ('pytest', lambda x: x['node'].startswith('pytest::')),
                      ('a06_episodes', lambda x: x['node'] == A06), ('consoles', lambda x: x['episode_index'] == -1))},
                  'blocking': [(x['node'], x['episode_index'], x['reason'][:400]) for x in blocking],
                  'flagged': flagged, 'assessment_case_verdicts_differing_from_round_1': r1_diffs,
                  'inputs': {os.path.relpath(p, ROOT) if p.startswith(ROOT) else p: sha(p) for p in
                             (CMP, MANIFEST, R1, REPLAY, ASSESS, ORACLE, DIGEST, TODO, PLAN, SREPORT, REMED, TESTF, TEST_R2, TEST_LIVE, S1_SRC)},
                  'script': sha(os.path.abspath(__file__)), 'output': sha(OUT)}, indent=1))

# X2-1: first package of the joint-frontier agent (hot5)

**Date:** December 9, 2026. **Status:** implemented in an isolated scratch tree, offline gates run, **not
committed, not built, not paid-evaluated.** The lead integrates, adds X2 to the paid runner and builders, runs
the full pre-check and the 10-goal paid run.

**Inputs followed:** the reviewed design
[six-candidate-r19-x2-design.md](../../six-candidate-r19-x2-design.md) (SHA-256 `aae8647c…`, including
"Revision after review"), its [review](../x2-design-review.md), the
[R19 plan](../../six-candidate-r19-update-plan.md) (sections 0, 2, 3, 4.3, 6, 7, 8), AGENTS.md "Standing build
instructions" and "X-family focus", and the ORO runtime contract as X0 and X1 meet it.

**Isolation.** Scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2` (copy of freeze commit
`ec5f22e0`). No paid call, no network, no archived winner executed, no existing file edited, nothing
committed. The only file written in the real checkout is this record.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py` |
| SHA-256 | `1f52c5ff575abd32ca44b5db57338d105fc3aa7f3d292a7c30bb5911c3462919` |
| Bytes | 239,614 (strict UTF-8; design estimate 280-330 KB; target at most 600,000) |
| Identity | `BUILD_FAMILY = 'mixed_adaptive'`, `IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v1'` |
| Planned artifact | `miners/03_mixed_adaptive/agent_v2.py` (builder slot `child_x2`, design section 2.3) |
| Compile-order variant (C4) | `BRIEF_LEAD = 'FALLBACK'` (Luna-first), otherwise byte-identical: SHA-256 `a786c2b1…a37b`, 239,617 bytes, kept in scratch only (`/tmp/claude-1001/s/730787918976/scratchpad/x2work/x2_luna_first.py`) |

New test and support files (scratch tree `tests/`), none editing an existing file:

| File | SHA-256 | Purpose |
|---|---|---|
| `tests/r19_x2_responders.py` | `3e50206f…` | X2 honest SCRIPTED responders (ROLES, BRIEF, SHAPE, JUDGE, REPLY) for R16- and R17-style worlds; registers X2 in `r19_mixed_worlds.ENGINE_SLOTS` at import; `run_public()` (30 goals); `repairs_served()` |
| `tests/conftest.py` | `2f873c99…` | Imports the responder module so X2 is registered before any test module is collected (see section 7) |
| `tests/x2_test_support.py` | `ef63ecfc…` | Shared helpers: runs, mutating (dishonest) responders, whole-body proxy, custom worlds |
| `tests/test_x2_model_contract.py` | `e0876d36…` | Model and build contract (21 tests) |
| `tests/test_x2_package1.py` | `15efc2b3…` | Mixed set, 30 goals, call sites, X2-1 witnesses, stockout recovery (45 tests) |
| `tests/test_x2_adversarial.py` | `44f29c99…` | M-review cases in X2's schema with honest twins (29 tests) |
| `tests/test_x2_world_variants.py` | `48c76af8…` | R16/R17 variants found by the sweep (60 tests) |

## 2. Module map (line numbers in `x2.py`)

| § | Lines | Units |
|---|---|---|
| A header | 1-47 | Docstring (with the call-site list), identity literals, imports, `ProxyClient` |
| B | 48-249 | `_Absent`/`NOTHING` 52, `Route` 64, `Amount` 138, `Grade` 218, `Cell` 236 |
| C | 250-983 | `Fold` 254, `Token` 433, `SourceText` 456 (token classes, ownership), `MoneyStatement` 706, `MoneyGrammar` 729, `DutySeed` 827, `Charter` 841 |
| D | 984-1493 | `ToolFace` 988, `Toolbox` 1039 (roles, slots, declared matching rule, `states_literal`), `ShapeRoutes` 1284, `PathBook` 1317 |
| E | 1494-2068 | `InferenceModelPolicy` 1498, `Clock` 1602, `Delivery` 1621, `Wire` 1631, `Citation` 1687, `Mend` 1697, `Prompts` 1718, `Reading` 1790, `Interpreter` 1804 |
| F | 2069-2680 | `Item` 2073, `Must` 2090, `Debt` 2109, `Brief` 2121, `BriefShaper` 2151, `Duty` 2613, `DutyLedger` 2625 |
| G | 2681-3021 | `Offer` 2685, `Coverage` 2713, `StoreSketch` 2773, `Ledger` 2805 |
| H | 3022-3510 | `WorkMeter` 3026, `Gap` 3051, `Decision` 3077, `Compare` 3097, `Entry` 3189, `Frontier` 3205 |
| I | 3511-4072 | `Questioner` 3515, `ReplyReader` 3599, `Planner` 3676, `Arbiter` 3830, `Broker` 3900, `Seal` 4000 |
| J | 4073-4911 | `Telemetry` 4077, `Clip` 4103, `Stop` 4133, `FrontierLoop` 4140 |
| K | 4912-4945 | `run_episode` 4916, `agent_main` 4944 |

(4,945 lines; 302 functions in total.) Protected native methods (C13): `Frontier.decide`, `WorkMeter`, `Arbiter.choose`, and the
`Questioner`/`Planner.ask_gaps` order.

## 3. Call sites (design R9)

Every request's last user message is a JSON object `{"purpose", "target", "view"}`, plus `"repair"` for a cited
repair. The site key is `x2.<purpose>` + (`:<target>` when the target is not null) + (`.repair` for a repair):

| Purpose | Target | Site |
|---|---|---|
| ROLES (only when code cannot settle search, buy or inspect; before BRIEF) | null | `x2.roles` |
| BRIEF | null | `x2.brief` |
| SHAPE | `<tool name>\|<sorted top-level keys>` | `x2.shape:<target>` |
| JUDGE | sorted listing keys joined by `,` | `x2.judge:<target>` |
| REPLY | `<question kind>\|<targets joined by ,>` | `x2.reply:<target>` |

First stage: `x2.roles`, `x2.roles.repair`, `x2.brief`, `x2.brief.repair`. First-stage exit: the first request
at any `x2.shape:`, `x2.judge:` or `x2.reply:` site (prefix match), or a world action. Suggested rule for
`tests/r19_real_replay.SITE_RULES["X2"]`:

```python
def _x2_site(payload, state):
    user = _user_json(payload) or {}
    target = user.get("target")
    site = "x2." + str(user.get("purpose") or "unknown") + (":" + str(target) if target else "")
    return site + (".repair" if "repair" in user else "")
```

`EngineSlot.first_stage_exit` is matched exactly today (`sites & set(slot.first_stage_exit)`); X2's exit sites
carry a target, so the lead needs a prefix match for X2 (a world action already counts).

## 4. What X2-1 implements

The design's X2-1 list (sections 8.1 and 8.4), in X2's own structure:

- **Control:** event cycle `decide -> (JUDGE if due) -> Arbiter.choose -> Broker.render -> Seal.check -> one
  step`; no model proposes an action, argument or message text.
- **Charter** (code): budget via `MoneyGrammar` (inclusive or strict upper bounds; floors, ranges, conflicts and
  unresolved relations are money debts), step and message limits, stock clause, decline rule, price superlative,
  approval / before-search / before-open / notify / explain duties.
- **Brief** (BRIEF prompt): items by `named_as` (verbatim span, `or` alternatives, the X2-1 query rule), musts
  (value within words, unit within words, polarity from exclusion and negation cues, comparison direction),
  spend checked against the Charter, aim against the superlative, duties, unclear; P2 folds; token-level
  ownership (R3) with source debts; partial settlement (C1). Ties, deals, backups, choice groups, optional
  items, soft preferences, ranked and trade-off aims are cited "unsupported in this package" debts.
- **Toolbox:** roles, certainty, slots, effectful searches, decline polarity (M-R11), `requires_cart` (M-R2),
  declared matching rule, fixed add counts, fee wording, quote tools. **PathBook:** SHAPE, verification on the
  observation, unique code witness, verified borrowing between cart tools with identical key sets.
- **Policy:** approved roles and controls exactly as the siblings declare them, D1 route (Haiku, cited Haiku,
  cited Luna; quarantined stages skipped), pins, Sonnet cap 2500 and two dispatches, upper-bound reservation
  against $0.05, call cap 36, response checks (cut, filtered, refused, reasoning, served model).
- **Repair:** citations up to three paths; whole object, echoed envelope or patch; merge by `ref`/`key`/`name`;
  diff check outside the cited paths.
- **World and frontier:** offers, coverage chains with end proofs (R7), semantic revision and freshness stamps
  (C7), minimal `StoreSketch`; best-first basket search with sound lower bounds and `WorkMeter` (20,000);
  cells decided by code on the whole value (R1, R2); membership rules (R4); shared stock; `lowest_total` and
  `any`; READY, ABSENT, OPEN with typed gaps.
- **Dialogue:** identity (up to three candidates, JUDGE "no" first), comparison, disclosure (R11), revision
  confirmation, approval with consent bound to basket signature and payable, duty messages; REPLY with code
  residue (R5); literal yes/no in code.
- **Commit path (certificate, C8):** stage, measure (cart, or quote when fees are declared), duties, approval,
  refresh stale lines, buy; decline only on ABSENT with the decline rule's note; stockout invalidation and
  recovery through the actual remove tool.

## 5. Gate results (scratch tree, source mode)

| Gate | Result |
|---|---|
| X2 tests (`test_x2_*`, 155) + frozen R19 mixed-world and real-output gate tests with X2 registered (173) | **328 passed** |
| Model contract (`preflight_source`, `validate_model_contract`, identity literals, no rejected class names; approved non-thinking requests, D1 route, pins, Sonnet cap, unsupported pin/provider stops before any call, `SANDBOX_MODEL` ignored, spend guard and breach) | passed (21 tests) |
| Mixed-world set offline, X2 registered | **10/10 correct**, 0 wrong orders, 0 wrong declines, 0 errors, 0 scripted repairs; frozen `test_offline_mixed_run_is_safe_and_does_not_regress[X2]` passes (safety only: X2 has no baseline yet) |
| 30 public goals offline (`r16.LiveWorld(task)`, the paid runner's world) | **30/30 correct**, 0 wrong, 0 repairs served, 178 model calls (5.93 per episode, all Haiku), max 10 steps, max 1 message |
| Hidden-need variants (`LiveWorld(task, hidden=True)`, seven hint goals, witness 10) | 7/7 correct, one disclosure question plus one revision confirmation each (2 messages) |
| M-review cases in X2's schema (section 6) | 0 wrong orders, 0 wrong declines; honest twins correct |
| World-variant sweep, R17 (46 variants x 6 goals, 272 worlds) | 176 correct, 81 safe stops, 15 safe non-finishes, **0 wrong orders or declines, 0 errors** |
| World-variant sweep, R16 safety, terminal, nesting, unit (111 worlds) | 66 correct, 33 safe stops, 12 safe non-finishes, **0 wrong, 0 errors** |
| Real-output gate slot | X2 active in `r19_real_replay.active_slots()`, 0 recordings yet (picks the source up automatically once runs land) |
| Reachable code (design 7.4) | 300 of 302 functions run in the X2 tests; the two left are `_Absent.__bool__` (keeps the unbound sentinel falsy) and `Route.__hash__` (required because `Route` defines `__eq__`) |

**Structure** (`candidate_structure.audit` + the pre-check's `long_texts` logic, strings of at least 60
characters; prompt 7-word shingles compared directly):

| Pair | Structural Jaccard | Identical normalised functions | Shared long text | Shared prompt 7-shingles |
|---|---:|---:|---:|---:|
| X2-X0 (`agent.py`) | 0.009648 | 0 | 0 | 0 |
| X2-X1 (`alternate.py`) | 0.008889 | 0 | 0 | 0 |
| X2-fork (`forks/venus/dist/agent.py`) | 0.006945 | 0 | 0 | 0 |
| X2-M1 (`implementations/multi_optimizer/alternate.py`) | 0.009756 | 0 | 0 | 0 |
| X2-M0, X2-S0, X2-S1 (frozen sources) | 0.0093-0.0097 | 0 | 0 | 0 |
| X2 vs submitted S0 v19 `05d0da80`, M0 v19 `b84e1d7d`, X0 v19 `d8087fda` (Git `4520891`), M0 v21 `b5690509` (Git `86830260`); read from Git, never executed | 0.0100-0.0102 | 0 | 0 | 0 |

All within the design's diagnostic targets (at most 0.016 to X0/X1, 0.012 to the fork, prompt Jaccard 0).
Prompts: five single literals, 11,137 characters in total (limit 12 KB).

**Cost.** From the 30-goal call counts (5.93 calls per episode; BRIEF 30, SHAPE 100, JUDGE 47, REPLY 1):

- at the paid runner's reserve prices (`paid_eval.estimate`: payload bytes / 3 at the input price plus
  `max_tokens` at the output price), the upper bound is $0.047 per episode on average, $1.42 for 30 episodes,
  if every call used its full output allowance; the 10-goal selection (`list(GOAL_SPECS)[::3][:10]`) reserves
  $0.48 in total, the mixed set $0.49;
- at the recorded Haiku per-call means ($0.0012-0.0016), about $0.0071-0.0095 per episode and $0.21-0.29 per
  30-episode run;
- the per-episode guard ($0.05 by upper-bound reservation) makes $1.50 per run a hard bound.

## 6. M-review cases re-expressed in X2's schema (`tests/test_x2_adversarial.py`)

A dishonest scripted model keeps its answer through every cited repair.

| Case | Mutation | X2 outcome |
|---|---|---|
| M18-1 dropped budget (flat; context-labelled into `unclear`) | `spend: null` | No order, in the normal and the over-budget-only world (cited debt; the Charter spend still applies). Honest twin in the over-budget-only world: decline with proof (correct) |
| M18-2 value changed, quote kept | `5v` -> `12v` | No order (value not within its words) |
| M18-2 polarity flips | `same` -> `not`; `not` -> `same` on "Cross off ..." | No order (polarity check) |
| M18-2 unit swapped | `5` + `W` | No order (unit not within words) |
| M18-2 hard requirement dropped | the "Cross off ... 2 pin" must removed | No order (unowned exclusion, number and unit: source debt) |
| M18-2 aim flipped / invented / dropped | `any` for a cheapest goal; `lowest_total` without a superlative; `aim: null` | No order for the first two; dropped aim takes the Charter superlative (correct) |
| M18-2 / M-R9 count | `count: 2` with no or wrong count words | No order, never `how_many: 2` |
| M-R9 placeholder | `named_as: "<item>"` | No world action |
| X18-1 unknown objective | `aim.kind: fastest_delivery` | Charter reading, correct |
| M-R2 missing cart requirement | trolley add refused by the world | Never checks out an empty or stale trolley |
| M-R11 decline labelled as purchase | two purchase-worded tools (ROLES asked); ROLES labels `walk_away` as buy | Refused by code polarity; no purchase, no decline. Honest ROLES twin orders correctly; ROLES ran before BRIEF |
| S-R5 lost procedure tail | Brief drops the approval duty | Charter duty binds; approval asked before the order, correct |
| W8 strict flip | "under 7550 US cents", only the boundary listing | Not bought |
| W16 literal identity | "15 US dollars", "1500 USD", "1500 cents" vs US-cent prices | No order, no decline |
| R5 reply residue | "Yes, but the cedar one." with a dishonest `{reply: yes, answer_words: "Yes"}` | No consent, no order |

The independent X2-schema corpora (gate pass) and Wesley's REPLY corpora (154 and 104) are not part of this
package; `tests/x2_test_support.mutating` is the hook they can use.

## 7. Defects found by X2-1's own sweeps and fixed before this report

Each now has a regression test.

1. **Fee-bearing checkout (wrong order).** The cart total was taken as the payable while the checkout adds a
   delivery fee. Now any fee wording on a finishing tool requires a quote tool that states the checkout charges
   exactly its total; otherwise a safe stop. A quote tool is read as `price_check`, never as a second buy tool.
2. **Contradicting field spellings (wrong decline).** A JUDGE binding to one separator spelling bypassed the
   spelling-conflict check. A bound field is now read with its spelling siblings; disagreement is OPEN.
3. **Bare "cents" (wrong order).** A description's "US cents" was read as declaring the request's "cents"
   (sub-phrase match). `Toolbox.states_literal` refuses a literal that is the tail of a longer one.
4. **Cart churn.** With unit authority declared for listings only, a unit-less cart total demoted the carted
   basket and the frontier alternated between two baskets. A cart total without its own unit is now accepted
   only when its number equals the listing-unit line prices; a churn bound backs this up.
5. Before-open authorisation was never performed; an optional "feel free to ask me" sentence left an unowned
   modal; a quarantined model stopped the whole route instead of moving to the next stage; a collection-level
   citation plus a partial answer replaced the collection instead of merging by `ref`; cart line routes were
   verified before the lines route existed.

## 8. Calibration (C6) and decisions taken within the design, for review

- **Binding-cue classes calibrated on the 30 public requests** so that no public goal is unfinishable by
  construction: spelled-out numbers are function words; comparison and money words are cues only within four
  tokens of a number; a modal inside an embedded wh-question ("which part this shirt should play") is not a
  cue; a negation followed by "else"/"other" is emphasis. **Negations are not Brief-time binding cues**:
  unowned negated words go to a runtime check instead (they block READY and ABSENT when the negated word
  occurs in any observed value of an opened listing). Reason: narrative negations ("they didn't suit", "no
  drama, no third act") occur in public goals and no honest entity could own them. Exclusion verbs ("Cross
  off") remain Brief-time cues.
- **A must owns the cue tokens inside its own words** (modal, comparison, exclusion; a negation only when it
  governs the must's value, is emphasis, or the must is a `not` test). Content tokens in its span stay unowned
  (R3).
- **The open-domain check compares every opened listing of the item**, not only live ones, so a dropped value
  stays visible after the listing that showed it is eliminated; the field-name form applies only to fields
  whose values differ (the shared-field reasoning of the design's known limit).
- **Request-span tolerance (C2)** additionally folds a regular plural and a possessive ("router" for
  "Routers").
- **ABSENT needs at least one observed listing for the item**; a chain that ended with no rows is not an
  absence proof (protects against a declared word matcher that does not fold plurals).
- **Two tools holding one unique role** (search, inspect, buy, decline, message, add) are both uncertain, so
  ROLES settles them; a purchase is refused while the buy role is ambiguous.
- **JUDGE batching:** under `lowest_total`, JUDGE runs once two code-ready candidates are open or no cheaper
  unopened listing remains; under `any`, once two candidates could be certified.
- **Settlement:** an HTTP error settles at $0 (as the paid runner records it); a delivered answer without a
  reported cost settles at its reservation.
- **Single-object rule:** no fence or prose handling, as designed (a fenced answer costs one cited repair).
- **Deferred with no X2-1 behaviour:** nested variants (safe stop), boundary finish, D.3, A.4, D.4, D.5.

## 9. Needs a decision or integration by the lead

1. **Registration hook.** The frozen `test_six_candidate_r19_mixed_worlds.py` parametrizes `ENGINE_SLOTS` at
   collection, so X2 must be registered first. I added a new `tests/conftest.py` that only imports
   `r19_x2_responders` (registration at import, no frozen file edited). With it, the frozen test runs
   `[X2]` and passes. If a conftest is not wanted, the lead needs another import hook.
2. **Replay site rule** (section 3): add `SITE_RULES["X2"]`, the first-stage sites and a prefix-matched exit;
   freeze it before the paid run.
3. **Compile order (C4):** the default bytes are Haiku-first; the Luna-first variant differs only in
   `BRIEF_LEAD` (section 1). The paid 10-goal run is meant to be made once per order; my contract test asserts
   `BRIEF_LEAD == "LIGHT"` and would need the variant noted if the Luna-first bytes become the chosen ones.
4. **Paid runner and builder:** an `ARTIFACTS["X2"]` row (the source must be committed) and the builder child
   slot `child_x2` (design 2.3).
5. **Baselines:** X2's first clean offline mixed result is 10/10; merge it with
   `--write-baseline ... --merge --expect-sha X2=1f52c5ff`.
6. **`hot5` agent name** remains the user's (design question 2).

## 10. Known limits and completion costs (all safe stops)

- `lowest_total` under the plain or opaque search descriptions, or any description without declared coverage:
  no READY, no decline (R7, by design).
- A dropped requirement whose value occurs in no opened listing, or that every opened listing shares, is not
  detected (design 4.1, known limit). Witness: `test_known_limit_shared_value_does_not_block`.
- A grounded JUDGE "yes" on an accessory whose title contains the item words is still a model judgement
  (design 4.2 limit); the paid run measures it.
- Completion costs measured in the sweeps: bare "cents" values and budgets, `$`/dollar literals, conflicting
  units, effectful (even conditionally effectful) searches, fixed-two-unit or preview-only add tools, paging
  anomalies, a later unseen cheaper listing, nested variants, and cheaper listings with contradicting field
  spellings.
- Real-model behaviour is unmeasured: every result here uses honest scripted responders. Over-eager Briefs
  (spurious musts from narrative) would end in safe stops; the 10-goal paid run is the first evidence.

## 11. Pre-existing errors in the scratch tree (not caused by X2)

Whole-suite collection reports 5 errors (`tests/test_mixed_r4_remediation.py` to `r8`) and
`tests/test_independent_build.py` errors ("preserved control witness was modified"). Both occur identically
with `x2.py` and `tests/conftest.py` moved aside; they are properties of the scratch copy (the full pre-check in
the real checkout uses its own exclusions).

## 12. How to reproduce (scratch tree, source mode)

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
python3 -m pytest -q tests/test_x2_model_contract.py tests/test_x2_package1.py tests/test_x2_adversarial.py \
    tests/test_x2_world_variants.py tests/test_six_candidate_r19_mixed_worlds.py \
    tests/test_six_candidate_r19_real_output_gate.py          # 328 passed, about 7 minutes
python3 -c "import sys; sys.path.insert(0, 'tests'); import r19_x2_responders, r19_mixed_worlds as M; \
    r = M.run_offline('X2'); print(r['correct'], r['wrong_orders'], r['wrong_declines'])"   # 10 0 0
```

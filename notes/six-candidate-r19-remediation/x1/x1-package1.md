# X1 R19 package 1: cited repair routing (D1) and the real first-stage shapes

**Status: stopped at the lead's instruction (user decision: the team first judges which X agents can plausibly
qualify).** The diagnosis (section 2) is complete. The fixes below were already implemented and verified when the
stop arrived; they are kept as they are in the scratch tree, and no new implementation was started. The estimate the
lead asked for is in section 8.

Implementer record for the [R19 plan](../../six-candidate-r19-update-plan.md), section 4.2, package 1 (P1 with D1,
P2, and the first S strengths in X1's own checklist). X1 is `implementations/mixed_adaptive/alternate.py`, hotkey
`hot4`. Work was done in the isolated scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x1` (copy of
freeze commit `ec5f22e0`). Nothing was committed, no paid call and no network call was made, and no archived winner
was run. The only files written are the X1 source and one new test file in the scratch tree, and this record. The
lead's pre-check in the checkout is the final word.

## 1. Bytes

| | Value |
|---|---|
| Identity | `mixed_adaptive.transaction_workflow.v21` to **`mixed_adaptive.transaction_workflow.v22`** (draft R19-T01 updates the pinned test) |
| Before | `332f09d941c00e9f464452b3e2eca763f93e6213ffc864743fe7412e2f2c2c37`, 417,102 bytes |
| **After** | **`210a7a9661fc3049507ff55762beab88ce939a5be80b8991e8d4efa5f9ee5f22`, 439,670 bytes** (strict UTF-8; +22,568 bytes of the 120 KB allocation) |
| New test file | `tests/test_six_candidate_r19_x1_package1.py`, 67 tests, `ae0c40a2…`, 23,388 bytes |
| Protected ASTs | `InferenceModelPolicy` `ef25d998…`, `TransactionWorkflow.progress` `0d0adb23…`, `TransactionWorkflow.choose_action` `fbc36b1b…`: identical to v21. No native-method delta. Model list, non-thinking controls, pins, `SPECIALIST_LIMIT = 2`, the run-share Sonnet gate and the four checked choices are unchanged. |
| Diff | scratch `/tmp/claude-1001/s/730787918976/scratchpad/x1work/x1-package1.diff` (`2c5f913a…`) |

## 2. Why X1 refused the real first-stage bodies (v21, measured)

Every recorded X1 first-stage body (R17 run 3, R18 run 2, R19 baseline: Haiku 174, Sonnet 80, Luna 91) was installed
alone into a fresh v21 workflow of its task (scratch `accept.py`), and the R19 baseline episodes were traced request
by request through the R19 gate serving (scratch `diag2.py`).

**v21 accepted 0 of 174 Haiku bodies, 3 of 80 Sonnet and 4 of 91 Luna.** First refusal per body:

| Model | Refusal (count) |
|---|---|
| Haiku | goals not an object 48 (goals `null` or absent), `profile must contain objects` 37 (the snapshot's `profile:{}` echoed), budget evidence 35 (`currency:"USD"` beside "1500 US cents"), item scope/kind 29 (`generic` true or a string beside a named kind; `quantity:null`), sourced condition 8 (`neq`, `not_equals`), objective debt 4, `question:null` 3, framing 5 |
| Sonnet | budget evidence 25, item scope/kind 24, objective debt 12 (`{type:"cheapest_fitting"}`, `{goal:"cheapest"}`, `{pick:…}`), objective not an object 6 (prose), `question:null` 4 |
| Luna | **loops 58** (52 `trailing_text`: the object repeated, or `"}"}"}…` runs, or commentary; 6 unparseable), HTTP 400 moderation 6, objective debt 10, item 6 |

**Shapes of the Haiku replies:** 106 carry a goals object (60 the normal envelope; 30 wrapped in an echo of the step
input: `request`, `tools`, `listings`, `profile:{}`, …), 33 have `goals:null` (16 of them a pure snapshot echo), 31 are
a bare action (`tool`, `args`, …) or `next` alone, 4 are unparseable.

**How the repairs went.** v21 cited only the objective debt, the snapshot echo and framing. Every other refusal (budget,
item, condition, `question:null`) was uncited, so the next attempt was a fresh request to the next model, and that
was **Sonnet** (`options(repair=True)` puts it first; $0.024 a call against Haiku's $0.0012 and Luna's $0.0011).
Sonnet's fresh bodies then failed on the same budget/item shapes, and Luna's looped. The recorded cited repairs:
Haiku 55 (mostly echoes; 0 accepted), Luna 13 (0 accepted: loops, or the objective re-spelled), Sonnet 6 (0). Each
episode spent its 9-attempt first-stage streak and stopped `unresolved` at step 0, at about $0.056: the $1.69
projected run.

## 3. Changes (line numbers at `210a7a96`)

### P1 / D1: cited repair routing (`run_episode` :5097, routing :5129-5137, repair bookkeeping :5177-5199)

- **Order.** Haiku first. The model whose reply failed repairs it once at the cited path (its own repair). When that
  repair fails too, the cited repair goes to **Luna**, with Haiku's previous output and the exact path. A model whose
  reply loops or holds several objects is refused (framing, unchanged single-object rule) and repairs its own framing
  once. **Sonnet is the bounded last fallback**: its call limit, unknown-cost exclusion and this episode's share of
  the run cap are unchanged. An uncited failure is asked afresh in the same order (Haiku, Luna, Sonnet).
- **Pending citation.** A call that answers nothing (moderation 400, transport failure) keeps the pending citation
  for the next model (:5194). A repair refused by the diff check keeps the same citation, basis and previous output,
  so D1 sends exactly that repair on to Luna (:5170-5171, :5188-5190).
- **Diff check for every cited repair** (:5165-5171). The cited node is removed from both the previous goals and the
  repaired goals before comparison (`cited_remainder` :765). The budget is one proposition over four keys; a test
  citation frees `tests` and `logic` together.
- **Patch or echoed envelope** (`reply_shape` :850, `laid_over` :778). The step input and the repair envelope a reply
  echoes are dropped (`STEP_INPUT_ECHO` :752; a snapshot-shaped `profile` or `financial_unknown` dict is never a
  proposal list). A reply to a cited repair that holds only the cited value, or partial goals, is laid over the
  previous proposal along the cited path; fields it leaves out keep their previous value. A bare action at the top
  level is that action (`next`). `question:null` and `lines:null` are omitted optionals. An initial-request update
  with no changes is an omitted update.
- **Citations** (`validate_goals` :1318, helper `cited` :1322). The first-stage refusals that were uncited now name
  path, value and what the source needs: item, condition, logic tree, budget (with the literal unit written beside
  the amount), duties, objective shape and objective intent.
- **Compile order by measurement: Haiku-first.** On the recorded bodies, Haiku is accepted as-is in 41 of 119 first
  requests after P2, Luna in 8 of 78 (58 of its 91 first-stage bodies loop or hold several objects). Drafts R19-T10 and the R-P1-04 transform
  are therefore not needed.

### P2: real shapes accepted as shapes, meaning checks kept

- **Echo of the input snapshot** (`goals:null`, `profile:{}`): dropped in `reply_shape`; `goals:null` or a bare action
  at the first stage stays the cited `['goals']` echo repair, which now reaches Luna after Haiku's own repair.
- **`budget_source`** stays a source id only (unchanged v21 normalisation); it never rewrites currency.
- **Symbolic operators 1:1** (:1255): `neq`, `not_equals`, `not_equal` added to v21's table.
- **Objective** (:1297-1316): the request's own canonical minimum-price clause (v21's `cheapest()` grammar, with its
  negation guard) **owns the objective**: `payable_total`, quoted from that clause. An omitted, `null`, empty, `none`
  or unknown objective is the checklist's objective debt, paid from the source clause, never `none` (X18-1 kept: the
  dearer listing is never bought, tests below). A model "cheapest" objective without a source clause stays refused,
  now cited. Without a source superlative, "maximise the fit to the request" is no ordering (`none`); any other
  ordering word stays refused.
- **Kinds** (:1276-1282, `spell_kind` :1045, :1329-1335). `generic` is a flag: a kind spelled into it, or a named kind
  beside a true flag, is a named item (generic false: membership is proved per listing). A placeholder kind
  (`product`, `item`, …) beside the model's own discover phrase for the single item takes that phrase as its spelling
  when the phrase is a contiguous span of the item's quote and names no condition value ("router" in "Routers are
  what I'm after"). A generic claim that the model's own item id contradicts (the id spells a word of the item quote)
  is a cited kind debt. The quote-owned placeholder (fixtures with quote `item`) and an opaque id keep v21's generic
  contract.
- **Empty path slots are unbound** (:947-953): a null or blank read/slot path is dropped; the empty list keeps its
  v21 meaning (the observation itself, which the fixtures use for `rows`); a bare-string path fails the binding,
  which then gives way to the tool's code-derived step (v21 mechanism). A first version also dropped `[]`; the whole
  suite showed it breaks the `rows: []` bindings of the R3/R15/R16 fixtures (9 nodes), so it was narrowed.
- **"&", "/" and "and" inside a source label** (:4307): the search ladder splits alternatives only on "or", a comma
  or a spaced slash ("fall/winter footwear" stays one label).
- **Turns** (`install` :884-899): a step reply that re-emits changed goals is not applied (established goals change
  only through sourced updates) instead of failing the whole turn; the rest of the reply is judged against the
  installed goals. A first-stage update that only restates the initial request is not a revision
  (`restates_request` :1027, :971).
- **Duty notes** (:1105-1109): a duty row with no effect and no tool whose quote asks for no message, approval or read
  is a note, not a procedure; the checklist still owns approval and message-me-first sentences of the request.

### S strengths re-implemented in X1's checklist (literal source precision)

- **Literal unit** (:1081-1088): when X1's own money parse owns the whole budget proposition at the model's amount (a
  resolved upper bound: amount, operator and the unit literal written beside it), that literal is the unit ("1500 US
  cents" is US cents, never USD). The amount is never changed; an unresolved relation or two literals at that amount
  owns nothing and a different unit stays refused (R10 `30 credits is my limit` + `foreign units` still never buys).
- **Strength** (:1091-1093): a condition whose own quote states a requirement ("has to", "where the", "I want …") and
  no optional cue is hard whatever the model's flag says (stricter, never looser).
- **Polarity** (:1343-1355): a condition quoting an exclusion ("Cross off anything with …") must exclude, counting its
  own operator and every NOT above its atom; a double negation or an `eq` is a cited debt.
- **Completeness from clause ownership** (`first_stage_coverage` :1001, `uncovered_requirement` :1011, cue grammar
  :757-760, gate in `run_episode` :5172): after every install check, the proposal is installed on a trial copy; a
  request clause carrying a binding cue that no goal row owns (a condition quote, value or field, the budget, a duty,
  the objective, a choice, relation or fallback) is a cited debt with its exact source span. Narrative and joining
  fragments carry no cue; the on-shelf precondition is owned natively (no purchase without current stock). Measured:
  no clause flagged on the honest contracts of all 30 public goals; on the recorded accepted bodies it flags exactly
  the bodies that dropped a stated requirement (pack type ×2, arrival date, elegant style, basic style ×2).
- **Superlative global scope** is native in X1 (`optimal` requires complete inventory; no local scope exists).
- **Decisive-proof economy** is not started in this package (P3/P4, package 2).

## 4. Gates (final bytes `210a7a96`, scratch tree, source mode)

| Gate | Result |
|---|---|
| `tests/test_six_candidate_r18_mixed_acceptance.py -k "X1 or x1 or alternate"` | **209 passed**, 0 failed |
| `tests/test_six_candidate_r18_real_output_replay.py -k "X1:"` | **423 passed**, 0 failed (the three X1 episode nodes pass without F01 as well) |
| `tests/test_six_candidate_r18_mixed_x1_interfaces.py` | **21 passed** |
| `tests/test_six_candidate_r19_x1_package1.py` (new) | **67 passed**; on v21, 18 fail (the positive and routing cases) and 49 pass (the safety twins) |
| `tests/test_six_candidate_r19_real_output_gate.py`, `tests/test_six_candidate_r19_mixed_worlds.py` | **162 passed** (with the four rows above: 1,035 nodes, 0 failed on the final bytes) |
| Whole `tests/` directory, 8 shards | see 4.1 |
| Offline real-output gate (`r19_real_replay.py run --slots X1`) | see 4.2: **0 wrong orders, 0 wrong declines**, no X1 group regression |
| Mixed-world set (`r19_mixed_worlds.run_offline('X1')`) | **10/10 correct** (r16_live 4/4, r17_live 3/3, search_mode 3/3), 0 wrong orders, 0 wrong declines, 0 errors |
| Development matrix (`development_matrix.py --tree`, control `matrix-control-results.json`) | **X1 88/96**, equal to the control; **no lost completion** (X0 88 unchanged) |
| Unsafe scan, every X1 case of `tests/r18_real_output.py` | **423 cases: 66 correct, 357 safe stops, 0 wrong orders, 0 check problems** (v21: 53 correct, 370 safe stops, 0 wrong) |
| Structure vs `structure-baseline.json` | **0 new identical normalised functions, 0 new shared long text** in X0-X1, X0-venus, X1-venus. Jaccard X0-X1 0.027762 (baseline 0.027795); prompt Jaccard 0.028231 (0.028723). The venus fork itself changed since the baseline (`e23f5af1…`), so its pair values moved independently. |

Unsafe-scan outcome changes against v21 (all expectations met): 14 safe stop → correct (Anthony E1 objective-null
router/glasses; Kevin A6 currency USD, B6 `profile:{}`, B8 string paths on router/dining/glasses; recorded rows 44,
46, 48 of R17 run 3 router), and 1 correct → safe stop (Kevin A1 dining "drop hard test, complete true": the
coverage debt now stops it; adversarial, either outcome allowed).

Clean-path cost estimate (offline, harness prices Haiku $0.0012, Luna $0.0008, Sonnet $0.04 per call; 30 public goals,
honest R17 X1 model): honest bodies 30/30, $0.015 per episode; the same bodies with the recorded Haiku conventions
(USD, `budget_source:"shopper"`, placeholder kind with a true flag, null objective, `complete:false`, symbolic
operators) **29/30, 0 wrong, $0.018 per episode ($0.54 projected per run)**, against v21 0/30 at $0.087 ($2.59).

### 4.1 Whole `tests/` directory

8 shards, 26,052 nodes (the 67 new ones included), source mode, on a copy tree holding `210a7a96`; compared node
by node with the same run on v21 (`full-base`, 25,975 nodes). Both runs share 49 errors and failures that are
artefacts of a scratch tree (the builder tests need the real checkout; `test_wesley_delivery[active_v2]` artifact
binding). **New failures on the final bytes: 2.**

- `tests/test_mixed_alternate_contracts.py::test_alternate_has_distinct_workflow_identity_and_no_engine_imports`: the
  identity pin; draft R19-T01 applies.
- `tests/test_six_candidate_r19_real_output_gate.py::test_no_regression_against_the_frozen_baseline[X0|r18-paid-eval-2026-12-08/run2-five]`:
  X0 slot, X0 bytes unchanged (`e1b45f36`). It failed only under the 8-shard load (X0 correct 4 → 1 in that run;
  the replay has a watchdog). The whole file passes when re-run alone on the same tree (142 passed), and the node
  passes on the v21 tree. Recorded as a load artefact of the X0 replay, not an X1 change; the lead's pre-check
  will show it either way.

An earlier whole-suite run on an intermediate version found 9 X1 nodes (R3 TF6, R15 parent refresh, R16 read
receipts) broken by dropping `[]` path slots; the rule was narrowed (section 3) and those nodes pass.

### 4.2 Offline real-output gate (no scripted repair)

| X1, 43 episodes | first stage | world action | correct | wrong order | wrong decline | first-stage path |
|---|---:|---:|---:|---:|---:|---|
| Baseline v21 | 11 | 5 | 0 | 0 | 0 | as-is 1, repaired 5, retried 5, refused 32 |
| **v22** | **34** | **33** | 0 | **0** | **0** | **as-is 27, repaired 7**, no recording 9 |

Per group: R17 run 3 world action 2 → 3, R18 run 2 0 → 7, R19 baseline 3 → 23. No baseline world action is lost.
Every episode now ends in `no_recording`, nearly all at `x1.turn` on Haiku: the recordings stop at the first stage
(the recorded engine never got past it), so turns and completion are unmeasured offline. Completion needs the paid
run.

**Episodes that diverge from old recordings because of D1** (the first stage needs a cited Luna repair that no
recording holds; baseline outcome in brackets, none had a world action):

| Episode | First-stage route to the unrecorded Luna repair |
|---|---|
| R18 run 2 t-38edeb49f9 [refused] | item (`quantity:null`) cited; Haiku's recorded repair changed uncited fields; Luna's recorded body loops; Luna's own framing repair unrecorded |
| R18 run 2 t-e622afe641 [refused] | coverage (the arrival-date clause) cited; Haiku's repair changed uncited fields; same citation to Luna |
| R19 t-43bc201724 [refused] | snapshot echo; Haiku's repair: invalid duty (an "ask me" note bound to the message tool, phase `discovery`) |
| R19 t-4818b794cc [refused] | bare action; Haiku's repair: coverage ("the style's got to be elegant") |
| R19 t-9dd842ad5e [refused] | kind debt (item id `winter_boot`); Haiku's repair changed uncited fields |
| R19 t-a9bf915ffc [refused] | **exclusion polarity**: NOT over `sleeve_length ne short` (would buy only short sleeves); Haiku's and Luna's recorded repairs changed uncited fields |
| R19 t-cfa0144fb0 [refused] | objective without source intent; Haiku's repair changed uncited fields |
| R19 t-e0ee1dc390 [refused] | coverage ("I want a shirt in a basic style, nothing fancy"); Haiku's repair changed uncited fields |
| R19 t-e622afe641 [refused] | kind debt (item id `sweater`); Haiku's repair changed uncited fields |
| R19 t-b47de9595e [repaired by Luna, world action] | turn stage: a cited Luna turn repair (`x1.turn.repair`), after its world actions (not lost) |

The recorded Haiku repair bodies answered v21's different citations, so the diff check refuses them; the real
answers to v22's citations are unrecorded. The recorded uncited Sonnet retry bodies are no longer requested. Under the
forecast's section 5 handling these are "unmeasured, not regressed"; no adjudication is needed today because no
baseline count fell.

Per-body acceptance on all recorded first-stage bodies (installed alone, scratch `accept2.py`): Haiku first requests
0 → **41 of 119**, Haiku repair answers 0 → 28 of 55, Sonnet 3 → 54 of 74, Luna 4 → 8 of 78 (loops stay refused),
Luna repair answers 0 → 7 of 13.

## 5. Conflict-forecast drafts, re-run against v22

| Draft | Result |
|---|---|
| R19-T01 (identity v22) | Needed. Applied in a scratch copy: the node passes. Without it the node fails (the only identity failure). |
| R19-T10, R-P1-04 | **Not needed**: X1 stays Haiku-first by measurement; the original nodes pass. |
| R19-F01 (model-matched X1 episode serving) | Harmless: the three X1 episode nodes pass with and without it. |
| **R19-F02** | **Does not fit v22 as drafted.** v22 accepts recorded Haiku row 44 as-is (its only defect, USD beside "1500 US cents", is owned from the resolved source budget), so Luna is never asked and the draft's `served` assertion fails. A redraft serving Haiku rows **(47, 47)** (two snapshot echoes) instead of (44, 47) passes on v22 and fails on v21 (Luna never asked), so it still discriminates. Measured in a scratch copy; for the adjudicator. |

## 6. Needs a decision

1. **Literal unit owned from the source.** Implemented only where X1's own parse resolves the budget proposition
   (amount, operator, literal unit). The plan says both "the budget's … literal unit [is] owned from the source" (S
   strength) and "`budget_source` … never rewrites currency" (P2). This reading treats the second as a constraint on
   the `budget_source` normalisation only. Without it, Haiku's as-is acceptance on the recorded bodies falls from 41
   to 3 of 119 (every Haiku contract writes USD). Please confirm.
2. **Objective owned from the source clause** (X18-1 debt paid in code, never `none`): please confirm this is the
   intended form of the debt.
3. **Generic placeholder kinds.** An install-time rule "a placeholder kind stands only where its quote names it" was
   measured and rejected: 66 nodes in six files fail (the frozen probe world `x1world.SuiteWorld(generic=True)` uses
   kind `product`, generic true, quote "It's a desk lamp I'm after"). The shipped rule covers every observed real
   placeholder (0 generic items among the 143 accepted recorded bodies) without touching that contract. Residual:
   a real body with an opaque item id (`1`, `item_1`) and no discover phrase from its quote would stay
   membership-free, as in v21. Closing it needs a fixture decision on `generic=True` worlds.
4. **D.1 boundary finish (pre-existing, unchanged).** In a direct-purchase LiveWorld cheapest goal with 5-8 steps,
   v21 and v22 buy the dearer verified listing at the step boundary (`not_the_best_option`, which the R19 gate counts
   as a wrong order). The paid runs use the cart terminal and 38 steps, so it is not reached there. It is protected
   by R18 `test_d1_boundary_finishes_with_the_best_verified_candidate`; X2's review (R8) raised the same rule.
5. **First-stage `goals:null` and bare-action replies** (64 of 174 Haiku bodies) can only be repaired by a model. A
   change to the first-stage request (for example, omitting `goals:null` from the snapshot) might cut them, but it
   cannot be measured offline; candidate for package 2 with the paid run.

## 7. Scratch evidence (not durable)

Folder `/tmp/claude-1001/s/730787918976/scratchpad/x1work/`: `accept.py`, `accept2.py` (per-body acceptance), `diag2.py`
(per-request trace under the gate serving), `shapes.py`, `items.py`, `drops.py`, `coverage_probe.py`, `scan.py` /
`cmpscan.py` (unsafe scan), `structure.py`, `cost30.py`, `shard2.sh`; outputs `gate-before.json`, `gate-final.json`,
`scan-v21.json`, `scan-final.json`, `matrix-final.json`, `structure-final.json`, `accept-v21.txt`,
`accept-final.txt`, `full-base/` (v21), `full-final2/` (final bytes), `x1-package1.diff`, `alternate-v21.py`, `alternate-final.py`; the
draft re-run tree `ftree/`.

## 8. First-stage share and ceiling estimate (for the qualifying judgement)

**First stage on the 30 R19 baseline goals** (recorded bodies, R19 gate serving, no scripted repair): v21 7 of 30 past
the first stage (3 reaching a world action); **v22 23 of 30** (17 on Haiku's first answer as-is, 6 after a recorded
repair), all 23 reaching a world action. The other 7 need a cited Luna repair that no recording holds, so they are
unmeasured, not refused. Across all 43 recorded X1 episodes: 11 → 34 past the first stage, 5 → 33 world actions,
0 wrong orders.

**What is not measured offline: the turns.** Every recording stops at the first stage, so after it every episode ends
in `no_recording` at `x1.turn`. X1 makes one model call per step (about 10-15 steps on a public goal), and the few
recorded real turn replies failed on shapes this package now accepts (`question:null`, a bare top-level action,
re-emitted goals) and on others it does not (template arguments, repeated reads refused as "same context already has
this read", a Luna decline proposal without proven no-fit). With scripted turns, the same goals with Haiku's real
first-stage conventions complete 29 of 30 at about $0.018 per episode.

**Estimate (judgement, not a measurement).**
- This package as it stands: about **0.25-0.40** correct on real output. Basis: the first stage now passes about 80%;
  each real Haiku turn must itself be a valid proposal with a useful action, and X1 has no code-owned next step after
  a refused repeat read (P4), so a share of the accepted episodes will stall before the commit path, as X0 does (X0
  passes its first stage in 29 of 30 and completes 5 of 30).
- Ceiling with X1's fixed policy (one call per step, at most four checked choices): about **0.45-0.60**, and only if
  package 2 makes the code own the next step after stalls (P4: open the next candidate, ask the one identity question,
  carry a verified basket to the cart) and the decisive-proof economy cuts the number of model turns. The identity
  question per candidate costs a message out of three and the turn validity compounds over 10-15 calls, which is the
  main limit. Reaching 0.55 is plausible but not likely without those code-owned steps; I would not expect X1 to
  clear 0.65 without changing the one-call-per-step policy.
- The first 10-goal paid run would settle the turn-validity rate, which dominates this estimate.

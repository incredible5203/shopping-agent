# R19 remediation record (implementer: Wesley)

Implementation and evidence record for the
[R19 update plan](six-candidate-r19-update-plan.md) (X family, consolidated
and confirmed by the user on December 8, 2026). Wesley implements and builds;
Kevin, Wesley and Anthony review the frozen builds in their own sessions.
Times are UTC.

## 1. Start (December 8, 2026, 18:02 UTC)

- **HEAD:** `676646f6` ("Consolidate the R19 plan for the X family").
- **Concurrent work:** the fork track (`forks/venus/`, Wesley's fork session)
  commits in the same checkout; it touches no X-family file. No other process
  writes `implementations/mixed_adaptive/`.
- **Starting heads** (plan section 1):

| Agent | Hotkey | Identity | Source commit | SHA-256 |
|---|---|---|---|---|
| X0 | `hot3` | `mixed_adaptive.orchestrator.v24` | `f2eeb389` | `e1b45f36…` |
| X1 | `hot4` | `mixed_adaptive.transaction_workflow.v21` | `ebf712d2` | `332f09d9…` |
| X2 | `hot5` | new, version 1 | — | — |

- **Planned identities:** X0 v25, X1 v22, X2 v1 (plan section 7).
- **Paid budget:** a $30 hard limit for the cycle, enforced by the R19 runner's
  cycle ledger (`submissions/r19-paid-eval-2026-12-08/cycle-ledger.json`).

## 2. Before any source edit (plan section 5, step 1)

| Item | Owner | Status |
|---|---|---|
| Baseline paid run, X0 v24 and X1 v21, 30 goals each (step 2; started early because it needs no source edit) | lead | done 18:14: X0 v24 5/30, X1 v21 0/30, 0 wrong orders, $2.79 ([run1-baseline](submissions/r19-paid-eval-2026-12-08/run1-baseline/)) |
| Conflict forecast and adjudication (section 6.1) | independent adjudicator | done ([conflict-forecast.md](six-candidate-r19-remediation/conflict-forecast.md)): drafts R19-T01-T10 (T09/T10 conditional) and R19-F01-F05; one item (C-1) decided by the user as D7 |
| Fixture feasibility check (section 6.2) | real-output gate pass | done ([fixture-feasibility.md](six-candidate-r19-remediation/fixture-feasibility.md)): 389 positive X nodes checked; 23 nodes in 14 entries fail (served model, scripted-repair-only passing paths); sent to the adjudicator |
| Offline real-output gate, frozen (section 2) | real-output gate pass | built (`tests/r19_real_replay.py`, `tests/test_six_candidate_r19_real_output_gate.py`, 129 nodes, about 14 s): no scripted repair, no honest stand-in, `no_recording` counted apart; baseline X0 13/73 correct (67 act), X1 0/43 (5 act), 0 wrong orders and declines |
| Mixed-world robustness set, frozen (section 2) | mixed-world pass | built: seed 20261208, 10 goals over r16_live 4, r17_live 3, search_mode 3 ([mixed-worlds.md](six-candidate-r19-remediation/mixed-worlds.md)); offline honest baseline X0 10/10, X1 10/10, 0 wrong; paid `mixed_paid.py` dry-run checked |
| Pre-check command for the X set (section 6.3) | lead | written ([precheck.py](six-candidate-r19-remediation/precheck.py)); structure baseline frozen (X0-X1 0.0278, X0-fork 0.0118, X1-fork 0.0074, 0 identical functions) |
| X2 design document, reviewed (section 4.3) | X2 design pass | reviewed ([review](six-candidate-r19-remediation/x2-design-review.md): approve with eleven required changes, all settled in the revised design `aae8647c`); the `hot5` agent name stays with the user at registration |

### Pre-check trial on the starting heads

`precheck.py` (before the shared-long-text check was added) ran 18:31-18:52
UTC on X0 v24 and X1 v21: clean. 28075 nodes executed with 0 failures,
including the new real-output gate (129), the mixed-world set (33), the R18
real-output replay (2756) and the R18 MIXED acceptance (469); no matrix
completion lost (X0 88, X1 88 of 96); no new identical normalised function.
The structure baseline was then rewritten with the shared long-text sets
(X0-X1 already share 45 long string constants, all regular-expression
grammars from before R19; they are the baseline, and any new one fails).

### Decision (user, December 8, 2026)

- **D7, P3 as a priority, not a ban** (conflict forecast C-1): recorded in the
  [plan](six-candidate-r19-update-plan.md#8-decisions-recorded).

## 3. R19 registries, freeze inventory and checkpoint (December 9, 2026)

Set up before any R19 source edit, in
[six-candidate-r19-remediation/](six-candidate-r19-remediation/), adapted from
the R18 checkpoint. Nothing was committed.

**Created:**

| File | Content |
|---|---|
| `before.json`, `make_inventory.py` | Inventory of the freeze commit `ec5f22e0`, read from Git objects: 170,857 tracked files (mode, blob, bytes); X0 v24 and X1 v21 (bytes, SHA-256, model-policy AST, the R18-listed protected native ASTs); X2 planned (`x2.py`, `agent_v2.py`); S0, S1, M0 and M1 sources and artifacts with SHA-256 and their R18 heads; the frozen fixture sets; the public reference pin `6b1342b5` |
| `approved-test-transforms.json` | No transforms yet. Witness `676646f6` (the forecast's; every original test file is byte-identical there and at `ec5f22e0`). R19-T01-T10 listed as pending drafts with their packages |
| `frozen-fixture-transforms.json` | R19-F03, F04 and F05 applied, exactly as drafted (`freeze_witness` `676646f6`). R19-F01 and F02 pending (package P1-X1) |
| `post-freeze-test-revisions.json` | Empty. For later changes to R19-authored tests, such as X2's replay site rules |
| `native-method-deltas.json` | Empty `deltas` (R15 format). X0's D2 scheduler entry lands with its package. `declared_protected_methods` takes X2's methods after X2-1 (design section 7.4) |
| `model-policy-deltas.json` | D1: X0 `agent.py`, X1 `alternate.py` and X2 `x2.py` may change their `InferenceModelPolicy` |
| `identities.json` | Starting X0 v24 and X1 v21. Planned and final X0 v25, X1 v22 and X2 `mixed_adaptive.joint_frontier.v1`. Frozen S/M identities. Empty `advances` |
| `checkpoint.py` | Stages `source` and `final` (see below) |

**Checkpoint rules** (`checkpoint.py source|final`):

- `before.json` must equal the freeze tree.
- Every original file is unchanged except these authorised changes:
  - the X sources, their artifacts and the mixed manifests;
  - the global manifests, with S/M rows unchanged;
  - the builders, with S/M identity literals unchanged and X literals following their sources;
  - append-only files: `AGENTS.md` and this record;
  - the paid-run ledger and `real-output-baseline.json`, where existing entries are never rewritten;
  - the paid runners and `precheck.py`, whose revisions are reported;
  - tests, which must equal their witness plus the R19 registry transforms (approved, frozen-fixture, then post-freeze, from one witness per path that holds the freeze bytes);
  - the fork track (`forks/`, `notes/submissions/fork-*`, `notes/fork-similarity-calibration/`) and other operators' committed changes, both reported.
- S0, S1, M0 and M1 sources and artifacts are byte-identical to their R18 heads, and no file is added to their folders.
- Model-policy ASTs change only for authorised sources.
- Protected native methods change only through an exact before/after delta. A stale delta, or a delta for an unchanged method, fails.
- Identities: an X source whose bytes are unchanged keeps its starting identity. Once its bytes change, it carries its final identity, which is the planned identity plus `advances`.
- Strict UTF-8 sizes: X0 < 880,000 bytes, X2 < 600,000, all < 900,000. Growth against the 60 KB and 120 KB allocations is reported.
- `final` also requires every present X source to equal its artifact, X2 included, with X2's identity in a builder.

**Result.** `checkpoint.py source` passes on the freeze sources (HEAD `ec5f22e0`):

- 170,857 originals were checked, and the only authorised change is `tests/test_six_candidate_r18_mixed_acceptance.py`, reproduced from `676646f6` plus F03-F05 (`ed6853dc…`). The forecast's `53be097d…` also includes F02.
- One tooling revision is reported: the uncommitted X2 row in `paid_eval.py`, which is not part of this work.
- S/M byte-identical; no policy or native change; X0 v24 750,602 bytes, X1 v21 417,102, X2 absent.
- 44 positive and negative scenarios in a scratch clone gave the expected verdict, for example: unrecorded test, scheduler, policy, identity, builder, S/M, manifest, size, ledger and inventory changes fail; exact deltas, advances, appends, X2 v1 and a full final build pass.

**F03-F05 verification** (source mode, X0 v24 `e1b45f36`, X1 v21 `332f09d9`):

- The 6 transformed nodes pass, and the whole file passes (469 nodes).
- The new oracles see what the forecast measured:
  - whitespace: X0 and X1 act before their second request (`log[1] = 1`);
  - truncation: a second first-stage request before any world action (X0 re-asks Luna, X1 Sonnet);
  - multi-object: a cited same-model Haiku repair before any world action.

## 4. Feasibility judgement before further building (user, December 9, 2026)

The user decided to judge first whether each X agent can plausibly pass
qualifying (0.55 on real output) and not to build agents that cannot. X1
package work stopped after its first-stage diagnosis. Paid runs (R16
LiveWorld; records in `submissions/r19-paid-eval-2026-12-08/`):

| Run | Engine and bytes | Goals | Correct | Wrong orders | Projected run cost | Main stop |
|---|---|---:|---:|---:|---:|---|
| run1-baseline | X0 v24 `e1b45f36` | 30 | 5 | 0 | $1.09 | no_progress_stop 22 |
| run1-baseline | X1 v21 `332f09d9` | 30 | 0 | 0 | $1.69 | first stage 30 |
| run2-x0-p1 | X0 v25 `94aabf86` | 10 (fixed set) | 2 | 0 | $1.17 | no_progress_stop 6 |
| run3-x0-v25-30 | X0 v25 `94aabf86` | 30 | 7 | 0 | $1.18 | no_progress_stop 16 |
| run4-x2-v1-30 | X2 v1 `1f52c5ff` | 30 | 0 | 0 | $0.02 | inventory scope incomplete 23, brief debt 5 |
| run5 | X0 v26 `ee5e0f83` | 10 (fixed set) | **5** | 0 | $0.89 | initial plan 2, no_progress_stop 3 |
| run5 | X1 v22 `210a7a96` | 10 (fixed set) | 0 | 0 | $3.19 | unresolved 9 |

On the same fixed 10 goals X0 went 3 (v24), 2 (v25), 5 (v26). X2's live
stops come from shapes the honest offline responders never produce (the
model's rows path carried an extra `view`/`observation` prefix, so X2 read
zero rows; a nonsense must "fit includes fit" became a brief debt), the same
offline-perfect, live-zero pattern seen in S0, M0, M1 and X1 in R18.
Cycle spend after these runs: $5.74 of $30.

**Decision (user):** an in-depth analysis of over-restriction runs first
(`notes/r19-overrestriction-analysis/`); every part it shows needs updating
is updated; only then does the paid judgement restart.

## 5. Over-restriction analysis and the decisions on it (December 9, 2026)

The analysis is in [r19-overrestriction-analysis/](r19-overrestriction-analysis/README.md) (commit `017140ad5`):
a differential against the VENUS fork and an exact-bytes census with 26 ablation variants. X0 refused 247
would-score-1 finish proposals against 29 would-score-0; the blocks are stacked; the real safety rules are the
membership proof, the attribute judgement against the model, the repeated-read refusal and the message reserves;
a latent defect (a hard condition installed soft or dropped) is masked by unrelated gates.

The user decided (plan decisions D8 and D9, about 01:30 UTC):

- X0 takes class A and class B; the source-owned backstop rule is narrowed for X0 only (AGENTS.md updated).
- X1 stops for this cycle.
- X2 gets only the 0-row binding fix, then one paid 10-goal check.

Gate updates that need no decision (standing "earlier detection" instruction): guard precision on real output
joins the offline real-output gate, and the 129-episode adversarial actor corpus moves into `tests/` as a
zero-wrong-order gate. The paid judgement restarts after these updates.

**Decision (user, about 01:40 UTC, plan D10):** the restarted paid judgement runs on the 30 public goals, without a
separate 10-goal stage, and starts only when nothing before it still has to be repeated: X0 v27 and X2 v2
integrated, their own gates and the integrated fast checks green. Both engines run in one batch.


**Where D8-D10 are recorded.** The R19 plan is a protected original of its author (Kevin); the checkpoint refuses
an implementer's change to it after the freeze. Decisions D8, D9 and D10 are therefore recorded here, in
[r19-overrestriction-analysis/README.md](r19-overrestriction-analysis/README.md) section 5 and in the appended
AGENTS.md section "Standing build instructions narrowed for X0"; the plan's own table is left for its author to
update. The rows as the user gave them:

| # | Decision (user, December 9, 2026) |
|---|---|
| D8 | X0 takes the analysis's class A and class B updates. For X0 only, the class B shape-level checks may be relaxed (a value inside its own quote, the clause-ledger refusal and latch, overriding `requirements_complete:false`, prose around the JSON object, an unknown attribute blocking). Zero wrong orders and declines, the membership proof, the attribute judgement against the model, the repeated-read refusal, the message reserves and the R18 section 1 backstops stay. |
| D9 | X1 stops for this cycle. X2 gets only the fix for its 0-row binding defect, then a paid check, and stops if it does not reach X0's level. |
| D10 | Amends D3 and D9: the paid judgement runs on the 30 public goals with no 10-goal stage, started once nothing before it still has to be repeated. |

## 6. X2 package 2 integrated (December 9, 2026)

Record: [x2/x2-package2.md](six-candidate-r19-remediation/x2/x2-package2.md). X2 v2 `mixed_adaptive.joint_frontier.v2`,
SHA-256 `74e863031310df791c550496950e4b320a3d353c493e02fc76caa87a52fd6ecb`, 245,095 bytes.

- **D9 fix.** A model route loses an envelope prefix only when the prefix is literally the path the SHAPE request
  showed (`view.observation`, `observation`). On the 30 run4 recordings 16 episodes now read rows (v1: 0).
- **Plain binding fixes** found in the brief-debt episodes: a unit written onto the number ("5V" with unit "V") and
  a JSON number re-spelled ("6.00" as "6").
- **Safety guard (coordinator decision).** The binding fix exposed a design-table rule that passes `includes "halal"`
  against the value "not halal"; without a guard the replays bought wrong listings (2-3 on the recordings, 188 in a
  world sweep with `includes` briefs). The guard stops a negated occurrence from passing. It is accepted as required
  by the zero-wrong-order strength, which only the user can waive; it is not a design extension. The bytes without
  it must not be evaluated.
- **Results:** honest 30/30; hybrid 4/30 and adapted hybrid 7/30 (optimistic diagnostics), 0 wrong orders and
  declines on every corpus; real-output gate X2 group 31 passed; X2 suites 251 passed; checkpoint passes with X2
  advanced to v2 (one post-freeze revision row for the identity line in `tests/test_x2_model_contract.py`).
- **Next binding rule** (adapted hybrid): the unique code witness for `id` (design 5.2), 6-7 episodes; then the
  deferred wider query (A.4), whole-value cells left open, open-domain words. X2 stays below X0 on the diagnostics;
  per D9 and D10 its 30-goal paid check runs in the same batch as X0 v27 (about $0.02) and decides whether it stops.

## 7. X0 package 3 integrated (December 9, 2026, about 02:55 UTC)

Record: [x0/x0-package3.md](six-candidate-r19-remediation/x0/x0-package3.md). X0 v27
`mixed_adaptive.orchestrator.v27`, SHA-256 `8d92b15ace520af292894b9981b9e2ee7267e1ecb626e910c12ce28b98eb67f1`,
799,386 bytes (+21,591 over v26; 11,216 under the plan's allocation); protected ASTs unchanged.

- **Scope (D8):** the latent defect closed (a request condition is never installed soft or dropped); the F2
  terminal act at every stop path under the full guard; class A (partial patch, reply-condition release for whole
  indifference and bare Yes/No identity answers, search literal from request, record or plan words); class B (first
  JSON object, a value outside its quote when the request states it with unit and polarity kept, advisory model
  clause ledger with code-side dropped-clause detection kept, completeness from code); how-fixes (aisle-only
  guessed field as a prove-only category relation, plural and conjunction kind fold that never accepts an
  Accessories aisle, unit spelling folds). G4 was narrowed: only an observed value with wider wording passes.
- **Corpora against v26 (same harness):** recorded 37 to 39/120 (+12/-10, every loss `no_recording`); hybrid 56 to
  75/120; run5 hybrid 5 to 7/10; honest 30/30; scan 71 to 83/422; adversarial actor 129/129; mixed worlds 10/10; 0
  wrong orders and 0 wrong declines on every corpus.
- **Test transforms:** ten proposals, each a check D8 lets X0 relax, applied with registry rows: approved
  R19-T11 to R19-T17 (original tests), frozen-fixture R19-F06 (supersedes R19-F05's X0 expectation for the
  multi-object reply), and two post-freeze revision rows (package-1 plural fold, package-2 recording divergence).
  Ruled by the coordinator against D8; an independent review is requested.
- **Integrated checks:** X0 package tests 139 passed; transformed groups 843, 469 and 2,756 passed; adversarial
  actor and mixed worlds 166 passed; checkpoint passes (X0 v27, X1 v22, X2 v2). The real-output gate has two X0
  groups awaiting adjudication: R18 run2-five (4 to 2) and R19 run2-x0-p1 (7 to 5), every lost episode ending
  `no_recording` and correct in hybrid. The 30-goal paid run measures the same goals on real output and is the
  adjudication evidence.

## 8. Paid judgement restarted: run 6, 30 goals (December 9, 2026, 02:59-03:04 UTC)

Folder: [run6-x0v27-x2v2-30](submissions/r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30/), build `50da0991b`, the
R16 LiveWorld, 30 public goals per engine, one batch (decision D10). Spent $0.974; cycle $6.71 of $30.

| Engine | Correct | Wrong orders | Wrong declines | Errors / hung | Projected run cost | Stops |
|---|---:|---:|---:|---:|---:|---|
| X0 v27 `8d92b15a` | **18/30 (0.60)** | 0 | 0 | 0 / 0 | $0.94 | `no_progress_stop` 10, `initial_plan_unresolved` 2 |
| X2 v2 `74e86303` | 9/30 (0.30) | 0 | 0 | 0 / 0 | $0.03 | inventory scope 5, no listing observed 4, no certified basket 4, brief debt 3, other 5 |

- X0 rose from 5/30 (v24) and 7/30 (v25) to 18/30 with zero wrong orders; it is above the qualifying 0.55 on the
  public goals and below the plan's 0.65 acceptance (decision D4).
- X2 rose from 0/30 to 9/30 but stays below X0, so under decision D9 it stops for this cycle.
- X2 completed four goals X0 did not (`108f`, `2f74`, `43bc`, `4c41`).

## 9. Independent review of X0 package 3, gate adjudication and the first v27 precheck (December 9, 2026)

- **Review** ([x0/x0-package3-review.md](six-candidate-r19-remediation/x0/x0-package3-review.md)): every transform
  accepted, two with a narrower assertion that is now applied (R19-T14 keeps X1's old expectation; the package-2
  revision requires the `x0.actor` divergence with the listing carted). Three companion tests restore
  acceptance-level coverage of the cited repair with a value the request does not state
  (`tests/test_six_candidate_r19_x0_package3_review.py`). F2, C2 and the kind fold keep their kept properties; six
  non-blocking engine follow-ups are listed in the review's section 5.
- **Gate:** the six recorded X0 losses are adjudicated as unmeasurable on the recording (each ends `no_recording`,
  and four of the goals are correct on run 6's real output). The entries are appended, `add-runs` added run 3 and
  run 6 (run 6 reproduces 30/30), and `tests/test_six_candidate_r19_real_output_gate.py` passes (286).
- **First v27 precheck (02:59-03:14 UTC): not clean.**
  - `tests/test_mixed_v2_remediation.py`, 8 tests (`test_request_coverage_cannot_omit_meaningful_operator[*]` and
    `test_omitted_tail_and_unsupported_target_explain_real_evidence`) still expect the clause-ledger refusal that
    D8 C3 removed for X0. The builder's whole-tree run missed them. They need a D8 transform or the review's
    follow-up 2 (an uncovered clause with a requirement cue still counts as unowned).
  - Shard 5 failed on collection drift: the real-output gate discovers paid runs at run time, and run 6 was being
    written while the precheck ran. **Lesson: never run the precheck while a paid run writes into
    `notes/submissions/r19-paid-eval-*`;** start it after the run has finished.
  - Matrix: no lost completion (X0 88, X1 88). Structure: no new identical function or shared long text.

## 10. X0 package 4 integrated (user: improve with package 4, then the final judgement; December 9, 2026)

Record: [x0/x0-package4.md](six-candidate-r19-remediation/x0/x0-package4.md). X0 v28
`mixed_adaptive.orchestrator.v28`, SHA-256 `78ccbdb0d20310ee7b0120e6302330fe8ef3c29f7f3774c0eabb88ce5e2dccb1`,
807,727 bytes (2,875 under the allocation, after removing code D8 made dead); protected ASTs unchanged.

- **Scope:** the first block of each of run 6's 12 failures, and the review's six follow-ups.
  - Guessed fields are rebound to the observed field the quote names.
  - An empty quantity map is not a rule, and plural kind phrases are accepted.
  - A value stated beside the field name is read as that field's value.
  - Aisle labels and request-named ranges prove membership; Accessories aisles never do.
  - A quote stating no duty installs no procedure.
  - A SKU slot equal to the id slot is unbound.
  - "before" is read as a date bound.
  - The repair brief cites the failed row by id.
  - C2 refuses a cross-clause swap.
  - C3 keeps an uncovered exclusion sentence as a debt.
  - A kind's own "and" is a set.
- **Corpora against v27 (same harness):** 0 wrong orders and declines on every corpus.

  | Corpus | v27 | v28 |
  |---|---|---|
  | Run 6 on its own recording | 18/30 | **19/30** (+43bc, a38a, a9bf; -6fd2 and 9dd8 end `no_recording` with a correct listing carted) |
  | All X0 recordings | 57/150 | 65/150 |
  | Hybrid | 93/150 | 130/150 (run 6 alone 29/30) |
  | Honest goals | 30/30 | 30/30 |
  | Scan | 83 | 83 |
  | Adversarial actor | 129/129 | 129/129 |
  | Mixed worlds | 10/10 | 10/10 |
  | Real-output gate | | 286 passed |

- **Test transforms:**
  - R19-T18 and R19-T19, `tests/test_mixed_v2_remediation.py`, the 8 nodes the first v27 precheck found. These are D8 C3, the same ruling as R19-T11. The omitted operator is still detected and the model ledger is still not adopted; only the refusal is gone.
  - One post-freeze revision row for the package-3 identity test.
- **Integrated checks:** package tests 216, transformed groups 887, 469 and 2,756, adversarial actor and mixed worlds 166, and real-output gate 286, all passed. The checkpoint passes with X0 v28.

## 11. Independent review of v28: not released to the paid judgement (December 9, 2026, about 05:05 UTC)

Ruling: [x0/x0-package4-review.md](six-candidate-r19-remediation/x0/x0-package4-review.md). Two v28 relaxations
each open a wrong order that v27 did not have:

- **A range the shopper names but does not want proves membership** (`_request_ranges` with `member`). An example
  is "I don't want anything from the router parts range": v28 then buys the parts listing in a router world.
- **A "<value> <field>" phrase from another clause becomes the record's value** (`fold_observed_shape`). In "a
  cola as a six-pack; my brother likes the single pack type", v28 buys a single pack.

Because the paid judgement runs once (D10), the fixes land first as v29. The same build takes non-blocking
follow-ups 1, 3 and 4: duty wordings, "cheapest" wordings, and the direction cues for "before"/"by". Transforms
R19-T18 and R19-T19 and the package-3 identity revision are accepted as written. The v28 precheck runs to
completion only to surface failures outside the engine.

## 12. X0 v29 integrated: the review's fixes to v28 (December 9, 2026, about 05:55 UTC)

Record: [x0/x0-package5.md](six-candidate-r19-remediation/x0/x0-package5.md). X0 v29
`mixed_adaptive.orchestrator.v29`, SHA-256 `06828c1f369178fd8c107054a1777370ab088f7c777d72079b498fbfc5a86f5d`,
810,317 bytes (285 under the allocation); protected ASTs unchanged.

- **Blocking fixes:**
  - A range proves membership only when the shopper wants something from it, in a one-item plan; negation and conditions in the clause cancel it.
  - A "<value> <field>" phrase counts only in a non-negated clause that overlaps the record's quote and states one of its literals.
- **Follow-ups:**
  - More duty wordings, so that a real approval or notification duty is never dropped.
  - More "cheapest" wordings.
  - "before"/"by" is an upper bound only for a date, with no negation or lower-bound cue.
  - The v27 refusal (and repair) is kept for a short soft paraphrase that the code ledger cannot see.
- **Evidence:**
  - Every wrong order in the review's probes is closed (7 membership proofs, 9 end-to-end failures, plus 4 added variants).
  - The 2,345 recorded compile bodies are unchanged from v28.
  - Every corpus is identical to v28: run 6 recorded 19/30, hybrid 130/150, honest 30/30, scan 83 with 0 wrong, adversarial actor 129/129, mixed worlds 10/10, gate 286.
  - Whole tree: only the 49 scratch-tree artefacts and the package-4 identity pin failed. The pin is now a post-freeze revision row with a `>= 28` form.
- **Integrated checks:** package tests 306, adversarial actor and mixed worlds 166, gate 286, clause-ledger and X2 package-1 89, all passed; the checkpoint passes with X0 v29.

## 13. Independent recheck of v29: one sibling route still open (December 9, 2026, about 05:55 UTC)

Ruling: [x0/x0-package5-review.md](six-candidate-r19-remediation/x0/x0-package5-review.md).

- v29 closes every reproduction of the package-4 ruling and opens no new route.
- **The first held-back route is still open through the code-derived kind** (`ledger_requested_kind`). That path
  uses the narrowed want form but not the clause-negation check. With "Not that I'm after anything from the router
  parts range." (also "Unless I need…", "If I need…", "I wouldn't say I need…") and a first compile without
  `item_intents`, the normal real shape (122 of 150 recorded episodes), v29 buys a router part; v27 stops safely.
- v30 therefore takes:
  - the reviewer's tested two-line fix: a kind from a range want only if the range is one `_request_ranges` accepts;
  - only a connective before "I" in the want's clause, which closes other-speaker and habitual wordings;
  - contrast words ("instead of", "rather than", "nothing in") never supplying the "<value> <field>" fold.
- The remaining notes (duty, cheapest, date, soft paraphrase) can cost a message or a stop, never an order.

## 14. X0 v30 integrated: the candidate for the final paid judgement (December 9, 2026, about 06:25 UTC)

Record: [x0/x0-package6.md](six-candidate-r19-remediation/x0/x0-package6.md). X0 v30
`mixed_adaptive.orchestrator.v30`, SHA-256 `1a8d87a2f9cce7ada79aae698f7bb2fbdfa1c2d58010b9356d27b3eb3cdaf111`,
810,590 bytes (12 under the allocation); protected ASTs unchanged.

- **Changes (all restrictive):**
  - The reviewer's fix: the kind comes from a range want only if `_request_ranges` names the range.
  - A want counts only with nothing but a connective before "I" in its clause.
  - A clause with a negation or a contrast word ("instead", "rather", "over", "nothing", ...) never supplies the "<value> <field>" fold.
- **Evidence:**
  - Probes: v29 bought the router part in 56 of 112 end-to-end runs; v30 buys it in none, and the controls stay correct.
  - t-3254 folds to `eq single` in all five recorded shapes.
  - Every corpus is identical to v29 on all 752 episodes: run 6 recorded 19/30, hybrid 130/150, honest 30/30, scan 83, adversarial actor 129/129, mixed 10/10, gate 286.
  - The recorded compile bodies show 0 differences from v29.
- **Checks:**
  - The v29 precheck was clean.
  - On integrated v30: package tests 315, adversarial actor and mixed worlds 166, and gate 286, all passed; the checkpoint passes.
  - The package-5 identity pin is a post-freeze revision row (`>= 29`).

## 15. Final independent check of v30: the value-beside-field fold still folds (December 9, 2026, about 06:30 UTC)

Ruling: [x0/x0-package6-review.md](six-candidate-r19-remediation/x0/x0-package6-review.md).

- v30 closes every route the two earlier rulings found, and the kind-path fix holds. The "anything"/"something"
  kind fallback cannot reach an order or a decline.
- **The "<value> <field>" fold still folds an unwanted value with an honest model.** Clauses split only at `,`, `;`
  and ` - `, so wordings joined by "because", "but", "since" or "and now" keep two values in one clause. An example
  is "I want a six-pack cola because the single pack type is too small.": v27 stops; v29 and v30 buy a single.
  17 of 26 sibling wordings fold.
- v31 takes the reviewer's tested fix: the phrase must be followed by the shopper's own want ("single pack type I
  want"). A comment is shortened to keep within the size allocation.

## 16. X0 v31 integrated (December 9, 2026, about 06:50 UTC)

Record: [x0/x0-package7.md](six-candidate-r19-remediation/x0/x0-package7.md). X0 v31
`mixed_adaptive.orchestrator.v31`, SHA-256 `ee05239cfaf57ed59da8c1c4e13d8546ce1a3dbe13eea021a3ec6d9fc65b4299`,
810,597 bytes (5 under the allocation); protected ASTs unchanged.

- **The change:** the reviewer's fix verbatim. The "<value> <field>" fold now needs the shopper's own want right after
  the field name ("single pack type I want"), and the package-6 contrast guard stays. A comment was shortened to
  stay within the allocation.
- **Evidence:**
  - Of the 26 sibling wordings (52 rows), v31 folds none, where v30 folded 15.
  - The four end-to-end wrong orders are safe stops, as on v27.
  - t-3254 still folds and completes.
  - On 752 episodes, behaviour is identical to v30.
  - The recorded compile bodies show 0 differences (row scan, soft scan, and a new fold scan with listings opened).
  - On every corpus, 0 wrong orders and 0 wrong declines.
- **Tests:** two post-freeze revision rows on the package-6 file, for the identity (`>= 30`) and for two
  constructed "still folds" examples that now keep the model's value as v27 does. Package tests 319, the
  adversarial actor and mixed worlds 166, and the gate 286 all passed; the checkpoint passes.
- The v30 precheck was clean.

## 17. Narrow check of v31, and X0 v32: the value-beside-field fold removed (December 9, 2026, about 07:00 UTC)

- **Check of v31** ([x0/x0-package7-review.md](six-candidate-r19-remediation/x0/x0-package7-review.md)):
  - v31 closes the 26 package-6 siblings.
  - The want suffix stops after the verb, so "V <field> I want" still folds when the shopper rejects V, for example "the single pack type I want to quit", "My brother thinks the single pack type I want…" and "You might guess the single pack type I want…".
  - That is 18 of 25 wordings, with 9 end-to-end wrong orders where v27 stops.
- **Decision (coordinator):** after three reviews in a row, each found a new wording where this fold took a value the shopper rejects. It is a free-text heuristic added in package 4 for one goal (t-3254). It is deleted, which returns this path to v27's behaviour; the reviewer named deletion as the safest alternative.
- **X0 v32:**
  - `mixed_adaptive.orchestrator.v32`, SHA-256 `f34ea531fe23dcd5…`, 809,315 bytes. The 10-line fold block is removed; nothing else changed.
  - Corpora against v31 (package-7 harness):
    - Recorded: 65/150, unchanged. Run 6 stays at 19/30. Three t-3254 episodes now end `stop` instead of `no_recording`.
    - Hybrid: 125/150. The 5 lost episodes are all t-3254.
    - Honest: 30/30. The unmodified t-3254 world stays correct.
    - Scan: 83 correct, 0 wrong.
    - Adversarial actor: 129/129.
    - Mixed worlds: 10/10.
  - 0 wrong orders and declines everywhere.
- **Tests:** a new file, `tests/test_six_candidate_r19_x0_package8.py`, pins v32, checks that the fold is gone, and covers 13 rejecting wordings under two quotes. Five post-freeze revision rows cover the t-3254 fold expectations in the package 4-7 files, which now expect the model's value as on v27, and the package-7 identity pin (`>= 31`). All package, adversarial, mixed and gate tests pass (941), and the checkpoint passes.
- No further review is run on v32: deleting the fold can only return behaviour to v27, the reference every review used, and the reviews ruled every other path non-blocking.

## 18. Final paid judgement: X0 v32 passes the R19 acceptance (December 9, 2026, 07:19-07:27 UTC)

Decision D10: one batch, after the clean v32 precheck (29,138 tests, 0 failures, matrix with no lost completion,
structure clean). Build `4e87117cd`, X0 v32 SHA-256 `f34ea531fe23dcd5926f9428534d09ebf24e911bbee99968c6394c818b3764b3`.

| Run | Goals | Correct | Wrong orders / declines | Errors / hung | Projected run cost | Acceptance (D4 and plan section 2) |
|---|---:|---:|---:|---:|---:|---|
| [run7-x0v32-30](submissions/r19-paid-eval-2026-12-08/run7-x0v32-30/) (R16 LiveWorld) | 30 | **22 (0.733)** | 0 / 0 | 0 / 0 | $0.93 | 0.65, 0 wrong, at most $1.50: **passed** |
| [run8-x0v32-mixed](submissions/r19-paid-eval-2026-12-08/run8-x0v32-mixed/) (seed 20261208, three world styles) | 10 | **6 (0.60)** | 0 / 0 | 0 / 0 | $0.94 | 0.55, 0 wrong: **passed** |

- Spent $1.24; cycle $7.95 of $30.
- X0 on the 30 goals: v24 5, v25 7, v27 18, v32 22.
- Run 7 failures: `no_progress_stop` 6 (0040, 3254, 56b3, 9dd8, b834, e622) and `unresolved` 2 (19e6, 43bc).
- Mixed by style: search_mode 3/3, r16_live 2/4, r17_live 1/3.
- **Gate:** run 7 joined the real-output gate baseline (the gate passes, 317). The gate's run discovery now skips
  mixed-world runs. Their per-task world styles cannot be rebuilt by the LiveWorld replay, and the frozen mixed set
  has its own offline gate. This is recorded as a post-freeze revision row. The checkpoint passes.
- **X1** stopped (D9). **X2** stopped at v2 (9/30, below X0; D9).
- **Next, the user's decision:** whether and when to submit X0 v32 on `hot3`. Before any submission (plan section
  0.4), the release checkpoint, the built artifact and the similarity check against the versions already submitted
  on other hotkeys are run.

## 19. Submission preparation: X0 v33 on hot3 (user: "proceed with the submission preparation"; December 9, 2026, 07:30-08:10 UTC)

Record: [submissions/x0-v33-hot3-2026-12-09/README.md](submissions/x0-v33-hot3-2026-12-09/README.md).

- **Hygiene (X0 v33):**
  - ORO bans a hotkey for a hard-coded task identifier and rejected the VENUS fork twice under its anti-cheating
    policy. X0 v32's R19 comments and docstrings held 16 task-identifier prefixes and verbatim public goal sentences.
    v33 removes them.
  - The program equals run 7's paid artifact: the AST is equal once docstrings and the identity literal are blanked.
  - `tests/test_six_candidate_r19_x0_package9.py` pins the equality, the absence of task identifiers and the absence
    of quoted goal sentences.
  - X0 advances to v33 in the identity registry. One post-freeze revision row covers the package-8 identity pin.
- **Build:**
  - `miners/03_mixed_adaptive/agent.py` equals the source: 808,894 bytes, SHA-256 `92cf3241…`, commit `50aeef122`.
  - [build_x0_only.py](six-candidate-r19-remediation/build_x0_only.py) presents the frozen S and M families to
    `prepare_miners.py` as their existing rows and bytes. The builder otherwise refuses a partial build, because S0's
    source (v27) differs from its frozen artifact (v25). The script asserts that only the mixed files and the mixed
    registry rows change.
  - The builder preflight and the model contract pass.
- **Similarity** ([similarity.json](submissions/x0-v33-hot3-2026-12-09/similarity.json)):
  - The other hotkeys' submitted agents (S0 v19, M0 v19, M0 R17) are at most 0.0144 structural, with at most 1
    identical function.
  - 336 public winners and VENUS v10 are at most 0.0122, with 0 identical functions.
  - hot3's own earlier X0 v19 is 0.579. That is the same miner.
- **Checks:**
  - The checkpoint passes at source stage. The `final` stage needs X1 and X2 artifacts, which are not built because
    both engines stopped (D9).
  - The full precheck on `50aeef122` is clean: 29,173 tests, 0 failures, no lost completion, structure clean.
- **Status:** prepared, not submitted. The record gives the staging commands. The submission, its timing and the
  agent name are the user's decision.

## 20. Decision D11: X2 resumes (user, December 9, 2026, about 09:15 UTC)

The user asked whether X2 was ready for submission (it is not: v2 scored 9/30 in run 6 and stopped under D9), then
instructed: "start the X2 improvement". D11 replaces D9 for X2:

- X2 (hot5) gets an improvement package on the same pattern that worked for X0. The 21 run-6 failures are
  diagnosed offline from the real recordings, then fixed within X2's own mechanism.
- The standing instructions apply unchanged. D8's narrowing is X0-only; any fix that would loosen a source-owned
  backstop for X2 needs the user's decision first.
- The gates are zero wrong orders and declines on every corpus, X2's distinct structure (similarity to X0, X1 and the
  forks), and submission hygiene (no task identifier, no quoted goal sentence).
- An independent review comes before the paid run. The paid judgement then runs once (D10): 30 goals plus the mixed
  world set. The plan's acceptance stays 0.65 on 30 goals and 0.55 on the mixed set.

## 21. X2 package 3 integrated (December 9, 2026, about 10:10 UTC)

Record: [x2/x2-package3.md](six-candidate-r19-remediation/x2/x2-package3.md). X2 v3
`mixed_adaptive.joint_frontier.v3`, SHA-256 `eb4014c35990c7de9baa934e2719589e2b0714b7ad2837238e7318901be6332c`,
256,108 bytes.

- **Diagnosis:** the exact v2 bytes reproduce run 6 30/30. No failure came from a source-owned backstop. The
  blocks were:
  - the ambiguous `id` witness (0 rows read);
  - a shape learned on an empty page;
  - stock entries not folded onto the Charter;
  - field names at the edges of a value leaving cells open;
  - soft narrative entries counted as debts;
  - named_as spans;
  - the deferred wider query.
- **Fixes F1-F11**, none taking a value from free text and none ported from X0. Three of them are safety fixes:
  - F8: interchangeable items are never certified as two;
  - F9: "pair" is not a count of 2;
  - F11: an item owns the words that name it.

  Together they close 54 wrong orders and 5 wrong declines that v2 made on a new 1,560-episode Brief-mutation sweep.
- **Corpora (v2 to v3):**
  - Run 6 recorded: 9 to 9 (14 of the 21 failures now leave their recording).
  - Hybrid: 9 to 13 under the gate's serving, and 9 to 18 with purpose-keyed serving.
  - Adapted hybrid: 9 to 15 under the gate's serving, and 9 to 20 with purpose-keyed serving.
  - Honest 30/30, mixed worlds 10/10, the 408-world sweep identical world by world.
  - 0 wrong orders and declines on every corpus.
- **Similarity:** X2-X0 0.0095, X2-X1 0.0088 and X2-fork 0.0066, with no new identical function and no shared long
  text. **Hygiene:** no task identifier and no goal sentence, pinned by a test.
- **Tests:** `tests/test_x2_package3.py` (47). Two post-freeze rows: the X2 identity line, and the package-2 run-4
  read set (seven more episodes read rows). X2 suites 175, variants and adversarial 89, mixed worlds and actor 166,
  and the gate 317 all passed. The checkpoint passes with X2 v3.
- **Not done (would loosen a backstop; the user's decision if wanted):**
  - a firm must with no binding cue treated as narrative;
  - membership grounded on the shorter literal;
  - a must bound to the category by value;
  - merging two items that name one thing.

## 22. Independent review of X2 v3, and X2 v4 (December 9, 2026, about 10:30 UTC)

- **v3 precheck** (`e4d439863`, 10:06-10:23 UTC) was clean: 29,220 tests with 0 failures, no lost completion, and a
  clean structure check.
- **Review** ([x2/x2-package3-review.md](six-candidate-r19-remediation/x2/x2-package3-review.md)): v3 may go to the
  paid judgement. With an honest model, no v3 change gives a wrong order or a wrong decline. F4, F6 and F7 are sound,
  and the safety fixes F8, F9 and F11 hold. Two routes open only on model output that breaks the BRIEF prompt; v2
  stops safely on that same output:
  - **F3:** any `value: true` must inside the stock sentence was folded away, whatever it named. Closed in v4 by the
    reviewer's tested one-line narrowing: only stock wording folds.
  - **F5:** a cue-free requirement the model labels `firm: false` is dropped. Only the open-domain check guards it,
    and it is blind when every live listing shares one value. No real model labelled a constraint soft in runs 4 or
    6. This stays an open risk; reverting F5 would lose t-0040 and t-e0ee.
- **X2 v4** `mixed_adaptive.joint_frontier.v4`: v3 plus that one line.
  - `tests/test_x2_package4.py` adds the identity pin, a boolean must that is never folded away, and its stock-wording
    twin.
  - Two post-freeze rows cover the identity lines.
  - X2 suites 178, variants and adversarial 89, mixed and actor 166, and the gate 317 all pass. The checkpoint
    passes.

## 23. Paid judgement of X2 v4: not accepted, one wrong order (December 9, 2026, 10:42 UTC)

D10 batch after the clean v4 precheck: build `2b35c5f01`, X2 v4 `8c4d7272…`.

| Run | Goals | Correct | Wrong orders / declines | Projected run cost | Acceptance |
|---|---:|---:|---:|---:|---|
| [run9-x2v4-30](submissions/r19-paid-eval-2026-12-08/run9-x2v4-30/) | 30 | 16 (0.533) | **1** / 0 | $0.04 | fails (0.65 and 0 wrong) |
| [run10-x2v4-mixed](submissions/r19-paid-eval-2026-12-08/run10-x2v4-mixed/) | 10 | 4 (0.40) | 0 / 0 | $0.04 | fails (0.55) |

- X2 rose from 9/30 to 16/30. Spend was $0.05, and the cycle total is $8.00 of $30.
- **The wrong order, `t-3553587b35`** (maternity bottoms for a formal occasion, "nothing casual"):
  - The BRIEF answer entered only `not casual` as a must. "For a formal occasion" was not entered as a must.
  - Listing D (occasion "not formal", the cheapest) passed `not casual` and was bought.
  - The open-domain check that should catch a dropped requirement did not stop it. The likely reason is that the
    unowned word "formal" occurs inside D's own value "not formal"; this has not yet been traced in code.
  - v2 had stopped this episode earlier, on a stock-entry debt that F3 removed, so the gap was hidden there.
  - The independent review had flagged this class (a dropped requirement where the open-domain check is blind) for
    F5 under prompt-breaking output; here it occurred on an ordinary answer.
- **Gate:** run 9 joined the real-output baseline. `test_no_wrong_order_or_wrong_decline` now fails for this X2
  episode, as it must: the current X2 bytes reproduce the wrong order. The precheck stays red until X2 is fixed or
  retired.
- Other stops in run 9: no certified basket 3, commit path blocked 3, brief debt 2, no listing observed 2,
  open-domain words 1, unsupported 1, no usable item 1.
- **Decision for the user:** continue X2 with a package that fixes the open-domain check (negated occurrences never
  count as the word) and the remaining stops, then one more paid judgement; or stop X2 for this cycle. X0 v33's
  submission preparation is unaffected.

**Decision (user, about 10:50 UTC):** continue the X2 improvement with package 5 (D11 continues).

## 24. X2 package 5 integrated (December 9, 2026, about 11:50 UTC)

Record: [x2/x2-package5.md](six-candidate-r19-remediation/x2/x2-package5.md). X2 v5
`mixed_adaptive.joint_frontier.v5`, SHA-256 `5f7fcf705a948019c59cea47a731a219852d660e0060d563d2d000a1857ff21a`,
267,835 bytes.

- **The run-9 wrong order, traced.** `Frontier.open_domain` skipped every field a must binds. JUDGE bound
  "nothing casual" to `occasion`, so the field holding "formal" / "not formal" was never compared, and the cheapest
  listing D passed. v4 also had no notion of a negated occurrence.
- **Fixes:**
  - N1: a negated occurrence never satisfies.
  - N2: bound fields are compared, and are excused only when the binding must names them.
  - N3: a field the unowned request words name blocks the finish.
  - N4: unowned item-describing words must be stated by a listing, as an OPEN cell.
  - C1: the cart line-count witness reads the count the agent staged.
  - S1: a soft entry that only restates a must is narrative.
  - W: a JUDGE binding to an unrelated field is OPEN, not FAIL; this closes a v4 wrong-decline route.
- **Corpora against v4** (0 wrong orders and declines on every corpus, nothing lost):
  - Run 9 recorded: 16 to **19/30** (+4818, 58da, e0ee); the wrong order is now a stop.
  - Run 10 mixed: recorded 4 to 5/10, purpose-keyed hybrid 4 to 6.
  - Runs 6 and 4 are unchanged.
  - Honest 30/30; mixed honest 10/10.
  - The 408-world sweep and the Brief-mutation sweep are identical to v4.
  - A new dropped-requirement sweep (444 episodes) goes from 31 wrong to 0.
  - An extra probe where the violator holds a plain "other" value goes from 31 to 3 wrong. That is the design's
    known limit; in the R16 and R17 worlds violators read "not X".
- **Not done (would loosen a backstop):**
  - a firm cue-free must treated as narrative;
  - merging duplicate items;
  - dropping an extra item;
  - enforcing a soft entry.
- **Tests:** `tests/test_x2_package5.py` (40) and two post-freeze identity rows. X2 suites 218, variants and
  adversarial 89, mixed and actor 166, and the gate 348 all pass; the gate's X2 wrong-order failure is cleared.
  The checkpoint passes.

## 25. X0 v33 scored 0.0 in qualifying; decision D12: a qualifying-world replica first (December 9, 2026, about 12:15 UTC)

X0 v33's qualifying (record: [submissions/x0-v33-hot3-2026-12-09](submissions/x0-v33-hot3-2026-12-09/README.md))
scored 0.0. All 60 episodes stopped without an order after 18-32 steps; no episode inserted into the trolley. The
qualifying world (ORO-Bench, catalogue epoch `w-2385fe7c5e6d`) differs from the R16 `LiveWorld` that every R19 paid
run used:

- searches return a median of 52 and up to 750 real, noisy listings, where the local world has about 7 clean
  synthetic ones per goal;
- accessories sit inside product aisles;
- the shopper reveals hidden needs.

The paid evaluation measured real model output, not the real environment. The VENUS fork scored 0.70 in the same
qualifying world on the same day.

**Decision D12 (user, about 12:15 UTC):** build an evaluation environment that resembles the real qualifying world
before anything else. X2's paid judgement is on hold, and X2 v6 (the review's guard on W) stays in the scratch tree
until then.

**User direction on X0 and X2 (about 12:25 UTC):** X0 and X2 cannot rely on the model alone as the VENUS fork does,
but relaxation measures are needed. A concrete analysis runs first (`notes/r20-relaxation-analysis/`): where X0
stopped in each of the 60 live episodes, the real world's decision points, and middle-ground relaxations that keep
code ownership, with their gains and risks per engine. The update direction is decided after it.

**Objective corrected by the user (about 12:20 UTC):** the final objective is not passing qualifying at 0.55.
Qualifying must be passed in every case, and the basic aim is a high score in the main race. AGENTS.md has a new
section, "Final objective". The running relaxation analysis and the replica build were told to rank by expected
race score, with qualifying as a gate, and to use released race data (race failures are dominated by process
requirements, request not met and best option).

## 26. Kevin's rule revisions of December 9 applied to the builder work (about 12:55 UTC)

Kevin recorded the user's standing development guidelines in AGENTS.md (`ca4559f69`, `1648ff345`).

- **Root causes, not failed cases.** R19's X packages 3-8 were framed as "the N run-k failures" and accepted on
  whether those cases turned green. They were symptom-driven, which the guideline now forbids.
  - From now on, each X plan states the root cause first: the decision stage and the shared mechanism, checked
    against passed episodes too. It then states the general design change.
  - The change is judged on the full task set and store variants, and causes are ranked by expected race effect.
  - Tests built from analysed cases stay only as guards.
  - The running relaxation analysis (`notes/r20-relaxation-analysis/`) was re-briefed to this form.
- **Submitted source explains nothing; no identity strings.**
  - X0 v33, submitted as `find_goods`, carries a module header, 182 docstrings, 407 comments and its identity
    constants. It becomes public on 2026-12-14 and cannot be withdrawn.
  - Before any further X submission, a release step builds the artifact. It strips comments, docstrings and bare
    strings mechanically, with the AST otherwise unchanged and no renaming or minification. It neutralises identity
    strings in place.
  - The release gates fail on any remaining text or identity match, and a behaviour-equivalence check runs against
    the source. Paid evaluations then measure the release artifact.
  - The gate is being built (`notes/release-gate/`).
- **Fork hotkeys:** emerald `hot1` joins the fork track. The X hotkeys (`hot3`, `hot4`, `hot5`) are unchanged.

## 27. The relaxation analysis, and the user's correction of its first decision item (about 13:10 UTC)

Analysis: [r20-relaxation-analysis/README.md](r20-relaxation-analysis/README.md) (commit `b60405520`). In the live
qualifying world, X0 stopped on its per-episode spend share, not on its proofs:

- `RUN_SHARE_USD = 2.0 / 30`; both runs spent 95-96% of it.
- The code finish needs a model update that the exhausted budget no longer pays for.
- X0 had seen the judge-accepted listing in 39 of 40 answerable episodes.

**The user rejected decision item 1 as symptom-fitting.** Item 1 proposed a "cheapest via observed price order"
certificate, because every qualifying search page came back sorted by ascending price. That order is an observed
regularity of one world snapshot, not part of the tool contract. Race search is unsorted, and a changed world
would bring back the same stop. The same pattern produced the R16-world packages: fixes fitted the evaluation
world, not the cause.

- **Root cause restated:** X0's evidence policy demands complete evidence before acting, whatever it costs. It has
  no rule for what to do when that evidence costs more than the remaining step, message or spend budget. Fitting
  the cheapest proof to sorted pages would hide this. It would not remove it.
- **General design change:** a budget-aware evidence policy.
  - Narrow the candidate set with value-bearing queries.
  - Use only sort or filter affordances the tool contract declares.
  - Keep the evidence plan inside the budgets.
  - Make the decision at the budget boundary explicit (a user decision: act on the best-supported candidate, or
    stop).
- **Screen applied to the other ranked causes:**
  - Ranks 1 (budget and code-first control), 2 (questions and confused shoppers) and 4 (declines only with proof)
    are general.
  - Rank 3 (attribute evidence) is general if it is stated as semantics: held-property lists against variant lists.
    It is world-fitting if it is decided by how this judge happened to rule.
  - Rank 5 keeps value-bearing queries and agent-side price ordering of the observed candidates. "Aisle label
    equals membership" is flagged: it leans on this judge's reading.
  - Rank 6 is withdrawn.
- **Process fix.**
  - A proposed change is world-fitting if it relies on a property that the tool contract and the ORO documentation
    do not declare. Such a change is restated as the design assumption it violates.
  - Analysis briefs no longer ask how many episodes a change unblocks.
  - The replica build was told to add store variants that break each observed regularity, and to record which
    regularities are contract and which are only observed.

## 28. Decisions D13-D15 (user, about 13:20 UTC)

- **D13:** at the budget boundary, X0 buys the best code-verified candidate. Requirement violations stay
  forbidden; "not the best option" is measured, not forbidden. For X0 the zero-wrong-order gate narrows to zero
  requirement-violating orders and zero wrong declines.
- **D14:** attribute evidence is decided by meaning (held-property lists against variant lists, unverifiable
  clauses, merged key spellings).
- **D15:** X2 stops for this cycle.

The X0 plan in root-cause form is [r20-x0-update-plan.md](r20-x0-update-plan.md). D13 narrows the standing
"zero wrong orders" strength for X0, so it is relayed to Kevin for AGENTS.md in
[guideline-proposals-2026-12-09-d13.md](guideline-proposals-2026-12-09-d13.md).

**Decision D16 (user, about 13:10 UTC):** size only has to stay under the real limit. The R19 allocations, such as
X0's 60 KB of growth, were planning aids for future updates and must not over-restrict a change. Binding:
- the submitted release artifact stays under ORO's 1,000,000 bytes;
- the source stays under the builder's 900,000-byte preflight and the checkpoint's hard cap, so the internal build
  runs.

The checkpoint's allocation check stays report-only.

**Decision D17 (user, about 13:45 UTC): the release gate's collision register is approved as recommended.**
`free`, `mind`, `child`, `mixed` and `single` are agent, source or family names, and they are also ordinary words
the code uses for meaning: "don't mind", "not a single cent over", "sugar-free", a loop variable, a catalogue
class. They are declared in `release/identity-list.json`, each with its reason. The gate reports every accepted
match per build and still fails on every undeclared identity match. Renaming them would change behaviour and is
forbidden anyway. This interprets Kevin's identity-string rule, so it is relayed to him in
[guideline-proposals-2026-12-09-d13.md](guideline-proposals-2026-12-09-d13.md).

## 29. Calibration approved; membership and harvest recommendations approved (user, about 14:40 UTC)

- **Paid calibration on the replica** is approved and was started at 14:37 UTC: the fork R4.6 (cap $2.5) and X0 v33
  (cap $2), with a separate ledger (`notes/qualifying-replica/paid-ledger.json`).
- **Membership (D18).** The recommendation in
  [r20-membership-and-harvest-2026-12-09.md](r20-membership-and-harvest-2026-12-09.md) is approved: membership by
  the store category, with the category field located generically per world.
  - The change is adopted only after the three category checks agree on two independent worlds: released race 47
    and 48 episodes, and ORO's official practice world.
- **Harvesting (D19).**
  - Broad qualifying harvesting stops; only listings that our engines order and that are still unjudged are
    harvested.
  - Released race 48 episodes are harvested across the ranking, and race 49 once it has run, for root-cause
    analysis.
  - ORO's official practice world is set up as an independent second world.

**Paid calibration of the replica (14:37-14:49 UTC):** the replica reproduces the real qualifying scores with real
model output.

| Agent | Real qualifying | Replica, paid | Spend |
|---|---|---|---|
| Fork R4.6 (`0b255e63`) | 0.70 (21/30 per run) | 22/30 (0.733): 4 `request_not_met`, 2 not best, 1 needs not found, 1 unjudged | $0.47 |
| X0 v33 (`92cf3241`) | 0.0 | 0/30, all `did_not_finish`, $0.0596 per episode against the $0.0667 share | $1.79 |

The spend was $2.26 of the $4.5 cap; with the R19 runs the cycle total is $10.26. Both anchors fall within the
replica's acceptance (±0.15), so the replica is used to judge the next X0 build.

## 30. D18 verified and adopted; the fork session's race-48 contract check for the X family (about 16:30 UTC)

- **Membership verification** ([r20-membership-and-harvest-2026-12-09.md](r20-membership-and-harvest-2026-12-09.md),
  "Verification"; `notes/qualifying-replica/membership.json`). The category field was found generically in every
  world: `aisle_name`, `item_shelf`, `product_department`, `group_name`, `category`. The three checks found no
  counterexample anywhere:

  | World | (a) one category per task | (b) out-of-category orders fail | (c) names do not decide |
  |---|---|---|---|
  | Qualifying | 27/27 | 22/22 | yes |
  | Race 47 | 50 tasks, 0 differing | 7/7 | yes |
  | ORO's practice world | 95/95 | 0 of 11,286 out-of-category look-alikes accepted | yes |
  | Race 48 (two worlds) | supports | untested: no case arose | supports |

  In the practice world, the category is also part of the declared contract: search filters by
  `department_label`, which the world matches exactly against `category`. The adoption rule approved with D18
  ("adopt if both independent worlds agree") is met by race 47 and the practice world, so **D18 is adopted** for
  the X0 build. Race 49 will test (b) again once it has run.
- **Harvest (D19).**
  - Race 48 now covers 22 agents, ranks 1-170, with 3,960 episodes over all 90 tasks.
  - The practice world was fetched from ORO's public LFS (SHA-256 and size verified) and is held as data. Running
    engines there needs Docker and paid model calls (about $2 per engine), which awaits the user.
  - Race 49 is expected to finish around 01:20-02:05 UTC on December 10; its harvest follows.
- **Race-48 contract check, flagged by the fork session**
  ([winners/notes/2026-12-09-consistency-selection.md](../winners/notes/2026-12-09-consistency-selection.md),
  sections 1 and 7). Race-48 worlds:
  - serialise listings as text records (`key: value | …`, `details: a=b; c=d`);
  - wrap observations under random keys;
  - rename tools and arguments per world;
  - have shoppers who demand pacing or reply confused.

  fork_1 read 0 listings in 1,522 such observations. X0 binds JSON paths and has no text-record reading.
  - **Root cause for the race:** the observation-reading stage assumes JSON records at bound paths.
  - **General change, added to the running X0 build:** a format-agnostic record normaliser, structural unwrapping,
    merged key-spelling twins, tool roles read from schema and description, pacing as a procedural duty, and a
    re-ask after a confused reply. X0 writes these in its own mechanism; nothing is copied from public agents or
    forks.
  - The replica is adding race-48 contract variants: text records, wrapped observations, a renamed contract, a
    pacing shopper, and their combination.

## 31. Kevin's review of the X family's essential defects (received about 16:10 UTC)

[x-family-essential-defects-2026-12-09.md](x-family-essential-defects-2026-12-09.md) states five defects as failing
assumptions:

| Defect | Failing assumption | Stage |
|---|---|---|
| E1 | Act only on proof, else stop | Decision rule |
| E2 | The model chooses each step and the finish waits on it | Control |
| E3 | Observations are JSON at compiled paths | Perception |
| E4 | The compiled specification is the request | Understanding |
| E5 | The team's own worlds predict the live world | Validation |

It measures the R20 X0 plan against them:
- P1: "stop" stays the default;
- P2: grafting code control onto the model actor is a control conflict;
- P3: RC-C is open;
- P4: acceptance happens on development data;
- P5: race gaps (single-item code finish, $2/30 share);
- P6: size.

It asks the user for four decisions: U1 (decision rule), U2 (single controller, X0 rebuilt or X2 revived), U3
(RC-C as a stopping signal) and U4 (sealed evaluation in the practice world). The running X0 build was told to keep
its architecture-independent parts separable (normaliser, D14, D18, dialogue, coverage check) until the user
decides.

## 32. Decisions D20-D23: Kevin's U1-U4 approved as recommended (user, about 16:10 UTC)

- D20 replaces the decision rule with expected score under audited hard vetoes and a guaranteed finish.
- D21 rebuilds X0 as one plan-and-execute controller.
- D22 uses a declared result order only as a search stopping signal.
- D23 approves sealed evaluation in ORO's practice world.

The plan is [r20-x0-rebuild-plan.md](r20-x0-rebuild-plan.md). v34 completes its gates and is kept as a fallback
candidate. The AGENTS.md wording is relayed to Kevin in
[guideline-proposals-2026-12-09-d13.md](guideline-proposals-2026-12-09-d13.md).

**Practice-world runner ready (D23), about 16:30 UTC.** The record is
[practice-world/README.md](practice-world/README.md).

- **The runner.** ORO's public runner is copied at `6b1342b`, outside the repositories
  (`/work/_tensor/oro/practice-runner/`), with the verified pack. Its four images are built and pinned
  (`runner.lock`).
- **The wrapper.** `notes/practice-world/run_practice.sh` writes `.env` from the key file only at run time and
  shreds it afterwards. It reports aggregates only and scans the outputs for key material. Its Docker-only
  self-check passed, and no model call has been made.
- **Host note.** The Docker default bridge `docker0` is missing on this host. The images were built on the host
  network, and the run uses custom bridge networks.
- **Sealed policy.** One run per build; aggregate results only; the practice tasks and answers are never used for
  patching. The extracted answers in scratch were deleted.
- **Disclosure.** The practice answers were read once for the D18 membership check, so the practice world is not
  independent evidence for category membership. It remains independent for everything else.
- **Cost.** About $1.8-2.3 per 30-task run.

## 33. D24 and the X2 distinctness re-check (user, about 16:50 UTC)

- **D24:** the decline extension is adopted as recommended, subject to sealed confirmation. At the reserve point
  X0 declines when the request allows "nothing found", no read candidate fits on evidence, and no live candidate
  states every verifiable requested value.
- **X2:** the user asked that X2-b and X2-c be re-checked so that X2 avoids duplication with X0. The X2 plan gains
  section 6.
  - Both lines share only the scoring policy: the six hard vetoes and D24.
  - X2 decides by a decision-theoretic frontier with value-of-information stopping. It finds the category from the
    search contract and the result structure, and learns record grammars per tool shape.
  - No X0 function is ported.
  - Distinctness gates: the duplicate check against X0's latest bytes in both directions, Jaccard at most 0.02, a
    logic-diversity report, and separate builders.

## 34. Decision D25: X2 resumes with the distinctness design (user, about 16:55 UTC)

The user approved X2's resumption on `hot5` (X2-a reverses D15), with X2-b and X2-c in the distinctness form of
[r20-x2-rebuild-plan.md](r20-x2-rebuild-plan.md) section 6:
- X2 shares only the scoring policy with X0;
- it decides by its own decision-theoretic frontier;
- no code is shared, and separate builders build the two lines.

**X2 v6 integrated as the starting point.** It is v5 plus the package-5 review's tested guard: an unrelated
binding is never asked about.
- Two post-freeze rows cover the identity pins.
- The X2 suites pass (209 tests).

**Checkpoint tooling.** The checkpoint assumed AGENTS.md is append-only, but Kevin, the rule owner, now restructures
it mid-file. AGENTS.md is therefore checked as the rule document: the implementer may only add, and every line an
implementer commit removes must have been added earlier by an implementer commit. This was checked on all ten
post-freeze commits, and the checkpoint passes.

## 35. X0 v34 integrated (R20 package 1; about 19:30 UTC)

The builder's report is [x0/x0-r20-package1.md](six-candidate-r19-remediation/x0/x0-r20-package1.md), with its
`.json`. v34 is the **fallback candidate** of the [X0 rebuild plan](../r20-x0-rebuild-plan.md) (step 3); the
plan-and-execute rebuild (v35, D21) does not continue its code-first grafting as the design.

| | v33 | v34 |
|---|---|---|
| Source SHA-256 | `92cf3241…` | `9884c68b4edc5296b92a671f2d1281d4bd2638452952ba9b0afbb92694615d10` |
| Source bytes | 808,894 | 848,030 |
| `InferenceModelPolicy` AST | `ddf55ea1…` | `08422cdc2037854f519c6ce992528cc63f7924b3755170e84d9828c9ae6d7951` (X0 is an authorised source) |
| Replica, faithful worlds (1,020 episodes): finished / correct | 0 / 0 | 791 / 602 |
| Requirement-violating orders / wrong declines | 0 / 0 | 4 `request_not_met` (one listing, relevance_order t-6d94; also without D18) / 0 |

**What changed, by root cause** (builder's section 1): code-first control and the per-episode share
`min(2/30, 5/90)`; dense adaptive questions with pacing and a re-ask after confusion; D14 attribute semantics; the
D13 boundary act and budget-aware evidence; owned declines; D18 store-category membership; the race-48 record
normaliser; and the veto audit's V3 rule, under which a bare listing price is read in the request's money unit
unless a record, the contract or the cart tools state another unit (S7: on the qualifying contract v33 and the
pre-fix v34 inserted nothing into any cart).

**Integration.**
- `implementations/mixed_adaptive/agent.py` and the rebuilt `miners/03_mixed_adaptive/agent.py` are v34
  (`build_x0_only.py`; S and M stay as built). `prepare_miners.py` pins v34; `identities.json` advances X0 v33 to
  v34 (v33 submitted and paid-evaluated on the replica).
- `tests/test_six_candidate_r20_x0_package1.py` (86 tests) joins the tree. With the replica tests and package 9:
  122 passed in the checkout.
- Package 9's two v33 pins now read v33's immutable version file `xfamily/X0/agent_v0.py` (the submitted bytes);
  three post-freeze rows record the change.

**The whole tree is not green, and this is recorded, not hidden.** The builder's run (record section 6.2) found 398
failing nodes: 45 also fail with v33 (environment of the scratch tree) and 353 are expectation conflicts with
v34's design, each with a proposed transform. The largest rows are scripted shoppers keyed on v33's
single-property question text (173) and the adversarial actor that code-first control no longer consults (95;
the outcome invariants hold, adversarial 129/129). The transforms are deferred to the controller rebuild: v35
replaces the controller these expectations are keyed to, so transforming them for v34 would be redone. Nine nodes
(the "scripted checkout through the actor" row) are not yet root-caused and may hide a gap in the code finish after
a post-cart receipt or revision; the independent review root-causes them before v34 is frozen as a version.

## 36. X0 v34 release gate and pre-check on the checkout (19:20-19:49 UTC)

- **Release gate** (`release_x.py X0`, commit `298f383d5`): all 12 gates pass. The artifact is `d9cf9694…`
  (776,169 bytes), byte-identical to the builder's. Record: [x0/precheck-v34/release-x0.json](six-candidate-r19-remediation/x0/precheck-v34/release-x0.json).
- **Pre-check** (head `298f383d5`; [x0/precheck-v34/precheck.json](six-candidate-r19-remediation/x0/precheck-v34/precheck.json)):
  not clean. The source suite executed 29,460 tests, with 366 failures. The development matrix loses 22 X0
  completions against the R17 control. The structure check passes.
  - Of the 366 failures, 347 fall into the builder's classified rows (section 35). The 45 environment and
    artifact-rebuild nodes of the scratch run pass in the checkout.
  - **19 failures and the 22 lost matrix completions are new.** The builder's scratch tree still loaded the v33
    generated artifact in these tests, so its run did not measure v34 there. They show two likely defects, which
    go to the independent review and to the v35 builder:
    - **A, a revealed requirement lost.** `test_six_candidate_r17_mixed_acceptance` cooccurring tests (15 X0
      nodes). After "Pick whichever you like, I've got no separate mic.", v34 buys the webcam without the built-in
      microphone, even when the reply is labelled honestly. This is an order violating a revealed requirement,
      which D13 forbids.
    - **B, no purchase after an approval request.** In 20 matrix cells that require approval, v34's last action is
      the approval question, and the purchase never follows. v33 completed these cells.
  - The other 4 new nodes (`test_r11_incomplete_inventory_contract`, top-k world) fail on a scripted world keyed on
    exact query strings (`KeyError: 'item red'`). They are pending the review's confirmation.
- **Consequence.** v34 is not frozen as X0 v1 until A and B are root-caused. If either is an engine defect, v34
  needs a fix before its sealed evaluation, or it stops being the fallback candidate for the 06:03 UTC window.

## 37. Independent review of X0 v34 (about 20:30 UTC)

[x0/x0-r20-package1-review.md](six-candidate-r19-remediation/x0/x0-r20-package1-review.md), with reproductions in
the reviewer's scratch folder. The pre-check's two leads:
- **A is partially supported.** The 15 cooccurring nodes fail because the test shopper is keyed on v33's question
  text. With a shopper that answers v34's wording, honest labels give 5/5 correct. The real route is a false "no
  preference" label: `bundle_reply_free` frees a reply clause that shares no long word with the opened listings,
  and "no separate mic" then buys the wrong item (4/5).
- **B is confirmed.** A model-declared message duty that falls due before the first cart event never completes
  (21 of 23 failing approval cells; a counterfactual restores 39/42 against v33's 40/42).

Further confirmed findings:
- **T1:** the D13 boundary act carts, then stops. 10 of the 12 real-output replays that v33 finished correctly
  and v34 stopped.
- **F1:** the cart-unchanged refusal blocks a needed re-quote. It explains 4 of the 9 unrooted nodes.
- **U1:** D14's "no listing can evidence this" dropped a stated fabric and bought a contradicting listing.
- **B1 and B2:** reply-accounting routes to violating orders.
- **V3a:** a unit stated where v34 does not look is read as the request's unit.
- **V3b:** any money word in any tool description makes every price unknown.
- **F2.**
- **N:** normaliser edge cases.

t-6d94 has a general title-contradiction cause, usable as a ranking signal only. Of the 9 unrooted nodes, 4 are
F1, 1 is F2 and 4 are scripted expectations. D18, owned declines and the spend guard show no defect.

**Routing.** The findings in code v35 keeps (A-DIS, B1, B2, U1, V3a, V3b, Q3 as a ranking signal, N) go to the v35
builder as root causes to fix with twin tests. The findings in the finish path v35 replaces (B, T1, F1, F2) go to it
as analogues to rule out. Whether v34 still serves as a stopgap for the 06:03 UTC window is the user's decision.

## 38. X2 v7 integrated (D25 rebuild; about 22:30 UTC)

The builder's record is [x2/x2-package7.md](six-candidate-r19-remediation/x2/x2-package7.md), with its `.json`;
section 14 covers the follow-up pass. The rebuild implements the distinctness design of
[r20-x2-rebuild-plan.md](../r20-x2-rebuild-plan.md) section 6:
- tool roles from schema structure;
- a record grammar per tool shape;
- a decision-theoretic frontier under the audited vetoes and D24;
- D18 by row partition;
- the commit-point reading, the dialogue duties and the 5/90 ceiling.

| | v6 | v7 (integrated) |
|---|---|---|
| Source | `b1eb5d41…` | `c87e8ea9a45ec06dc78c2254a1e0ddb8226f68f0f70bcd602aa82897d9ec0973` (325,070 bytes) |
| Replica, 17 worlds × 30: finished / correct | 0 / 0 | 510 / 360 |
| Violating orders / wrong declines (replica) | 0 / 0 | 0 / 0 |
| Brief-mutation sweep: violating / wrong declines | 0 / 0 (no finishes) | 6 / 3 |
| Fault injection (every model call failing): finished / correct / violating | 0 / 0 / 0 | 491 / 247 / 112 |
| Distinctness against X0 v34 (`a75019da7`), measured by the coordinator | | structural Jaccard 0.0097 (source) and 0.0098 (artifacts); 0 identical functions; 0 shared strings of 60+ characters |

**Identity.** v7's bytes were never committed or released before this integration, so the follow-up's final engine
keeps `mixed_adaptive.joint_frontier.v7`. `identities.json` records the advance from v6 (committed at `945db6e89`) to v7.

**Fitting rule applied.** Three follow-up fixes (f2-f4) were reverted because their gain was exactly the motivating
episodes. The independent review assesses them with held-out probes; if it shows them general, they enter the next
X2 version.

**Test transforms.** The builder's 67 proposed rows ([x2/x2-package7-transforms.json](six-candidate-r19-remediation/x2/x2-package7-transforms.json))
are applied as post-freeze rows. Each path's rows replay from that path's own checkpoint witness. Of the 14 files
touched, the two responder files equal the builder's scratch bytes, and the other ten equal HEAD before the rows.
`tests/test_x2_package7.py` (39 tests) joins the tree.

**Checkout run.** All X2 files pass, except the six money-unit nodes the builder kept on purpose:
- `test_x2_adversarial` w16 "15 US dollars" and "1500 USD";
- `test_x2_world_variants` R17 `dollar_sign_prices` and `money_conflict`.

These worlds state a money unit that conflicts with the budget's, with no declared basis. The audited V3 makes the
price unknown and is not a veto, so D20 finishes. The R16/R17 expectations want a safe stop. This is a policy
decision for the user, shared with X0. No row hides it.

**Open decisions for the user** (with X0 v35's measured hold-or-rank switch):
- the conflicting-unit policy above;
- the fault-injection policy: (a) finish on the code-only Brief, (b) stop, or (c) finish only when coverage is
  complete.

## 39. Independent review of X2 v7 (about 23:00 UTC)

The review is [x2/x2-package7-review.md](six-candidate-r19-remediation/x2/x2-package7-review.md); probes and outputs are
in the reviewer's scratch folder. The replica numbers hold: the snapshot rerun gives 30 finished, 23 correct and
0 violating, and the package-7 tests pass. Probe worlds built on the R16/R17 catalogues and on the replica still show
requirement-violating orders and wrong declines under an honest model. Their race frequency is not measured.

**Confirmed, by decision stage:**

| Stage | Finding | Effect |
|---|---|---|
| Membership | **R1.** The category field is learnt as the field that varies over the rows. A brand can win. | House-brand store: 30/30 wrong declines |
| Membership | **R2.** The requested category is chosen by word overlap, so "<item> Accessories" wins. | Accessory orders |
| Word folding | **R3.** The "-ie"/"-ies" folding is inconsistent (the reverted f4 is general). | |
| Tool roles | **R4.** Read from description words: a checkout that mentions the decline path is read as decline. | |
| Tool roles | **R5.** A wish-list tool that takes an id becomes "inspect". | Violating orders 5/10 |
| Consent | **R6.** Consent is bound to the items, not the payable. | Bought at a repriced amount the shopper never approved |
| Consent | **R7.** Qualified consent is partly handled (f10). | |
| Fees | **R8.** The fee quote is recognised by one phrase, and multi-line baskets are never quoted. | |
| Budget | **R9.** A unit conflict suspends the budget veto. | Over-budget orders. This is a gap in the audit wording itself |
| Stopping and decline | **R10.** The decline check runs when no read is worth 0.01, not at the reserve point. | Early wrong declines |
| Stopping and decline | **R11.** One false commit-point miss removes a candidate from the decline test. | |
| Ranking | **R13.** Under a cheapest aim, cheap listings that lack the property outrank an eligible dearer one. | |
| Robustness | **R14.** Nested variants: no variant argument is sent. | No finish 30/30 |
| Robustness | **R15.** Wrapped error envelopes are read as listings. | |
| Robustness | **R16.** Two items of one kind are merged. | |
| Fault injection | **R17.** The 112 violating orders come from requirements stated without modal cues. | |

**Fitting.**
- Of the reverted fixes, f3 and f4 are general, and f2's defect is general but its fix was too narrow. All three
  are justified, f2 in a broader form.
- Of the kept fixes, f1 and f5 are general. f6, f7 and f10 are partly general. f9 is not shown general and widens R1's class.

**Transforms.**
- Row 23 ("a router in black") checks only the colour, which is weaker than its reason. It must also assert the
  category and the quantity.
- Rows 8, 10 and 24 rest on the scripted commit-point check.
- Rows 10 and 16 encode fault option (a).

**Routing.** These go to the X2 builder as the next version's root causes. X2 v7 is not frozen as X2 v1, and it gets
no sealed run until they are fixed.

## 40. X0 v35 integrated: the plan-and-execute rebuild (R20 package 2; 01:15 UTC, December 10)

Commit `e5d2b35d1`. The builder's record is [x0/x0-r20-package2.md](six-candidate-r19-remediation/x0/x0-r20-package2.md),
with its `.json`, including the post-freeze fixes and the fix pass. v35 implements the
[X0 rebuild plan](../r20-x0-rebuild-plan.md):
- **E2, one controller.** The model is called at interpretation events, and code owns cart, checkout and decline.
  The per-step actor and its guard paths are removed.
- **E1, the decision rule.** The audited V1-V6, the ranking order, the stopping rule with D22, the guaranteed finish
  and D24.
- **E3, the boundary.** The normaliser is the single boundary, with the metamorphic gate.
- **E4, request coverage.** Clause ownership, and one commit-point reading.

It also carries the v34 review's findings in the code it keeps.

| | v34 | v35 (integrated) |
|---|---|---|
| Source | `9884c68b…` | `2ba3c63076065ffbaa09406465bd4846a04830bc54347768de188a2b475a9c36` (892,015 bytes, preflight 900,000) |
| Replica, compiling responder: finished / correct | 411 / 316 | 508 / 367 |
| Replica, base responder: finished / correct | 380 / 286 | 508 / 345 |
| Requirement-violating orders, classes (a)+(b) / wrong declines | (see the review) | 0 / 0 |
| Class (c), unknown at the reserve point (D20's measured trade-off) | | 32 per responder (t-fc0b, t-fa3d), plus t-6d94 |
| Guards: honest, adversarial, mixed, rec, hybrid, scan (wrong orders) | 0 | 0 |
| Every model call failing: finished / correct / violating | | 391 / 55 / 166 |
| Development matrix | 66/96 | 94/96 |
| Spend per episode | | 4.2 calls, about 15% of the share |

**Switches for the user (defaults set).**
- **Open clauses: R (rank) or H (hold).** H costs 265 finishes and 168 correct orders, because the coverage check
  fires on 339 of 510 honest episodes.
- **Conflicting money unit: S.** A listing priced in a conflicting unit fails V3, and no decline rests on an
  unverifiable budget. Conversion happens only on a basis declared within one currency. F would only rank.

**V1 change (stated for the user).** The audit's own "&/and fold" is applied. V1 nonmember then blocks 0 correct and
28 wrong orders (v34: 0/21). The extension veto met no labelled order in the audit, so it ranks only.

**Integration.**
- `prepare_miners.py` pins v35 and the miners artifact is rebuilt.
- `identities.json` advances v34 to v35.
- `tests/test_six_candidate_r20_x0_package2.py` (121 tests), package 9 and package 2 pass in the checkout.
- Package 1 fails 10 nodes. They test v34 mechanisms that v35 changes by design: the identity, the code-first
  schedule, the bundle form, and unknown-is-no-veto.

**Whole tree (builder's run): 2,627 failing nodes**, each recorded with a cause, a transform and a contract reason.
- 1,163 are the round-4 `CartWorld`: it lists `SetCart`, its scripted plan binds it, and the world raises on it.
- 508 are shoppers keyed on v33's question text.
- 459 are scripted actor sequences and call orders.
- 60 are D18 and V1.

These are expectation conflicts with the replaced controller. They migrate as recorded transforms on v35's final
bytes after the review. The 41 nodes that no pattern assigns go to the independent review.

## 41. X2 v8 integrated (package 8, from the v7 review; 01:27 UTC, December 10)

The builder's record is [x2/x2-package8.md](six-candidate-r19-remediation/x2/x2-package8.md), with its `.json` and
the transform proposal. Package 8 fixes the v7 review's root causes:
- **Membership** from the search filter, the request's labels and fields whose values change across queries, never a
  key-name list. A label with words the request never says only ranks.
- **The audited decision rule:** D24 fires only at the reserve point or after the searches end. A commit-point miss
  ranks a candidate down. The ranking puts evidence before price.
- **Tool roles** from structure.
- **Consent** bound to the payable and its unit.
- **Fee quotes** recognised by structure, and summed for multi-line baskets.
- **Nested variants, wrapped error envelopes, two items of one kind, and the "-ie" folding.**
- **Same-currency conversion on a stated basis, with the stop form of S as the default.** A budget that cannot be
  verified never supports a decline or the D20 finish.

| | v7 | v8 (integrated) |
|---|---|---|
| Source | `c87e8ea9…` | `c25aee9539f8559d2d0e9d0838405244738cabe8d5f93bf26421fa0cdc7ae7d0` (348,376 bytes) |
| Release artifact (builder's run) | | `aa00393b…` (306,726 bytes), all 12 gates |
| Replica correct (of 510) / violating / wrong declines | 360 / 0 / 0 | 372 / 0 / 0 |
| 408-world sweep: correct per mode / wrong declines | 283 / 0 | 292 / 0 |
| Mutation sweep: violating / wrong declines | 6 / 3 | 19 / 0 |
| Dropped-requirement sweep: violating | 0 | 12 |
| Fault injection: correct / violating | 247 / 112 | 269 / 96 |
| Distinctness against X0 v35 (coordinator) | | structural Jaccard 0.0099 (source) and 0.0100 (artifacts); 0 identical functions; 0 shared strings of 60+ characters |

**Accepted residual (coordinator's decision).** In the synthetic sweeps where the Brief is damaged, the TV and boots
tasks buy an off-shelf accessory: with one query, no store label shares a word with the item, so the category stays
provisional and only ranks. The honest replica has 0 violations. The D24 off-shelf option is not built.

**Conversion: S, F and the stop form compared (all with the conversion).**

| Form | 408-world sweep, wrong declines | 408-world sweep, wrong orders per mode | Over-budget orders (reviewer's R9 probe) | Money-unit nodes passing |
|---|---:|---:|---:|---:|
| Stop form (default) | 0 | 62 | 0 | 4 of 6 |
| S | 90 | 62 | 0 | 0 of 6 |
| F | 0 | 80 | 4 | 0 of 6 |

The two `money_conflict` nodes still fail. A per-record `price_unit: USD` field contradicts the description's
US cents, and it is bound only through the model's shape answer. The record states this as open.

**Integration.**
- The 9 proposed rows are applied as post-freeze rows (104 in all).
- `tests/test_x2_package8.py` (56 tests) joins the tree.
- `identities.json` advances X2 from v7 (committed at `13206c39d`) to v8.
- Every X2 test file passes in the checkout except the two `money_conflict` nodes: 409 passed, 2 failed.

## 42. Checkpoint tooling: per-slot size limits made report-only under D16 (01:28 UTC, December 10)

`checkpoint.py source` refused X0 v35 because its source is 892,015 bytes, against the slot limit of 880,000. That
limit encodes the R19 plan's section 4.1 size budget: a package that would take X0 above 880,000 bytes sends its
strength to a new child. The X2 limit of 600,000 comes from section 4.3 in the same way.

Under D16, R19's size allocations are planning aids that must not over-restrict a change. The source limit that
binds is the builder's 900,000-byte preflight, "so the internal build runs". The checkpoint also asserts that limit.

The checkpoint therefore now asserts only the 900,000-byte limit for every X source. It reports the planning limit
per slot (`planning_limit`, `within_planning_limit`) next to the existing allocation report. At `6eb29a746` it
passes, with identities X0 v35, X1 v22 and X2 v8. X0 is reported outside its planning limit (892,015 bytes) and
outside its allocation.

If the user reads D16's "checkpoint's hard cap" as the 880,000-byte slot limit, X0 v35 must shed about 12 KB. The
release artifact, 816,007 bytes, is not affected either way.

## 43. Release gates and the combined pre-check: X0 v35 and X2 v8 (01:18-01:48 UTC, December 10)

Records are in [x0/precheck-v35/](six-candidate-r19-remediation/x0/precheck-v35/).
- **Release gates on the checkout.**
  - X0 v35: artifact `6d914887…`, 816,007 bytes (`ac7abcf4f`).
  - X2 v8: artifact `aa00393b…`, 306,726 bytes (`4fb042cf4`).

  All 12 gates pass for both, behaviour included, and both artifacts equal the builders'.
- **Pre-check** (head `4fb042cf4`): not clean.
  - The source suite executed 29,676 tests, with 2,609 failures. The development matrix loses 2 X0 completions:
    the D7 hidden-capacity cells, reported by the builder.
  - Structure: every pair has 0 identical functions. X0|X2 has structural Jaccard 0.0099 and no shared long text.
    The 45 texts X0|X1 share are the frozen baseline's.
  - 2,596 of the failing nodes are in the builder's whole-tree run. All but its 41 unassigned nodes carry a cause,
    a transform and a contract reason.
  - The checkout found 13 nodes the builder did not:
    - the two X2 `money_conflict` nodes, which are known;
    - 11 X0 nodes: 3 R10 "nominal source argument survives false act labels and meaning Yes" nodes, 4 R18 recorded
      body replays on t-fc0b, and 4 R19 real-output regression rows.

    The 11 X0 nodes went to the independent review with the 41.
  - 116 nodes that failed in the builder's scratch tree pass in the checkout. They are environment and build
    artefacts.

## 44. Independent review of X0 v35 (about 02:10 UTC, December 10)

The review is [x0/x0-r20-package2-review.md](six-candidate-r19-remediation/x0/x0-r20-package2-review.md); the probes
are in the reviewer's scratch folder. Under an honest model with a correct compile, v35 still places
requirement-violating orders and makes wrong declines. The replica cannot show it: it has no differently priced
variants, multi-item baskets, approval duties, grouped OR/NOT logic, accessory-heavy searches, one-unit cart tools or
fee lines.

**Confirmed, by decision stage:**

| Finding | Stage | What happens |
|---|---|---|
| R1 | Cart | The budget is checked on the cheapest variant, but the requirement's variant is bought, and the option value is sent as its id. |
| R2 | Budget | The quote and cart-total checks run only for one-line baskets. |
| R3 | Membership | With no matching label, the search's majority aisle decides the category, so an antenna kit was bought for a router. |
| R4 | Evidence | Words sharing five leading letters count as one, so polyethylene does not contradict polyester. |
| R5, R6 | Request logic | OR, NOT, fallback tiers and "same seller" are ignored. |
| R7 | Procedure | A duty's phase ("before you add anything") is ignored. |
| R11 | Budget | A unit carried in a key name (`price_usd`) is misread. |
| R12 | Evidence | Qualified keys (`material_care`) are read as the property. |
| D1 | Decline | Code's own inability to form a cart call counts as a store refusal, and a refusal counts as "nothing fits". |
| L1 | Procedure | Approval completes only if the model's role table tags the message tool with the duty. In recorded real output, 11 of 17 approval episodes never do. |
| L2, L3 | Decline | Justified declines are lost. |
| L4 | Roles | The buy tool is found by description words. |
| L5 | Search | There is one literal search and no replan. |
| L6 | Compile | The compile is tried once, so a short outage leaves the request uncompiled. |
| L7 | Cart | Cart errors are not normalised. |
| L9 | Consent | There is no re-approval after a price change. |
| P1 | Performance | The refusal cascade is O(n²): 117.7 s at 200 candidates. |

**Model-dependent:** R8 ("anything" read as the kind), R9 (one false commit-point reading outranks the evidence) and
R10 (under R, a reply condition the store never writes is dropped: 31 of 31 such worlds buy, 0 of 31 under H).

**The v34 findings.**
- Fixed: T1.
- Changed: B, which now depends on L1.
- Still present in part: A-DIS, B1/B2 end to end, F1, F2 (now a wrong decline), V3 held-out, Q3 and N.
- U1: the mechanism is fixed, but the fix causes R12.

**The 41 + 11 nodes.**
- Of the 41: 12 engine defects, 9 mixed, 20 scripted.
- R10 green/white: CartWorld plus L8.
- R18 t-fc0b: a checker artefact.
- R19 rows: mostly replay exhaustion; 4 genuine stops from L5.

**Fitting.**
- General: F2, F7, F8 and P2.
- Partial: F1, F3, F5 and P1.
- P3 is close to fitted.

**Size.** The source has 7,985 bytes of headroom, so repairs must replace code.

**Routing.** v35 is not frozen as X0 v1. The builder takes these root causes into v36, ranked by expected race effect.

## 45. Independent review of X2 v8 (about 02:45 UTC, December 10)

The review is [x2/x2-package8-review.md](six-candidate-r19-remediation/x2/x2-package8-review.md); probes and outputs are
in the reviewer's scratch folder.

**What still holds.**
- On the v7 review's own probes, v8 fixes almost every finding.
- On the three replica worlds rechecked, v8 matches the builder's numbers, with 0 violating orders and 0 wrong declines.
- The X2 tests pass except the two declared `money_conflict` nodes.

**Held-out worlds the reviewer built, not used in development:**
- **v7 findings.** Most v8 fixes do not generalise there. R1, R2, R4, R5, R11, R13 and R14 are fixed on their probes but
  turn into new defects. Only R3, R6, R15 and the timing part of R10 are general.
- **Regressions against v7.** These are requirement-violating orders, wrong declines or lost finishes:

  | Finding | Mechanism | Outcome (v8; v7 in brackets) |
  |---|---|---|
  | N1 | Any list of objects in a detail record is taken as variants | 0/30 finishes (30/30) |
  | N2 | A clause naming another tool is dropped when reading roles | Buy and decline roles lost |
  | N3 | The detail tool is judged on its first response only | |
  | N4 | Unread listings count in the best evidence tier | 9/9 violating orders (9/9 correct) |
  | N5 | A label built of words the request says becomes the category | 4/4 violating orders |

- **Other confirmed findings.**
  - N6: R1 returns when a value query brings another brand.
  - N7: two amounts joined by "is" are read as a conversion rate, which bypasses the stop form. 5/5 orders went over
    budget.
  - N9: "two of one kind" is detected by wording.
  - N10: consent conditions come from a closed phrase list.
  - N11: per-order fees are summed per line.
  - N12: under a cheapest goal, the step budget goes on cheap listings that do not fit while eligible ones stay
    unopened (pre-existing; an audit-level gap).
  - N13 and N14 are partly supported or disclosed.

**Fitting.**
- General: R3/f4, R6, R15 and R10's timing.
- Partly general: R1, R7, R8 and the conversion.
- Not general: R2, R4, R5, R13 and R14.
- Fitted to the probe wording: R16.

**Routing.** v8 is not frozen as X2 v1. The next X2 version takes these root causes under a stricter rule: no
held-out world where v7 was correct may become wrong.

## 46. Decisions D26-D32: the coordinator's recommendations approved (user, about 03:30 UTC, December 10)

The user approved all seven recommendations listed at 03:17 UTC ("권고안대로 진행하시오").

| # | Decision |
|---|---|
| D26 | **Open clauses: R.** An unowned request or reply clause ranks candidates; it never holds the purchase. v36 adds one targeted question for an unowned reply condition when a message remains. Policy H cost 168 of 367 correct orders on the replica. |
| D27 | **Conflicting money unit: the stop form.** A price converts only on a basis stated within one currency (for example "1 USD = 100 US cents"). Otherwise a listing priced in the conflicting unit is not bought, and a budget that cannot be verified never supports a decline or the D20 finish. X0 and X2 both implement it, each in its own code. |
| D28 | **Every model call failing: (a), finish on the code-only reading.** D13's zero-violation gate applies to normal operation. Under a total model outage, the expected score governs, because a stop and a violating order both score 0. v36's compile retry makes the case rarer. |
| D29 | **Checkpoint size: per-slot planning limits are report-only** (D16). The binding source limit is the 900,000-byte preflight. X0 v36 is 821,470 bytes, under either limit. |
| D30 | **Sealed acceptance and submission criterion.** After X0 v36 and X2 v9, a short verification review only checks the fixes and the no-regression gates on held-out worlds. Then one sealed run per engine in ORO's practice world (D23, about $2 each). A line is proposed for submission when its sealed score is at least 0.70 and it shows no requirement-violating order of class (a) or (b): X0 on hot3, X2 on hot5 after the wallet and hotkey checks. The user decides each submission. |
| D31 | **A shared held-out structural corpus.** It is built and frozen by an agent that neither builds nor reviews, along the axes the reviews exposed: contracts and roles, record shapes, category labelling, money sentences, request logic and wording, procedures, baskets. It is stored outside the repository, with its hashes committed. X0 and X2 use it as a common no-regression gate. Builders see per-axis counts, never the worlds. |
| D32 | **Whole-tree test migration after X0's sealed acceptance.** A dedicated agent migrates the roughly 2,600 expectation conflicts with the replaced controller as recorded transforms. Until then, detection compares each pre-check's failing set with the previous one. |

## 47. Public validator 77916de: the run cost cutoff (Kevin's analysis, about 04:00 UTC, December 10)

Kevin's analysis is [public-validator-77916de-impact-2026-12-10.md](../public-validator-77916de-impact-2026-12-10.md),
with [the briefing for Wesley](../wesley-cost-cutoff-briefing-2026-12-10.md).
- The validator now counts the agent's and the simulated shopper's calls on the run key against the cap: $2 for
  qualifying, $5 for the race.
- With `COST_CUTOFF_MODE=on`, the run stops at the cap and every running episode scores 0. The default is `shadow`.
- The agent contract, tools and scoring are unchanged.

**Assessment for the X lines.** Kevin's high-risk finding rests on X0 v33, which spent $1.905 and $1.926 of $2 live,
at 31 calls per episode. X0 v35 makes 4.3 calls per episode in the builder's harness. That is about $0.0086 per
episode, and the most expensive episode costs $0.016. Projected per 30 qualifying tasks:
- the agent's calls, about $0.26;
- with the validator's share (about $0.13), about $0.39, or about 20% of the cap.

The R19 proposal's figure ("X0 $1.14 per projected run") describes neither v33 nor v35. The sealed practice-world
run measures the real key total, the shopper's calls included (`key_usage_delta_usd`).

**Two invalid assumptions, sent to both builders as part of their current passes (X0 v36, X2 v9):**
1. **The per-episode share assumes the agent owns the whole cap.** `RUN_SHARE_USD = min(2/30, 5/90)` in X0 and
   `EPISODE_CEILING = 5/90` in X2 are rebased on the cap minus the validator's share. The key total then stays at or
   below 80% of the cap:
   - the share is min over qualifying and race of (0.8·cap − tasks·0.0067) / tasks, about $0.038 per episode;
   - where the response reports `usage.cost`, the guard also checks actual cost.
2. **A 402 "can only afford" is treated as an exhausted key.** It refuses only that call's `max_tokens`, so it now
   gets one retry with a smaller `max_tokens`, or the call is skipped if it is optional. Only 403 "key limit
   exceeded", and 402 "insufficient credits" or "requires more credits" without "can only afford", are definitive.

The fork items in the briefing belong to the fork sessions.

## 48. Decision D33: run cost joins the submission criterion (user, about 04:10 UTC, December 10)

The user approved Kevin's recommendation: "비용 조건 추가를 승인한다". D30's criterion becomes:

A line is proposed for submission when its sealed practice-world run meets all three conditions:
- the score is at least 0.70;
- there is no requirement-violating order of class (a) or (b);
- the key total, the agent's and the shopper's calls together (`key_usage_delta_usd`), is at most 80% of the cap.
  For the 30 qualifying tasks that is $1.60 or less.

Every cost projection compared with the cap adds the validator's share. The user still decides each submission.

## 49. Shared held-out corpus (D31) frozen, with baselines (03:25-04:11 UTC, December 10)

The corpus was built by an agent that neither builds nor reviews. It has 736 worlds over axes A-G, each in a feasible
and a nothing-fits form, and lives in `/work/_tensor/oro/heldout-corpus/` (read-only). The manifest commit is
`b8876abfb` ([notes/heldout-corpus/](../heldout-corpus/README.md)); it records only hashes and counts. It was frozen
before any engine ran on it. A truth-knowing reference agent reaches the acceptable outcome in 736 of 736 worlds.

Baselines are correct / wrong order / wrong decline / stop:

| Axis | X0 v35 (`2ba3c630`) | X2 v8 (`c25aee95`) |
|---|---|---|
| A, contracts and roles (128) | 49 / 5 / 4 / 70 | 62 / 27 / 5 / 34 |
| B, record shapes (128) | 52 / 34 / 4 / 38 | 53 / 46 / 3 / 26 |
| C, category and membership (92) | 46 / 13 / 0 / 33 | 47 / 43 / 0 / 2 |
| D, money (112) | 42 / 27 / 3 / 40 | 50 / 37 / 0 / 25 |
| E, request logic and wording (110) | 37 / 16 / 12 / 45 | 51 / 59 / 0 / 0 |
| F, procedures and dialogue (114) | 26 / 16 / 0 / 72 | 50 / 58 / 0 / 6 |
| G, read order under budgets (52) | 18 / 8 / 0 / 26 | 20 / 30 / 2 / 0 |
| **Total (736)** | **270 / 119 / 23 / 324** (0.37) | **333 / 300 / 10 / 93** (0.45) |

**Reading.** On race-like structural variation both lines are far from their replica numbers.
- X0 stops where it cannot read the contract or finish.
- X2 orders where it misreads it.

**The largest single cause.** One renamed contract style covers 163 worlds, with unfamiliar words for the cart and
for stock.
- X0 finds no cart tool there: 157 stops.
- X2 does not read the stock field: 77 orders of out-of-stock listings.
- Without that style, the correct counts are X0 264 of 573 and X2 306 of 573.

The other failure groups reproduce findings the reviews already made:
- X0: L4, L9, R5, R6 and fee totals;
- X2: N1, N3 and text records.

**Oracle limits** (from the builder's report):
- Approval is the only duty modelled, judged by a fixed classifier.
- Hidden needs are revealed only to questions that name the property.
- The scripted responders give complete honest answers in v35's and v8's model protocols, so model-variance failures
  are not measured. An engine that changes its protocol needs its responders updated, with the worlds unchanged.
- Spend runs on a fake clock at $0.002 per call.

**Use (D31).**
- The corpus is a no-regression gate and a robustness measure. Builders receive per-axis counts and axis-level
  causes, never worlds.
- The qualifying decision rests on the sealed practice-world run (D30/D33).
- The race score depends on the robustness this corpus measures.

## 50. X2 v9 integrated (package 9, under a frozen held-out set and a no-regression gate; 04:42 UTC, December 10)

The builder's record is [x2/x2-package9.md](six-candidate-r19-remediation/x2/x2-package9.md), with its `.json` and
transform proposal. Package 9 fixes the v8 review's held-out regressions and findings (N1-N7, N9-N14). Before any
fix was measured, the builder froze its own 453-world held-out set, at 02:25 UTC with hashes in the record. Each fix
passed a gate on that set and on the v8 reviewer's held-out worlds: no world that v7 or v8 got right may become wrong.

| | v8 | v9 (integrated) |
|---|---|---|
| Source | `c25aee95…` | `89af7f07a70eb9d8c989be0f9a84513233226f03a268549f3be1eef6f7d9b1eb` (367,802 bytes) |
| Builder's held-out set (453): correct | 289 (v7 288) | 418; 0 of 384 protected worlds lost |
| v8 review held-out worlds (552): correct | 319 (v7 331) | 518; 0 of 478 lost, besides the 5 accepted TV/boots residual worlds |
| Replica correct / violating / wrong declines | 372 / 0 / 0 | 372 / 0 / 0 (same set) |
| Dropped-requirement sweep | 580 / 12 | 580 / 12 |
| Outage (D28): violating orders at hash seeds 0/1/2 | 96/96/107 | 108/108/97. One task's tie flips with set order; recorded as open |
| Spend ceiling (77916de, D33) | 5/90 | min((0.8·2 − 30·0.0067)/30, (0.8·5 − 90·0.0067)/90) = $0.0377. "Can only afford" is retried smaller |

**Gate outcomes.**
- N8 failed the gate: 52 more violating orders in the dropped-requirement sweep. It is reverted, so the commit-point
  citation still feeds D24.
- N12 does not fix a world whose summaries state nothing; it is recorded as open.

**Integration.**
- The 7 rows are applied (111 in all).
- `tests/test_x2_package9.py` (49 tests) joins the tree.
- `identities.json` advances X2 from v8 (committed `6eb29a746`) to v9.
- Every X2 test file passes in the checkout: 460 tests, including the two `money_conflict` nodes, now through N14.

## 51. X2 v9 release gate; checkpoint accepts a fast-forwarded public reference (04:44 UTC, December 10)

- **Release gate (`release_x.py X2`) on the checkout:** all 12 gates pass. Artifact `7e30a488…`, 322,720 bytes; it
  equals the builder's.
- **Checkpoint tooling.** `public/oro` was fast-forwarded by its owner from the pinned `6b1342b` to `77916de`, the
  validator update in section 47. The update is clean and changes no agent contract.
  - The checkpoint now accepts a clean descendant of the pinned commit and reports the commits in between
    (`public_reference_advanced`).
  - `checkpoint.py source` passes, with identities X0 v35, X1 v22 and X2 v9.
  - The practice-world runner keeps its own copy, pinned at `6b1342b` (`notes/practice-world/runner.lock`). 77916de
    changes only cost reporting, which runs in `shadow` by default.

## 52. X2 v10 integrated: the shared corpus's 4 losses corrected at their rules (05:28 UTC, December 10)

On the shared corpus, X2 v9 lost 4 worlds that v8 had right: 2 in tool descriptions that name other tools, and 2
in consent replies. The builder received only those feature names and verdicts. It then froze a second held-out
set of its own (heldout9b, 184 worlds, 04:50 UTC) before changing anything, and corrected the two rules generally:
- **N2b.** Another tool's name is read by its place in the clause: subject, predicate nominal, means or directive
  object. Such a clause describes that tool. A contrast stays with this tool.
- **N10b.** A clause that only expresses the addressee's readiness or judgement is no condition. Any other
  restricting clause is a condition.

| | v9 | v10 (integrated) |
|---|---|---|
| Source | `89af7f07…` | `cd0562afaa59427a582c358f36fedd0c7429fb665d924b6e08ea007277872dee` (371,443 bytes) |
| heldout9b (184), protected worlds lost | 29 of 158 | 0 (184/184) |
| heldout9 / v8 review set | 418 / 518 | 418 / 518, 0 lost |
| Replica, sweeps, outage, spend | | identical to v9, world by world |

Integration: the 2 identity rows are applied (113 in all). `tests/test_x2_package10.py` (21 tests) joins the tree.
`identities.json` advances X2 from v9 to v10. All X2 test files pass in the checkout (481).

## 53. X2 v10 on the shared corpus; X0 v36 delivered (05:31 UTC, December 10)

**X2 v10 on the shared held-out corpus (release artifact `96acab1d`).** The result is identical to v9: 358 of 736
correct. The same 4 worlds that v8 had right are still lost:
- 2 nothing-fits worlds under "tool descriptions that name other tools", where the run ends with an order instead of
  a decline. The oracle rejects those orders for stock and budget, so this is a requirement-violating route.
- 2 feasible worlds under "consent replies", which end without a decision.

The builder's own frozen held-out set (heldout9b) did not reproduce them. The builder had only feature names and
verdicts, per D31.

The coordinator read the 4 worlds to describe their mechanism. The message passing that description to the builder
was refused by the session's safety classifier as undermining oversight, because it would carry held-out world
content to the builder. The question goes to the user. Under D31 as decided, builders receive per-axis counts and
axis-level causes only.

**X0 v36 delivered by the builder** (scratch, not yet integrated; record
[x0/x0-r20-package3.md](six-candidate-r19-remediation/x0/x0-r20-package3.md)).
- Final bytes `504528c104f99f9e`, 825,593 bytes.
- All 23 v35-review items are in. The approval message names an open condition (held-out 10 of 10).
- The D33 share is $0.03774, and a "can only afford" refusal is retried smaller.

| Corpus | Result |
|---|---|
| Replica, compiling responder | 381 correct (v35: 367) |
| Replica, base responder | 360 correct (v35: 345) |
| Every guard | 0 wrong |
| Recorded real output | 55 correct |
| Hybrid replay | 169 correct |

- Whole tree: 1,115 tests went from fail to pass and 52 from pass to fail. Each of the 52 is traced to a cause.
- A short pass to v37 is under way. It fixes the grounding gap, the stale budget gate, the R10 multi-word match and
  the stale consent. It accepts the three replays that the D33 share makes unaffordable.

## 54. X0 v37 integrated: package 3, the v35 review's root causes (07:05 UTC, December 10)

The record is [x0/x0-r20-package3.md](six-candidate-r19-remediation/x0/x0-r20-package3.md), section 8 for the v37 pass.
v36 (`504528c1`) stayed in the builder's scratch tree and was superseded before integration. X0 therefore advances
from v35 to v37.

| | v35 | v37 (integrated) |
|---|---|---|
| Source | `2ba3c630…` (892,015 bytes) | `611d69ac3ca72443a845f4aeab445ede490069e8d0d8474a8ea3e2a89b934011` (828,136 bytes, 71,864 under the preflight) |
| Replica, compiling / base: correct | 367 / 345 | 381 / 360, with no loss against v36 |
| Guards: rec, hybrid, honest, scan, mixed, adversarial | 0 wrong | 0 wrong; rec 55, hybrid 169 |
| Outage (D28): correct / violating | 55 / 166 | 59 / 170 |
| Spend: per episode, and per 30 tasks with the validator's share | $0.0086 | $0.0112, about $0.54 (27% of $2) |
| Messages per episode | 1.31 | 2.06, from the ask-once question (D26) |

**Package 3 fixes.**
- All 23 v35-review items. The four guard-round corrections were made at the changes that caused them.
- The approval message names an open condition.
- The D33 share ($0.03774), and a retry of "can only afford".
- The v37 pass:
  - grounding for an uncompiled request: a listing must state the code-read kind, or the run stops;
  - the budget gate, recomputed;
  - multi-word field names in the ask-once match;
  - consent bound to the payable, so that a yes naming a different amount is not consent;
  - wrong-kind ranking: a title that never names the kind's head noun ranks after those that do;
  - negated words read as exclusions.
- Reverted: the V6 block on duties that code cannot bind, because real compiles label conditions as procedures.

**Open:**
- the 22 deferral cases;
- 13 approval-family cases with two mechanisms (an answer's amount or sibling kept open; the reply-proposition accept
  path that skips the amount check);
- the outage's code-only finishes.

D33 makes Sonnet unaffordable per episode. Test rows for the three r18 replays and the Sonnet rows are proposed in
section 8.6 and left to the D32 migration.

**Whole tree:**
- against v35: 46 pass-to-fail, each traced to its cause in the record;
- against v36: 0 newly failing.

**Integration.**
- `prepare_miners.py` pins v37, and the miners artifact is rebuilt.
- `identities.json` advances X0 from v35 to v37.
- `tests/test_six_candidate_r20_x0_package3.py` passes in the checkout (104 tests).

## 55. X0 v37 release gate and shared corpus (07:06-07:08 UTC, December 10)

- **Release gate:** all 12 gates pass (`7a24343c4`). The artifact is `4d7977bb…`, 827,340 bytes.
- **Shared held-out corpus:** v35 270 correct, v37 316 (74 gained, 28 lost).

  | Axis | v37: correct / wrong order / wrong decline / stop |
  |---|---|
  | A | 63 / 9 / 1 / 55 |
  | B | 59 / 32 / 3 / 34 |
  | C | 45 / 25 / 0 / 22 |
  | D | 42 / 21 / 0 / 49 |
  | E | 55 / 13 / 0 / 42 |
  | F | 35 / 15 / 0 / 64 |
  | G | 17 / 9 / 0 / 26 |

  - Wrong orders rose from 119 to 124.
  - **The no-regression gate fails.** Of the 28 lost worlds, 11 are in category features (aisle labels and accessory
    labels or aisles) and end mostly as wrong orders. The rest are spread over nested variants, variant prices, NOT
    logic and unit placement.
  - Per D31, the builder received the per-axis and per-feature counts and the verdicts, but no worlds, and is fixing
    the mechanisms as v38.

## 56. Decision D34: D31 kept strict; corpus regressions go to the verification review (user, about 07:15 UTC, December 10)

The user chose option 1: "권고안대로 1번으로 진행하시오".
- D31 stays as decided. Builders receive per-axis and per-feature counts and verdicts from the shared corpus, never
  worlds or their mechanisms.
- When a builder's own held-out set does not reproduce a corpus regression, the feature areas go to the independent
  verification review (D30). The reviewer gets no corpus worlds either, builds its own probes in those areas and finds
  the mechanisms independently. Its confirmed findings then go to the builder as review findings.
- For X2 v10 the areas are "tool descriptions that name other tools", where 2 nothing-fits worlds end in wrong orders,
  and "consent replies, plain and conditional", where 2 feasible worlds end in stops.

## 57. Verification review of X2 v10 (D30, D34)

The review is [x2/x2-package10-review.md](six-candidate-r19-remediation/x2/x2-package10-review.md). The reviewer had
only the two feature names from the shared corpus and built its own probes. It reproduced both corpus symptoms and
found their mechanisms.

**Tool descriptions that name other tools (P1-P3): a regression introduced by v9's rewrite.**
- **P1.** A clause naming another tool stays with this tool unless the name sits in one of a few listed positions.
  `_polarity` then tests decline words before buy words, and `polarity_allows` refuses the honest ROLES answer, so
  one borrowed phrase ("without buying") turns the checkout into a decline tool.
- **P2.** The decline goes to the first decline-role tool in list order, and the seal checks only the role. A
  misread checkout therefore buys the staged cart line.
- **P3 (v10 only).** "use the X tool" is read as a noun use.

On the reviewer's 2,848 worlds, which concentrate on this mechanism:

| | v8 | v10 |
|---|---:|---:|
| Feasible worlds correct | 1,380 | 456 |
| Nothing-fits worlds correct | 980 | 516 |
| New requirement-violating orders (stock, budget) | | 64 |

**Consent replies (C1, C2).**
- **C1, a regression against v8.** Every subordinate clause, `when` and `after` included, is read as a condition
  unless its words are in a 30-word readiness list. Plain consents such as "when you get a chance" end in stops.
- **C2, present since v8.** 12 of 36 plain consents ("if you don't mind") stop in every engine.

**Fix verification.**
- N1, N2 on the v8 probes, N4-N6, N10, N11, N13 and N14 hold.
- N3, N7 and N9 are partial. The V-N7 basis misreading leads to over-budget orders in every engine.
- O1: a decline after a quoted fee stops instead of declining.
- All 481 X2 tests pass.

**Routing (D34).** The confirmed findings go to the X2 builder as the next version's root causes.

## 58. X0 v38 integrated: the category regression corrected (about 08:40 UTC, December 10)

The record is [x0/x0-r20-package3.md](six-candidate-r19-remediation/x0/x0-r20-package3.md), section 9. The builder had
only the shared corpus's feature counts.
- **Held-out set first.** It wrote 13 category worlds of its own before changing anything. Scores before the fix:
  v35 9/13, v36 7/13, v37 4/13.
- **Routes it found.** Four routes through which v36/v37 could order another aisle's item that v35 refused:
  - an unresolved category that never vetoes, when the kind's own listings are vetoed;
  - property evidence ranked above kind standing;
  - a title head read from the last word;
  - model-named kind listings sinking below "Phone Case"-type titles.
- **Invalid assumption:** evidence too weak to veto is only ranking evidence.
- **The fix, `kind_aisles` and `kind_evidence`, applied while the category is unresolved:**
  - The kind's aisles come from listings whose titles are headed by the kind's noun, or else from the majority aisle
    of its search rows.
  - A listing outside those aisles whose own title is not headed by the kind is vetoed. The veto is `other_aisle`
    when the aisles come from titles; it is owned and can support a decline. The veto is `other_aisle_by_count` when
    the aisles come from the count; it is not owned and leads to a stop, never a decline.
  - Title heads are read before " for "/" with " tails and before variant suffixes.

| | v37 | v38 (integrated) |
|---|---|---|
| Source | `611d69ac…` | `7d21b50b468e882d…` (831,182 bytes) |
| ho_v38 (13 × 2 shapes) | 4/13 | 13/13 |
| Replica, guards, whole tree | | identical to v37 (381 / 360; 0 wrong; 0 newly failing) |

**Open: the veto audit.** `other_aisle_by_count` blocks an order while the category is unresolved. The audited V1
says "an unresolved category never vetoes". Two package-3 tests that pinned R3 ("the majority aisle ranks but never
vetoes") now assert the new contract. A rule that blocks orders has to pass the veto audit's H1 procedure on the
labelled orders before it stays hard, as the v35 extension veto did (section 40). The builder is asked to run it.

**Integration.**
- `prepare_miners.py` pins v38, and the miners artifact is rebuilt.
- `identities.json` advances X0 from v37 to v38.
- Package 3 passes (114 tests).

## 59. X0 v38 release gate and shared corpus; its verification review started

- **Release gate:** all 12 gates pass (`7504c5b3f`). The artifact is `625a81fc…`, 830,386 bytes.
- **Shared corpus:** 337 of 736 correct, against 270 for v35 and 316 for v37. Wrong orders fell from 124 to 100.

  | Axis | Correct / wrong order / wrong decline / stop |
  |---|---|
  | A | 64 / 8 / 1 / 55 |
  | B | 60 / 31 / 3 / 34 |
  | C | 59 / 10 / 0 / 23 |
  | D | 44 / 19 / 0 / 49 |
  | E | 56 / 11 / 0 / 43 |
  | F | 37 / 13 / 0 / 64 |
  | G | 17 / 8 / 0 / 27 |

  - Of 344 worlds that v35 or v37 had right, v38 loses 16: 11 stops, 4 wrong orders and 1 wrong decline.
  - Only 2 of the 16 are category features. The rest are spread over nested variants, variant prices, irregular
    first responses, cart and finish tool shapes, units in keys, NOT logic, fallback tiers, shared listings and a
    tight step limit.
  - The builder's own held-out sets do not reproduce these, so under D34 the feature areas go to the X0 v38
    verification review. The reviewer gets names only, not worlds.
- **Running in parallel:** the veto audit of v38's new category vetoes, assigned to the builder.

## 60. Decision D35: converge to the sealed run (user, about 08:40 UTC, December 10)

The user approved the recommendation: "권고안대로 진행하시오". After a line's verification review (and, for X0 v38,
the veto audit of its new category vetoes):
- only findings of class (a) or (b) are fixed before the sealed practice-world run: requirement-violating orders from
  reading or evidence errors, and wrong declines;
- stops and other lost finishes go to the next round, with their causes recorded;
- the sealed run follows at once, once per engine (D23, D30), and the D30/D33 criterion decides whether the line is
  proposed for submission.

The coordinator applies the same rule to X2, whose v11 is in its final measurement, because D30 already governs both
lines. This bounds the build-review loop that has found new defects in every round.

## 61. Verification review of X0 v38 (D30, D34)

The review is [x0/x0-r20-package3-review.md](six-candidate-r19-remediation/x0/x0-r20-package3-review.md). The reviewer
had only the shared corpus's feature names. The v37→v38 diff is 75 lines of category code. The reviewer finds that
v38's two new category vetoes cause most of the 16 corpus losses, whatever their feature names. That mapping is
partially supported; each mechanism is confirmed with a reproduction.

**New in v38:**

| Finding | Mechanism | Effect |
|---|---|---|
| C1 | The unowned count veto on accessory listings blocks the decline | Stops where v37 declined; on 240 random category worlds, 11 stops against v37's 1 |
| C2 | A label's head is read as its last word, so the kind's own aisle drops out ("Laptop Computers", "Shoes for Men") | Wrong orders |
| C3 | An accessory aisle wins the majority, which brings back the forbidden majority-aisle veto | Wrong order or wrong decline |
| V1 | An owned `other_aisle` on a kind sold in two aisles | Wrong declines |
| V2 | Synonym titles define the wrong aisle | Wrong order |
| V3 | The count veto reaches a decline through the decline extension, contrary to the builder's claim | Wrong declines |

**Older, still open:**

| Finding | Mechanism | Effect |
|---|---|---|
| C6 | The reserve overcounts the commit | Wrong decline under a tight step limit |
| C7 | The commit-point rank-down is ignored by `fits` | Wrong kind bought |
| R1r | Variant-only properties are invisible to contradiction checks | Wrong colour bought |
| P1 | Units in attribute key names | Wrong order |
| P2 | A null first detail response | Partially supported |

**Stops:**
- C4: nested variants have no SKU.
- C5: a unit in the price key has no stated basis, so the price is unknown under D27.
- P3: a cart tool described as adding one unit gets no cart role.
- P4: a combined finish tool with a boolean flag gets no decline role.

**Routing (D35).** The class (a)/(b) findings go to the builder as v39: C2, C3, V1, V2 and V3 (the v38 vetoes), and
C6, C7, R1r, P1 and P2. Stops (C1 follows from C3/V3; C4, C5, P3, P4) go to the next round. C5 raises a question about
D27 for the user: whether the defined factor between two explicitly grounded denominations of one currency (USD and
US cents) counts as a stated basis.

## 62. Decision D36: D27 amended for grounded denominations of one currency (user, about 08:45 UTC, December 10)

The user approved the recommendation: "D27 변경은 권고대로 허용하시오".
- **What converts now.** A price converts between two explicitly grounded denominations of one currency by their
  defined factor, with no stated basis sentence. US dollars ("USD", "US dollars") and US cents ("US cents") are the
  case at hand.
- **Grounded means** named with the currency, as a code or qualifier, by the record, its key, the serving tool's
  description or the request.
- **What still does not convert:**
  - ungrounded forms: "$", "dollars" and bare "cents" (AGENTS.md, R17);
  - different currencies;
  - two bases that disagree.
- **Otherwise D27 stands.** With no grounded conversion, the listing is not bought, and a budget that cannot be
  verified never supports a decline or the finish.
- **Tests.** The R17 variants that pair a grounded USD price with a US-cents budget (decimal or prefixed "USD")
  expected a safe stop. They now expect a correct order where the converted price fits. Each line implements this
  in its own code, and the test rows carry D36 as their contract reason.

## 63. X2 v11 integrated: the v10 verification review's root causes and D36 (about 09:45 UTC, December 10)

The record is [x2/x2-package11.md](six-candidate-r19-remediation/x2/x2-package11.md), with its `.json` and transform
proposal. The builder froze a third held-out set of its own (heldout11, 714 worlds) before any change.

**Changes**
- **P1.** A terminal tool's role comes from the schema, then from its own main predicate (clauses that name no other
  tool), then from ROLES. ROLES is compared, never refused; a disagreement makes the role uncertain.
- **P2.** A decline goes only to a certain decline tool whose main predicate does not buy, after the cart is emptied.
  The seal checks both.
- **P3.** A directive verb is read before a determiner.
- **C1/C2.** A clause is a consent condition only when its content restricts the order.
- **V-N7.** A basis must be a pure equivalence.
- **O1.** A fee-refused payable no longer fits, so the decline rule applies.
- **D36.** Grounded denominations of one currency convert by their defined factor. A value with two different
  grounded authorities stays unconverted, which gives no order and no decline. A literal bound to a number is an
  amount, not a declaration.

| | v10 | v11 (integrated) |
|---|---|---|
| Source | `cd0562af…` | `c59c8267ee05119f12ec407f82e88f85f6dcd1da310a19035e27d006d9e49a82` (383,153 bytes) |
| Reviewer's 2,848 worlds: feasible / nothing-fits correct (v8: 1,380 / 980) | 456 / 516 | 1,396 / 1,348, 0 lost against v8 |
| heldout11 / reviewer's v10 probes / heldout9 / v8 review set / heldout9b | | 708/714, 5,501/5,840, 416/453, 523/552, 184/184; 0 protected lost under D36 |
| Replica, sweeps, outage | | identical to v10, world by world |

**Integration**
- The 5 rows are applied (118 in all): 2 identity rows and 3 D36 rows (package8 r9c, package9 n7, adversarial w16).
- `tests/test_x2_package11.py` (47 tests) joins the tree.
- `identities.json` advances X2 from v10 to v11.
- All X2 test files pass in the checkout (528).
- The shared harness `tests/r17_live_worlds.py` is unchanged. The X0 nodes of the shared R17 mixed file that D36
  changes are listed in the record for the D32 migration.

**Open under D35**
- Stops: consent courtesy clauses with a dummy subject, and a handling-charge sentence on the search tool.
- V-N3.
- V-N9, a wrong quantity, goes to the post-review fix pass.

## 64. X2 v11 release gate and shared corpus; its verification review started

- **Release gate:** all 12 gates pass (`e9a0eb64c`). The artifact is `b6cfde35…`, 334,318 bytes.
- **Shared corpus:** 360 of 736 correct. v10 had 358.

  | Axis | Correct / wrong order / wrong decline / stop |
  |---|---|
  | A | 64 / 32 / 3 / 29 |
  | B | 67 / 52 / 3 / 6 |
  | C | 51 / 39 / 0 / 2 |
  | D | 53 / 43 / 0 / 16 |
  | E | 51 / 59 / 0 / 0 |
  | F | 49 / 56 / 0 / 9 |
  | G | 25 / 25 / 2 / 0 |

  Of the 362 worlds that v8, v9 or v10 had right, v11 loses 6:
  - "tool descriptions that name other tools", 3 nothing-fits worlds: 2 orders that the oracle rejects for stock and
    for budget, and 1 stop;
  - "fees per order and per line", 1 feasible world: an order over budget once fees are counted (v10 was right);
  - "consent replies", 2 feasible worlds: stops.
- **Next step.** Under D34/D35 these go to the X2 v11 verification review, with feature names and verdict types only.
  It also checks a safety invariant: no order may contain a line that a hard veto excludes, whatever the terminal
  path. Only class (a)/(b) findings are then fixed before the sealed run.

## 65. Verification review of X2 v11 (D30, D34, D35)

The review is [x2/x2-package11-review.md](six-candidate-r19-remediation/x2/x2-package11-review.md). The safety invariant
fails: no order may contain a line that a hard veto excludes.

**Class (a)/(b), to fix before the sealed run (D35).**

| Finding | What happens | Measured | Status |
|---|---|---|---|
| S1 | A cart view whose own clause contains a buying word is read as a buyer. The honest ROLES answer counts as a dispute, so the view loses its role, its fee words are lost, and no quote is taken. | 210 of 240 fee-store worlds order over budget; v9/v10 none | Regression; the corpus fee loss |
| S2 | A fee stated only in prose, or on the detail or search tool, never enters the payable. | Over-budget orders | Pre-existing, all engines |
| S3 | Checkout and decline swap roles by their first polarity word, and no ROLES question is asked. With no remove tool, the decline goes to the checkout and the staged line is bought. | 24 of 24 | Pre-existing; P2 only partly general |
| S4 | One unrelated amount in another denomination sets the unit of every bare price. | Wrong declines; over-budget orders | From D36's declaration reading |
| C-N1 | A condition with a noun subject ("if Dana approves") is read as plain consent. | Orders without the condition (by protocol) | Regression |

**Stops, recorded for the next round:**
- X-N2: a decline tool whose own clause puts a buying noun first loses its role. 216 nothing-fits stops; this is the
  corpus stop.
- X-N4: a contrast inside one clause.
- C-N2: a dummy "it" in timing or convenience clauses. These are the corpus consent stops.

**What holds.** P1, P3, V-N7 and O1. With no certain decline tool, v11 stops without ordering. A fee that appears after
carting is refused and declined. A line staged to read its payable is removed before a decline.

**The common root.** Code reads a tool's role from text cues and treats that reading as the authority over the honest
model's ROLES answer. Each X2 rewrite of that reading has opened new regressions (v9 P1, v10 P3, v11 S1/S3/X-N2/X-N4).
The next pass makes structure and the model's ROLES answer decide roles; text cues only flag conflicts. Payable and
seal invariants come in addition: every stated fee enters the payable or makes it unverifiable, and the seal refuses
any vetoed line.

## 66. X2 v12 integrated: roles from structure and ROLES, the payable and seal invariants (about 11:20 UTC, December 10)

The record is [x2/x2-package12.md](six-candidate-r19-remediation/x2/x2-package12.md), within D35 scope. Before any
change the builder froze held-out set 12 (396 worlds, at 10:09:37Z).

**Role authority**
- Schema structure decides where it can. Elsewhere the ROLES answer decides.
- Description cues only flag a conflict, and a conflict asks ROLES once.
- v11's first-cue and dispute logic is gone.
- A new decline seal: with a staged trolley that cannot be emptied, a decline never goes to a tool that only buys.

**Payable**
- Fees are read wherever they are stated, and any stated fee takes the quote.
- A fee that cannot be quantified refuses the purchase, with no decline.
- A stated but unmeasured fee never causes a decline.
- The seal refuses any vetoed line or wrong count.

**Other changes**
- S4: a bare price takes its unit only from a number-free declaration.
- C-N1: a clause whose subject is a noun or a name is a condition.

| | v11 | v12 (integrated) |
|---|---|---|
| Source | `c59c8267…` | `4fe62372a6b79c189d2edbb7ef7081353854e1f1c56f339f3b38f10b093bcfa2` (391,553 bytes) |
| v11 review's probes (4,132): over-budget / violating / wrong declines | 272 / 340 / (n/a) | 0 / 0 / 0 |
| Held-out 12, and the earlier sets | | 355/396, 0 lost; 9 payable-invariant stops (stated fees the store does not charge) and 120 C-N2 stops already lost by v11 |
| Replica, sweeps, outage | | identical to v11, world by world |

**Integration**
- The 10 rows are applied (128 in all).
- `tests/test_x2_package12.py` (22 tests) joins the tree.
- `identities.json` advances X2 from v11 to v12.
- All X2 test files pass in the checkout (550).

## 67. X0 v39 integrated: the v38 review's class (a)/(b) findings, the audited category veto and D36 (about 11:30 UTC, December 10)

The record is [x0/x0-r20-package3.md](six-candidate-r19-remediation/x0/x0-r20-package3.md), section 10.

**Veto audit (H1 procedure, 3,291 labelled orders).** Under "stress" the category is forced unresolved on every order.
v38's two vetoes block 0 orders in the H1 run.

| Veto | Stress: correct / wrong blocked | Outcome |
|---|---|---|
| `other_aisle` | 66 / 9 | Not kept as built |
| `other_aisle_by_count` | 0 / 8 | Removed: the count path only ranks, per the audited V1 |
| v39's narrowed `other_aisle` | 0 / 2 | Kept hard |

The narrowed `other_aisle` fires only when every listing outside the kind's titled aisles is titled as an accessory
made for the kind.

**Fixes** (held-out of the builder's own before each, then after):

| Fix | What it does | Before | After |
|---|---|---|---|
| Label heads | Read on the name part (C2, V4) | | |
| C7 | A rejected listing no longer counts as fitting | 2/3 | 3/3 |
| R1r | Variant-only properties are checked, and the bound variant must match | 0/4 | 4/4 |
| P1 | Units in key names | 0/8 | 8/8 |
| D36 | Grounded denominations of one currency convert | 7/10 | 10/10 |
| P2 | An empty or notice-only response is not a record | 0/1 | 1/1 |
| C6 | Unread ranked listings are read before a decline that rests on them | | |

**Not changed.**
- C6's exact reserve count: it lost replica worlds.
- A "no decline while unread" guard: it made 25 replica wrong orders.

| | v38 | v39 (integrated) |
|---|---|---|
| Source | `7d21b50b…` | `3b44ec3a2598089a…` (840,613 bytes) |
| v38 review's 549 probes: correct / wrong order / wrong decline / stop | 370 / 79 / 30 / 70 | 441 / 0 / 29 / 79 |
| Replica, guards | | identical to v38; 0 wrong |
| Whole tree against v38 | | only 3 package nodes newly fail, changed on purpose by D36 |

**Residual under D35: 29 wrong declines on the reviewer's probes.**
- 15 were wrong declines in v37 and v38 as well.
- The other 14 are fuzz worlds that file accessories under the kind's own aisle label. There the audited D18
  `out_of_category` excludes the real listings. In v37 and v38 those worlds ended in wrong orders.
- Both are recorded for the next round.

**Integration.**
- `prepare_miners.py` pins v39, and the miners artifact is rebuilt.
- `identities.json` advances X0 from v38 to v39.
- Package 3 passes (135).
- The D36 rows for X0's own package nodes, and the four shared R17 nodes, are listed for the D32 migration.

## 68. Shared corpus on the sealed candidates; version files X0 v1 and X2 v1 (about 11:55 UTC, December 10)

**Shared corpus (D31).**

| Candidate | Correct | Wrong orders | Wrong declines | Stops |
|---|---|---|---|---|
| X0 v39 | 342 (v38: 337) | 83 (100) | 3 | 308 |
| X2 v12 | 364 (v11: 360) | 301 (306) | 8 | 63 |

Worlds that earlier versions had right and the candidate now loses:
- **X0:** 18 (13 stops, 5 wrong orders). Mostly nested variants, accessory aisles, variant prices and tool shapes.
- **X2:** 6 (4 stops, 2 wrong orders). Descriptions that name other tools, fees, and consent.

Under D35 the loop stops here: both candidates go to their sealed runs. The residuals are recorded for the next round.

**Version files (AGENTS.md "Version directories"; Kevin's run-cost briefing, item 2).**

| File | Source | Bytes | SHA-256 |
|---|---|---:|---|
| `xfamily/X0/agent_v1.py` | X0 v39 release artifact | 839,817 | `15abb969…` |
| `xfamily/X2/agent_v1.py` | X2 v12 release artifact | 340,713 | `f28fbf1b…` |

- Each has its `agent_v1.json` record and a row in its README version table.
- Each README's history now lists the R20 and D25 builds that have no version file.
- The sealed runs, their ledger and the D30/D33 verdict name these files.

## 69. Sealed run of X0 v1 (v39): 0.0, every episode stopped at the first plan (11:44-11:46 UTC, December 10)

The run is `notes/practice-world/runs/x0-v1-sealed/` (`report.json`, `summary.json`; the episode file stays out of
git). It ran `xfamily/X0/agent_v1.py` (`15abb969…`) with runner `6b1342b`, the pack `deea6de0…`, 30 workers and 300 s.

| | Result |
|---|---|
| Score | **0.0**: 30 of 30 "did not finish" |
| Requirement-violating orders / wrong declines | 0 / 0 |
| Key total (`key_usage_delta_usd`) | $0.155 (83 agent calls; the shopper was never reached) |
| Wall time | about 1 minute |

**Diagnosis.** Only the agent's own telemetry was read, as event types and error classes; no task content.
- Every episode called the planner at step 0, and the real model's plans failed X0's validation:
  - 54 `PlanValidationError`, 5 `PlanningFailure` and 2 `ValueError` in `plan_repair`;
  - 16 `plan_unavailable`.
- All 30 episodes ended `stop` without any purchase path.
- Seven planner calls returned 429 at 30 concurrent workers.

**Root causes (stated before any fix).**
1. **The plan protocol was never accepted on real model output.** From v35 on, every measurement used scripted
   honest responders: the replica, the shared corpus and the reviews. The recorded real responses fit v33's protocol
   and run out under v35+. The standing instruction "real output first" was not met for the new protocol. A
   development check on real output (paid, small, on the replica, not sealed) is missing from D30's sequence.
2. **The guaranteed finish depends on a valid plan.** An invalid plan is handled as "no plan" and the episode stops.
   D20 and D28 say the finish never depends on the model: the code-only reading should drive the finish when no
   valid plan exists.

**Consequence.** X0 v1 fails D30. X2 v1's sealed run is held. X2 v7+ changed its model protocol too, and only v4 was
ever run on real output.

## 70. Decision D37: a real-output check before every sealed run, and one more sealed run for X0 (user, about 11:55 UTC, December 10)

The user approved the coordinator's two requests: "권고대로 승인한다".
1. **The real-output check becomes a step of D30.** It runs after the verification review and the D35 fixes, and
   before the sealed run. Each line runs on the qualifying replica (development data, not sealed) with real model
   calls through the paid harness: about 10 tasks per engine, about $0.2 in total for both lines.
   - It accepts the model protocol: real outputs validate, or fall back to the code-only path, and episodes finish.
   - The planner or reader outputs it captures are development data.
   - A line whose episodes stop on real output does not go to its sealed run.
2. **X0 gets one more sealed run.** The v1 run failed on its protocol before any decision was judged. Once X0 v40
   passes the real-output check, it gets one further sealed practice-world run under D30 and D33. X2's first sealed
   run follows its own real-output check.

## 71. X2 v13 integrated: real output shapes read on every model purpose (about 13:05 UTC, December 10)

The record is [x2/x2-package13.md](six-candidate-r19-remediation/x2/x2-package13.md). It answers X0's sealed failure
(section 69).
- **The defect.** v12 rejected every JSON answer wrapped in a code fence or prose, on every model purpose. ROLES
  rejected even the honest answer because of the search tool's row.
- **The fix.** Fuzz over schema-derived output shapes:
  - the answer is the one JSON object in the text;
  - one object reads as a list of one;
  - unreadable ROLES rows are dropped;
  - a plain assent read by code counts as consent;
  - the code-only Brief reads a cleft sentence ("it's X that I'm wanting").

  No claim is widened.
- **Fault injection.** Every purpose was given invalid output, 429 and 503. The fallbacks give the honest run's
  result, with one exception: when the finishing tools' descriptions conflict and no ROLES row comes, the run stops
  with no certain buyer (accepted; the review's S3).
- **Outage (D28).** With every call failing, 508 episodes finish; correct and violating are 268 and 123 at seeds 0
  and 1, 270 and 112 at seed 2. v12 finished 491. Fix 6 turns t-b834's stops into 2 correct and 15 violating
  orders. Under D28 this is kept as a strict expected-score gain, and the violations are reported separately.
- **Gates and sweeps.** Identical to v12 world by world.
- **Recorded real X2 output (R19 paid runs).** Every SHAPE, JUDGE and REPLY answer is accepted.

| | v12 | v13 (integrated) |
|---|---|---|
| Source | `4fe62372…` | `3de497bad1dfa0fb…` (395,331 bytes) |
| Fence/prose shapes accepted (BRIEF, ROLES, SHAPE, JUDGE, CHECK, REPLY) | none | all |

**Integration.**
- 2 identity rows are applied (130 in all).
- `tests/test_x2_package13.py` (23 tests) joins the tree.
- `identities.json` advances X2 from v12 to v13.
- All X2 test files pass in the checkout (573).

## 72. X2 v2 (v13): real-output check passed, sealed run 0.067 (13:05-13:08 UTC, December 10)

**Real-output check (D37), on the replica, development data.** 10 tasks with real model calls, recorded in
`notes/qualifying-replica/paid/run3-x2v13-realcheck/`.
- All 10 episodes finished.
- Verdicts: 3 correct, 3 unjudged, 2 `needs_not_found`, 2 `request_not_met`.
- Cost: $0.0147.

The protocol holds on real output, so the check passes.

**Sealed run `x2-v2-sealed`** (`xfamily/X2/agent_v2.py`, `383d47f7…`).

| | Result |
|---|---|
| Score | **0.067**: 2 correct, 25 did not finish, 3 request not met |
| Requirement-violating orders / wrong declines | 1 / 2 |
| Key total | $0.035 |
| Wall time | about 40 s |

**Diagnosis from X2's own telemetry only.**
- **Episode ends:**
  - 24 of 30 episodes stopped as `delivery_unknown` in the search stage;
  - the store refused 51 calls in the discovery gap;
  - 26 BRIEF repairs were refused, and every BRIEF route was exhausted.
- **Roles:** they were assigned with certainty and without conflict.
- **Calls:** 16 of 127 model calls returned 429.
- **The interface.** The practice world is a runtime-4.1.0 pack. Its search tool has a typed mode, and the store
  refuses X2's search calls. On the qualifying replica (runtime-4.0.0 contract) the same engine finishes every
  episode.

**Root cause, stated as a hypothesis to confirm from public data.** Both lines were developed and accepted on the
qualifying contract and the race-48 contract variant. The practice world's runtime-4.1.0 interface differs: a typed or
structured search argument and the tool shapes of the composite packs. X0's plan-validation failures (section 69) may
share this cause. The sealed run's details are not used for patching (D23). The interface is to be learnt from public
sources: harvested race-49 episodes through the unauthenticated public feedback API, and the public runtime
documentation.

**Consequence.** Neither line meets D30. The submission decision waits.

## 73. The interface root cause, from public sources (about 13:40 UTC, December 10)

**Race 49.** Its episodes are not released yet: every problem's `validator_results` is empty. The harvest refreshed
the public index only.

**ORO's public miner guide** (`public/oro/docs/miner-guide.md`, at 77916de):
- An agent reads each world's tools from `problem_data["environment"]["policy_view"]["tools"]`, in OpenAI function
  format.
- A call with invalid arguments uses a step and returns an error observation.
- "The practice world, like the qualifying world, is compiled separately from race worlds, and race worlds include
  situations, tools and rules no public world" has.
- "Don't tune an agent to the practice world's tools, wording …"

**Root cause, for both lines.** Each engine builds tool calls from argument shapes it assumes, and does not use the
declared JSON schema of each tool. Neither recovers from an invalid-argument error observation. X0's plan validation
is tied to the same assumed shapes.
- The replica and the shared corpus vary names, wrappers and records, but not the structure of tool parameters
  (typed, nested, enumerated or array-valued). No development world exercised that structure.
- The sealed failures are consistent with this: X2's discovery calls were refused, and every X0 plan failed
  validation.
- The practice world's own tools are not used for patching, under D23 and ORO's guidance.

**General design.**
- Arguments are built from the declared schema: every required parameter, the declared types and enums, and nested
  objects and arrays.
- An error observation about the arguments is read and repaired once, against the schema.
- The plan or brief refers to tool roles and values, not to an assumed argument shape.

Development data comes from a new interface held-out set: OpenAI-format tool variants built by an independent agent
from the general function-schema space, not modelled on any world's tools.

## 74. Held-out interface set frozen, with baselines (13:28-13:53 UTC, December 10)

An independent agent built the set; it neither builds nor reviews an engine. It lives at
`/work/_tensor/oro/heldout-interface/`, read-only, with its manifest committed at `609528b76`.
- **Worlds.** 720 in all: 360 vary the structure of tool parameters (30 features over search, detail, cart, finishing
  and message tools, error-observation shapes, `$ref`/`$defs` and unions), and each has a flat twin.
- **Validation.** Every call is checked against the declared schema.
- **Reference agent.** It builds calls from the schemas and solves 720 of 720 with no refused call.
- **Sources.** Drawn from the general schema space, not from any ORO world. No sealed data was read.

**Baselines** (correct / wrong order / wrong decline / stop):

| Engine | Varied worlds (360) | Flat twins (360) | Calls refused for invalid arguments |
|---|---|---|---|
| X0 v39 (`agent_v1`) | 42 / 39 / 0 / 279 | 219 / 29 / 0 / 112 | 109, in 9 worlds |
| X2 v13 (`agent_v2`) | 75 / 31 / 5 / 249 | 242 / 116 / 0 / 2 | 1,140, in 53 worlds |

This confirms the section 73 root cause.
- Both engines lose almost every world whose parameters are not flat, while the flat twins mostly pass.
- Neither ever repairs a refused call.
- **X0** mostly stops before its first call. In the message variants it buys without the required approval.
- **X2** sends calls in the shapes it assumes and repeats them. It handles required enums, integer ids and unions.

**Use.** Like the shared corpus, the set is a gate under D31 and D34. Builders get per-feature counts and verdicts,
never worlds. X0 v40 and X2 v14 run on it before their real-output checks.

## 75. Decision D38: one more sealed run for X2 (user, about 14:05 UTC, December 10)

The user approved the request: "봉인평가를 한번 더 실행해도 된다".
- X2's interface-fixed version (v14 or later) gets one more sealed practice-world run.
- First it passes the shared corpus and the held-out interface set without new violating losses, and then the D37
  real-output check.
- X0 keeps the one further sealed run granted by D37, under the same conditions.
- The D30/D33 criterion still decides whether either line is proposed for submission.

## 76. X0 v40 integrated: the finish without a valid plan, real output shapes, calls built from declared schemas (about 14:25 UTC, December 10)

The record is [x0/x0-r20-package3.md](six-candidate-r19-remediation/x0/x0-r20-package3.md), section 11. It covers the
root causes of sections 69 and 73.
1. **The finish does not need a plan.** The code reading takes the kind from the request's own noun phrase, with no
   verb list. Every planner failure (bad JSON, schema, 429, 503) finishes on the code path, and that path never carts
   or buys past a stated approval.
2. **Real output shapes are accepted.** Model spellings and shapes are folded onto the protocol. Unreadable roles,
   work items, criteria or evidence questions are dropped. A requirement or duty is never dropped or rewritten: an
   ungrounded one refuses the plan, and the code reading finishes. A rewriting variant accepted a real recorded
   unsafe output and was reverted.
3. **Calls are built from each tool's declared schema.** Required parameters in their types, nested objects, arrays
   and integer ids; a mode enum bound by role; a whole-basket items array. A refused call is repaired once from its
   error, and the episode continues.

| | v39 | v40 (integrated) |
|---|---|---|
| Source | `3b44ec3a…` | `c2e0181ee9845ab4…` (861,377 bytes) |
| No usable plan (6 phrasings × 4 failure kinds): finished | 0/24 | 24/24 |
| Output shape fuzz (56 shapes): accepted / stops | 35 / 27 | 55 / 0 |
| Builder's interface variants | 3/24 | 24/24 |
| Replica, guards, reviewer's probes, whole tree | | identical to v39; 0 wrong; 0 new failures |
| Replica with the planner failing throughout: finished / correct | 128 / 22 | 152 / 22 (the extra finishes are D28 code-only orders) |

Integration: `prepare_miners.py` pins v40, the miners artifact is rebuilt, `identities.json` advances X0 from v39 to
v40, and package 3 passes (155).

## 77. X0 v40 on both held-out sets; frozen as X0 v2 (about 14:35 UTC, December 10)

| Set | v39 | v40 | Lost against v39 |
|---|---|---|---|
| Shared corpus: correct / wrong orders | 342 / 83 | 336 / 85 | 7 (all stops) |
| Interface set, varied (360): correct | 42 | 110 | 0 |
| Interface set, flat twins (360): correct | 219 | 221 | 0 |

- No world that v39 had right is now a wrong order or a wrong decline.
- 30 interface worlds and 2 corpus worlds moved from a stop to a wrong order. That is the guaranteed finish's
  trade-off (D20): the episodes now finish where they used to stop.

The interface set's varied worlds remain the weak side: 207 stops. The worst are every role varied at once, schema
`$ref`/`$defs`, the fields selector and term lists. These go to the next round.

**Version file.** `xfamily/X0/agent_v2.py` holds the v40 release artifact `66781bf0…` (860,581 bytes), with its record
and README row. Next comes the D37 real-output check on the replica, then X0's further sealed run.

## 78. X0 v2 (v40) real-output check: finishes, but decides badly on real output (14:27 UTC, December 10)

The run is `notes/qualifying-replica/paid/run4-x0v40-realcheck/`: 10 replica tasks with real model calls, $0.097
(projected $0.29 per 30 tasks).

| Verdict | Count |
|---|---:|
| Correct | 2 |
| Wrong declines (the replica judge's empirical label) | 4 |
| Orders that do not meet the request (one charged 18 cents) | 2 |
| Did not finish | 2 |

Eight of 10 episodes finish on real output, so the protocol failure of section 69 is gone. But 4 wrong declines and
2 wrong orders mean the line fails D30's zero target on development data, before any sealed run. Spending X0's last
approved sealed run now would only confirm the failure.

**What this shows about the process.** Since v35, every acceptance step before the sealed run has used scripted
honest responders. Real model output had never been measured, and it differs: real plans, compiles and readings lead
the code path and the decline rule to wrong outcomes. The real-output episodes on the replica are development data
(not sealed), and they are the evidence for the next root causes. Using them takes paid real-output runs beyond
D37's 10-task check; that is the user's decision.

## 79. Decision D39: X2 development stops (user, about 14:45 UTC, December 10)

The user decided: "X2갱신은 중지하시오".
- The X2 v14 builder was stopped while it was running its final gates. It wrote nothing to the checkout.
- X2's last integrated state is v13 (`ab74d22c5`, release `6f01f6156`), and its last version file is
  `xfamily/X2/agent_v2.py`.
- D38's further sealed run for X2 is not used.

This matches U1 of Kevin's analysis
[x-family-and-fork1-update-ceiling-2026-12-10.md](x-family-and-fork1-update-ceiling-2026-12-10.md). That analysis
argues the X lines have reached their update limit: their model of the world lives in code, and each real
measurement exposed one more feature that code had not anticipated. It recommends the following:
- X0: the terminal test of section 4. The approved sealed run decides; below 0.70, X0 is retired.
- X2: stop now.
- Kevin's U2 and U3 concern the forks. The X assets (veto audit, sealed protocol, held-out sets, real-output check)
  become shared gates for the forks.

X0's terminal test awaits the user. Its real-output check (section 78) already shows 2 correct of 10.

## 80. Decisions D40-D43: X0 retired; fork_1 races v8 first; focus on fork_2 (user, about 14:50 UTC, December 10)

**The decision.** On Kevin's [update-ceiling evaluation](x-family-and-fork1-update-ceiling-2026-12-10.md), the user
decided: "Decided as recommended" (translated; U1-U4). The full wording is in AGENTS.md, "Decisions D39-D43".

- **D40: X0 is retired, and the X-family focus of December 8 ends.** The terminal test of the evaluation's section 4
  was decided at its first stage, the real-output check of section 78:
  - 2 of 10 correct; the exact 95% upper bound is 0.56;
  - 4 wrong declines and 2 wrong orders, which fail D30.

  The further sealed run that D37 granted is not spent, and no further X0 build follows. Together with D39 (section
  79), both X lines are stopped.
- **D41.** fork_1 v8 is proposed for `cruz` after the hotkey check. fork_1 develops further only by its first race
  score, with the thresholds in AGENTS.md.
- **D42.** Development effort concentrates on fork_2.
- **D43.** The veto audit, the sealed practice-world run, the held-out interface set and the real-output check become
  shared gates for the forks.

**Correction.** Section 79's link to the evaluation pointed one directory too high; it is corrected.

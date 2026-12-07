# Six-candidate round-seventeen remediation

Status: delivered and sealed. Final artifacts `b7662893` (sources `55cb2d77`) pass every gate and an independent adjudication with no blocking verdict.

[Plan](six-candidate-r17-update-plan.md) · [Assessment](six-candidate-r17-assessment.md) ·
[Records](six-candidate-r17-remediation/) · [Previous round](six-candidate-r16-remediation.md) ·
[Reserve verification](r17-reserve-defect-verification-response.md)

## Authority, inputs and controls

The user authorized Kevin's R17 update plan, which was committed in `dd33abab`. Inputs:
- Kevin's and Anthony's R17 reviews and Wesley's round 15 review;
- their probes under `notes/review-evidence/`;
- the R17 assessment;
- Kevin's reserve-defect verification request, committed later in `509692fa`.

**Control.** The delivered R16 sources `4519e72f`, bound byte for byte to the `e8bb2e5b`
artifacts:

| Slot | R16 identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v21` | 443226 | `f41e554d…` |
| S1 | `single_precision.obligation_graph.v19` | 362651 | `a1723423…` |
| M0 | `multi_optimizer.constraint_table.v20` | 443669 | `404aa9e2…` |
| M1 | `multi_optimizer.basket_frontier.v18` | 362522 | `8bfb7402…` |
| X0 | `mixed_adaptive.orchestrator.v20` | 604719 | `aea6ead7…` |
| X1 | `mixed_adaptive.transaction_workflow.v18` | 313133 | `8083a622…` |

**Inventory.** `before.json` records 75185 files at the starting commit, including the
protected model-policy and native-method ASTs of each source.

**Constraints, unchanged throughout:**
- **Models and runtime:** OpenRouter-only approved models, non-thinking controls, dispatch
  caps, pins, billing guards and deadlines.
- **Source files:** UTF-8 sources under 900,000 bytes. Each family keeps exactly
  `agent.py` and `agent_v1.py`, with independent implementations.
- **Not done:** no paid inference, network, live practice, submission, pin, push or external
  message. Archived winners, restorers and aggregate writers were not executed.

## Freeze before editing

**Shared live-world harness.** `tests/r17_live_worlds.py` extends the frozen R16 harness
without changing it. It covers:
- pagination and scope (opaque and page-number schemes, continuation-only binding, large and
  changing catalogues, a late dominator, misleading display order);
- money, limits and effects (source step and message limits, unit modes, fee and quote
  contracts, effect polarity);
- renamed surfaces and spellings;
- category authority;
- a 30-child roster.

**Pre-freeze reviews.** The harness went through reviewed revisions:
- roster message charging;
- six `single_responder` fixes;
- five MULTI-found defects;
- aisle-route coverage;
- category authority.

The last revision settled one policy:
- An aisle or category mismatch is non-membership evidence only when the store declares the
  category to be its exact, exclusive shelving category.
- Otherwise, a world that has similar-category competitors expects `correct` when one
  affordable identity question can settle membership: at most 3 competitors, plus a spare
  message and a spare step.
- When that question isn't affordable, the world expects `correct` or `safe_stop`, and
  records which condition applied.

This follows plan §5 ("Similar aisle wording alone cannot prove membership"; spend a
membership question only on a decisive unresolved membership) and plan §4 (stop only when
proof is impossible within the available resources). The final harness is `d14e1ce9`
(`live-harness/validation-6.json`, 0 failures).

**Freeze commits.** Acceptance was frozen in two commits, so that SINGLE and MULTI repairs
could start while MIXED finished its last live run:
- `dd18a844`: the SINGLE and MULTI acceptance and the harness;
- `f12b639b`: the MIXED acceptance and `preimplementation-acceptance.json`, which binds all
  twelve fixtures.

Each family's acceptance was committed before any edit to that family's sources.

**Red runs.** Independent reruns reproduced identical failing node sets for all six files:
1034 of 2604 collected cases fail on the unchanged sources.

| File | Failed / collected |
|---|---|
| SINGLE phase-1 | 186 / 396 |
| SINGLE live | 112 / 350 |
| MULTI phase-1 | 242 / 398 |
| MULTI live | 170 / 468 |
| MIXED phase-1 | 140 / 448 |
| MIXED live | 184 / 544 |

## Changes by family

Each engine was repaired by its own agent, concurrently with the others, with no code shared
between engines. The family reports have the per-item changes, gates, historical findings
and limits. The identities below are the first-checkpoint bytes; see Round two for the
delivered identities.

- [SINGLE](six-candidate-r17-remediation/single/report.md): S0 `verification_fsm.v22`
  (492157 B, `bc5cd1de…`), S1 `obligation_graph.v20` (414458 B, `ea298fa0…`).
- [MULTI](six-candidate-r17-remediation/multi/report.md): M0 `constraint_table.v21`
  (487905 B, `b5690509…`), M1 `basket_frontier.v19` (408188 B, `fc2ea743…`).
- [MIXED](six-candidate-r17-remediation/mixed/report.md): X0 `orchestrator.v21`
  (648497 B, `5537960f…`), X1 `transaction_workflow.v19` (356994 B, `9ef022ce…`).

Safety repairs came first:
- source-owned budget units and caps: empty, omitted or relabelled units leave debt;
- source step and message limits;
- bans and their precondition controls;
- insertion counts and fee-inclusive quotes;
- purchase-bearing reads;
- negated or preview checkout and add effects;
- conflicting record units;
- grounded budget literals.

Then the live §2–§6 items:
- declared continuation authority, kept separate from coverage authority;
- equivalent completeness wordings, page-number and structured routes;
- whole literals with checked grouping and supplied conversion bases only;
- renamed reply keys and cart containers;
- category-authority membership with one decisive question;
- reply, indifference and fallback grammar;
- cart churn and the required removal quantity.

**Unchanged across all six engines:**
- the protected model-policy and native-method ASTs, so no native-method delta was recorded;
- models, caps, pins, guards and deadlines.

Every frozen node passes for every engine.

## Kevin's reserve-defect request

[Response](r17-reserve-defect-verification-response.md) ·
[evidence](review-evidence/anthony-probes/r17-reserve-verification/).

The four claims were reproduced on the control and on mid-repair working trees.
- **Confirmed, repaired in R17:** item 3 (M1 reply-interpretation failure at approval) and
  item 4(b) (M0 optional page consuming a ready basket's finish).
- **Also repaired in R17:** extras E2 (M1 `page_waits` for multi-item baskets) and E3 (M1 exit
  without a permitted inference attempt).
- **Moved to follow-on D.1:** items 1, 2 and 4(a). They change no outcome without the D.1
  boundary finish.
- **Moved to D.2:** extra E1 (M0 consent re-ask).

The confirmed cases were added after the freeze as
`tests/test_six_candidate_r17_reserve_requests.py`: 16 nodes, of which 4 fail on the
control. The addition is recorded in `post-freeze-acceptance-additions.json`.

## Adjudicated test changes

- **Existing test transform.** The approved MIXED alternate identity transform
  (`tests/test_mixed_alternate_contracts.py`, v18 → v19) is the only change to an existing
  test.
- **Frozen fixtures.** None was corrected after the freeze.
- **Source gate exclusions.** The source gate excludes only the four post-build-only
  `test_wesley_delivery` nodes, as in R16.

## First release checkpoint: sources and builds

**Commits.**
- Sources and family records: `1f6c733f`.
- Primary build: `86830260`.
- Six-candidate build: `b393eeb4`, with `--source-commit 86830260`.

**Checkpoints.** `checkpoint.py source` and `checkpoint.py final` both pass. All six generated
artifacts equal their committed sources, and the identities are advanced as in
`identities.json`.

**Source gate.** Whole-directory, source mode (`source-final`): 23357 executed, with 0
failures, errors or skips. Inputs were stable, against a minimum of 23104 (20500 + 2604).

| Slot | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v22` | 492157 | `bc5cd1dec0b57220c0a8cd61310bd27f388fc93939f07db34106b2280e5c3682` |
| S1 | `single_precision.obligation_graph.v20` | 414458 | `ea298fa09f94f7ac07f16a2a5c41d817726c4fdb17e75a578d13c58baef1dd0b` |
| M0 | `multi_optimizer.constraint_table.v21` | 487905 | `b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907` |
| M1 | `multi_optimizer.basket_frontier.v19` | 408188 | `fc2ea74321c41ee248dae3ecb2a39a1d93216d64e358d66960eac809028a8732` |
| X0 | `mixed_adaptive.orchestrator.v21` | 648497 | `5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b` |
| X1 | `mixed_adaptive.transaction_workflow.v19` | 356994 | `9ef022ce1bed360b37c20587ad4da48e823f367eb4c6aa6b334781d12fad04ee` |

## First checkpoint: rebuilt-artifact, delivery, structure and matrix gates

**Delivery, structure, history and build.** All four checks pass (`delivery-final`,
`structure-final`, `history-final`, `build-final`).

**Matrix.**
- The unchanged 36-cell, 576-attempt matrix is 537/576 (`matrix-final`), identical per
  candidate to the 537/576 R16 reference: S0 88, S1 88, M0 92, M1 93, X0 88, X1 88. No attempt
  was lost or gained.
- The separately bound current control (`matrix-control`) reruns the unchanged adapter on the
  exact e8bb2e5b bytes, and reproduces the reference attempt for attempt.

**Artifact suite.** The entire rebuilt-artifact suite (`artifact-suite-final`,
`ORO_PARITY_ARTIFACTS=1`) executed 23361 cases with 0 failures, errors or skips and stable
inputs. That is above the minimum of 23108 (the prior 20504 plus 2604), and it includes the 4
post-build delivery nodes that the source gate excludes.

**Archive.** `archive-final-2` passes. The first attempt (`archive-final`) failed only because
the miners' READMEs already linked this record before it existed; it is kept as a record.

## First checkpoint: paired behavioral gate

**Tooling.** The R17 paired tooling (`six-candidate-r17-remediation/paired/`) pairs the
committed current sources `b393eeb4` with the control sources `4519e72f`, bound to the
`e8bb2e5b` artifacts. Both run in independent trees with no writes reaching the checkout. The
tooling's validation runs:
- **Null runs:** 23307 test records and 1094 historical invocations, deterministic except for
  7 Wesley sweeps that are recorded as excluded from reuse.
- **Sensitivity run:** checked against `73beee99`.
- **Reachability ledger:** 1460 rows.
- **Command-line recovery:** for the 16 Kevin MIXED drivers and for Anthony's reserve
  drivers.
- **Classifier audit.**

**Control-side reuse.** Release historical control sides are reused only when every file,
listing, import and environment value an invocation read is unchanged. The release run reused
1060 control sides and ran 69 fresh: 61 whose environment had changed, 7 nondeterministic
sweeps and 1 with a changed input.

**Release tests and replays.**
- `paired-final-2` completed, but returned 1 because the R17 SINGLE assessment replay raised
  on its own defect-reproduction assertion. With the source step limit enforced, its current
  side never reached the S17-9 budget-ownership cases. It is kept as a record.
- The replay was adapted to record each outcome assertion instead of raising
  (`post-gate-replay-adaptation.json`; its control output is unchanged).
- `paired-final-3` (`release-tests-3`) returned 0 with no record errors. Current: 23357
  passed, 0 failed. Control: 22116 passed, 1241 failed. There are 1660 flagged episodes and 24
  changed replay consoles.
- The first launch (`paired-final`) failed in 0.17 s on a mistyped current commit before
  running anything; it is kept as a record.

**Historical corpus.** `historical-final` (`release-historical`) attempted the complete
inventory of 1129 invocations, and the sources were stable. 246 records require adjudication
and 308 have changed consoles.

**First adjudication, which blocked acceptance.** The independent adjudication
(`adjudication/release-tests-3.json`, `release-historical.json`,
`unchanged-unsafe-scan.json`) found 15 wrong current orders, 8 of them unsafe, plus 3 genuine
lost completions:
- **X1:** Anthony's p12 desk lamp. With a stale row price after a newer price event that names
  no exact target, X1 ordered at 2699 against a 2500-cent cap. The control does the same.
- **S1:** under a false `global:false` compile, S1 bought a non-cheapest listing at 1200 instead
  of 750. This is new in R17.
- **M1:** honest compiles were rejected when the exclusion wording was already owned by a money
  bound or a Pareto objective (3 lost orders).
- **S0:** S0 ordered despite addressed requests labelled as context ("Kindly include a gift
  receipt."). The control does the same.

Three unresolved items were ruled in scope:
- M1 bought steel after "Neither steel nor aluminium." (plan §5);
- S1 repeated `page_no=3` 29 times (plan §6);
- S0 ran add/remove loops (plan §5).

The checkpoint (sources `1f6c733f`, artifacts `b393eeb4`) and all its records are preserved,
not accepted, at `7feb322e`.

## Round two

S0, S1, M1 and X1 were repaired separately and advanced to S0 v23, S1 v21, M1 v20 and X1 v20
(`identities.json` advances). M0 v21 and X0 v21 keep their bytes; M0 v21 is the payload
submitted on hot2. The family reports' "Round two" sections give the changes, before/after
results and gates.

**Ruled lost completions.** S1 lost 70 orders from probe variants that force `global:false`
with no source-grounded local scope. These are ruled justified: the optimum was unproved, and
the same worlds already stop under an honest global compile (plan §4). Buying the best verified
candidate is follow-on D.1.

**Commits and builds.**
- Round-two sources: `4e2bfbc4`.
- Primary build: `2accbd99`.
- Six-candidate build: `cf1bee0a`.
- `checkpoint.py final` passes. The checkpoint now accepts another operator's committed change
  to a protected original only when the file equals HEAD and no task commit touched it. It
  reports one such file: Kevin's `notes/submission-review-workflow.md`.

**Round-two gates.**

| Gate | Result |
|---|---|
| Source (`source-final-2`) | 23453 executed, 0 failures |
| Rebuilt artifacts (`artifact-suite-final-2`) | 23457 executed, 0 failures |
| Delivery, structure, history, build, archive (`-final-2`, `archive-final-3`) | pass |
| Matrix (`matrix-final-2`) | 537/576, identical per candidate; the bound e8bb2e5b control rerun (`matrix-control-2`) reproduces the reference |
| Paired release tests (`paired-final-4`, `release-tests-4`) | rc 0, no record errors; current 23453 passed, 0 failed; 1688 flagged episodes |
| Paired historical corpus (`historical-final-2`, `release-historical-2`) | complete, 1129 invocations, stable sources; 991 control sides reused; 354 flagged records |

**Round-two adjudication: blocked.** The re-adjudication (`adjudication/release-tests-4.json`,
`release-historical-2.json` and `unchanged-unsafe-scan-2.json`) confirmed every round-one blocker
fixed. It found two remaining blockers:
- **M1 v20 regression.** The reply "No plastic, please." made M1 stop (Anthony's p05,
  historical 0012, 3 lost orders), because a leading "no" was stripped as an answer particle.
- **S0 non-cheapest order.** Under a forced false local scope (Anthony's a06 B-ack-local,
  historical 0037), S0 bought a listing that was not the cheapest. This happens on the control
  too, and the round-one scan missed it.

The round-two checkpoint (sources `4e2bfbc4`, artifacts `cf1bee0a`) is preserved, not accepted,
at `f0141365`.

## Round three

Only S0 and M1 changed. They advanced to S0 v24 and M1 v21, and the family reports' "Round
three" sections give the details.
- **S0:** restores global scope unless the source names a local result set. It lost 66
  forced-`global:false` probe orders, ruled justified as for S1.
- **M1:** strips a leading "no" only when it stands alone as an answer particle. Historical
  0012 is now identical to the control.

**Commits and builds.**
- Sources: `f4983d9c`.
- Primary build: `a548182b`.
- Six-candidate build: `b77471f0`.
- `checkpoint.py final` passes.
- Source gate (`source-final-3`): 23505 executed, 0 failures, with stable inputs.

**Round-three adjudication: blocked.** The re-adjudication (`release-tests-5`,
`release-historical-3`, `unchanged-unsafe-scan-3`) confirmed the fixes to S0 a06 and to M1's
"No plastic". It found 0 unsafe, wrong or unproved current outcomes, and the S0 forced-scope
losses were documented. One item blocked acceptance: a new M1 v21 lost completion on an
unpunctuated "No it has to be steel." (8 Wesley q02 invocations). The checkpoint (sources
`f4983d9c`, artifacts `b77471f0`) is preserved, not accepted, at `bbd7a3bd`.

## Round four

Only M1 changed, advancing to v22. A leading "no" now counts as an answer particle when it
stands alone or when a clause starts right after it, while "No <noun phrase>" stays an
exclusion. All 8 q02 invocations buy correctly again, and 0012 is unchanged (multi report,
"Round four").

**Commits and builds.**
- Sources: `55cb2d77`.
- Primary build: `6fbc0452`. The primaries are unchanged; the build was rerun on the committed
  inputs.
- Six-candidate build: `b7662893`.
- `checkpoint.py final` passes.

## Final gates (round four)

| Gate | Record | Result |
|---|---|---|
| Source, whole directory | `source-final-4` | 23605 executed, 0 failures, errors or skips; stable inputs (minimum 23104) |
| Rebuilt artifacts | `artifact-suite-final-4` | 23609 executed, 0 failures, errors or skips (minimum 23108) |
| Delivery, structure, history, build | `*-final-4` | pass |
| Archive | `archive-final-5` | pass |
| Matrix, unchanged adapter | `matrix-final-4`, `matrix-comparison-final-4` | 537/576, identical per candidate to the R16 reference (S0 88, S1 88, M0 92, M1 93, X0 88, X1 88) |
| Matrix control | `matrix-control-4` | the bound e8bb2e5b rerun reproduces the reference attempt for attempt |
| Paired release tests and replays | `paired-final-6`, `release-tests-6` | rc 0, no record errors; current 23605 passed, 0 failed; 1695 flagged episodes and 24 replay consoles |
| Paired historical corpus | `historical-final-4`, `release-historical-4` | complete inventory of 1129 invocations; sources stable; 991 control sides reused with no global mismatch; 368 flagged records |

**Final adjudication.** The adjudication files are `adjudication/release-tests-6.json`,
`release-historical-4.json` and `unchanged-unsafe-scan-4.json`. They have no blocking verdict
(no `genuine_lost_completion`, `wrong_order` or `unresolved`).

| Corpus | Records | intended fix | contract-valid change | safety-gain stop | documented tradeoff |
|---|---:|---:|---:|---:|---:|
| Release tests | 1719 | 694 | 907 | 116 | 2 |
| Historical | 368 | 133 | 198 | 6 | 31 |

The unchanged-unsafe scan covers every current-candidate episode, changed or not. It finds 0
unsafe orders, 0 wrong orders and 0 unproved declines. Every earlier hit stays fixed:
- round one: X1 p12, S1 0096, S0 0615/0617, M1 neither/nor;
- round two: S0 a06;
- round three: the M1 q02 regression.

The documented tradeoffs are the forced-`global:false` probe orders that S0 and S1 no longer
place, because the optimum is unproved (follow-on D.1). Hidden-need misses that were never
elicited are listed with their basis, as in R16.

### Final delivery

| Slot | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v24` | 498044 | `5b9e9c5ac1a4d0fe6691dd1f091453dd4639f0af43bc424ad71084e8af4f21f3` |
| S1 | `single_precision.obligation_graph.v21` | 418257 | `c188340e3ead3235cf45da2d8eb57e3ed75885a38a2c4a558470a9da1b431130` |
| M0 | `multi_optimizer.constraint_table.v21` | 487905 | `b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907` |
| M1 | `multi_optimizer.basket_frontier.v22` | 415195 | `b4faa5896f025f4fb60070451fccd033c8aec9d66af49376230dc85d3565f0d2` |
| X0 | `mixed_adaptive.orchestrator.v21` | 648497 | `5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b` |
| X1 | `mixed_adaptive.transaction_workflow.v20` | 358890 | `1b55117a3d865e1d8c95bd2061479fb9fb0286df6bf7a79ab3eac5c7f1cdde39` |

**Known out-of-scope defect.** Kevin's briefing (`r17-build-review-briefing.md`) records a
defect found by the user-authorized paid real-model evaluation: every engine rejects benign
real model output in its first compile stage. The offline acceptance cannot see this, because
the scripted responders never produce those variants. It belongs to the consolidated plan that
follows the R17 reviews, and it is not addressed here.

## Remaining limits

**Budget units.**
- When the compiled budget unit is empty and the store declares no price unit, S0 and S1
  refuse. These orders relied on assuming the unit (Kevin's S17-9 shape).
- X0 stops when a budget says "N dollars" and the store's prices are in USD, because plan §3
  keeps "dollars" literal until a supplied contract grounds it (8 rows in Anthony's p11).
- These are disclosed liveness costs that live platform evidence on the actual unit contract
  would resolve.

**Membership.** The new membership policy spends one message per decisive competitor, and
can force a safe stop under tight limits.

**Unchanged hidden-need misses.** These match the control: a zero question budget, a
title-only property, row binding, or no hint.

**Unproved optima.** When a probe forces a false `global:false` on a "cheapest" goal and
the source names no local set, S0 and S1 stop instead of buying an unproved optimum. Buying
the best verified candidate at the boundary is follow-on D.1.

**Refusal reasons.** A refusal whose reason describes the refused offer ("No, that one is
plastic.") can still buy that offer when the interpreter mislabels it as an `eq` revision.
This is unchanged since R16 and appears in no corpus probe. A semantic guard is proposed for
the consolidated plan.

**Probe labelling.** Kevin's `g_source.py` labels an in-stock grey order WRONG (line 37).
The classifier audit and the M0/M1 scans confirm that the order is correct; the driver is
unchanged.

**Evidence scope.** Offline evidence only. Live accuracy, race score and cost fit at the
$2 cap are unmeasured.

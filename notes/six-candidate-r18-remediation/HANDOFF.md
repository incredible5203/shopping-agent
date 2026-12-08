# R18 build hand-off: Anthony to Wesley

On December 8, 2026 the user moved the implementation and build role from Anthony to Wesley
([decision](../submission-review-workflow.md#december-8-2026-wesley-builds-from-r18), `f04c0ab3`).
Anthony had already started building the confirmed
[R18 plan](../six-candidate-r18-update-plan.md). Following the user's instruction, he finished
the steps that were running, stopped, and is handing over from the next step.

Nothing in R18 has been accepted, built or sealed. The R17 delivery `b7662893` (sources
`55cb2d77`) and its records stay as they are.

## What is committed

### Acceptance freeze `72f759fe`

The freeze was committed before any source edit.

**Inventory.** `before.json` lists 143206 files at the plan commit `f5206ead`.

**Shared real-output replay gate.**
- `tests/r18_real_output.py` replays the 79 recorded real calls verbatim. A scripted minimal
  repair is always labelled as scripted.
- The gate also covers the reviewers' corpora: Kevin's 406 cases, Anthony's 65 cases, and
  Wesley's 314 approval-reply cases. Those include the 154 dishonest-label and 104
  value-naming replies.
- `tests/test_six_candidate_r18_real_output_replay.py` has 2756 nodes across all six engines.
- The harness was validated in `live-harness-r18/validation-3.json`.

**Family acceptance.**
- `tests/test_six_candidate_r18_{single,multi,mixed}_acceptance.py`, with their helpers.
- The scope follows plan §8: §1 for all six engines, §2–5 for the primaries, and local §2–3
  for the alternates, with X1 objective safety. §6 applies to every engine.

**Red runs.** Independent reruns reproduced identical failing sets: 778 of 3917 tests fail on
the R17 bytes. The details are in `preimplementation-acceptance.json` and `freeze-check/`.

**Tooling** (adapted from R17):
- the identities S0 v25, S1 v22, M0 v22, M1 v23, X0 v22 and X1 v21 (`identities.json`);
- the approved MIXED identity transform, v20 → v21;
- the control matrix, the R17 final at 537/576;
- `model-policy-deltas.json`, which allows each engine's `InferenceModelPolicy` AST to change
  only for the user-decided §5 routing. It exists and covers all six sources; m0-handoff.md
  wrongly says it is missing. `checkpoint.py` reports every policy change, and allows another
  operator's committed change to a protected original only when the file equals HEAD.

## The working tree (uncommitted, left in place for you)

Phase 2 has edited all six sources, the two builders (identity lines and the R18 record
link) and `tests/test_mixed_alternate_contracts.py` (the approved transform). It has also
added four new engine test files.

`handoff/tracked-changes-vs-72f759fe.diff` and `handoff/new-engine-tests.diff` reproduce
this state exactly on top of `72f759fe`; this was verified byte for byte. File hashes are in
`handoff/working-tree-state.json`. You can keep, cherry-pick or reset the working tree.

| Engine | Identity | Bytes | SHA-256 | Gate 1 (frozen R18 nodes) | Hand-off |
|---|---|---:|---|---|---|
| S0 | `verification_fsm.v25` | 535488 | `db55f5d3…` | 649/652 (acceptance 141 + new 47 + replay 464); 3 fixture conflicts | [s0](single/s0-handoff.md) |
| S1 | `obligation_graph.v22` | 464955 | `297ef512…` | 584/586; 2 fixture conflicts (A) | [s1](single/s1-handoff.md) |
| M0 | `constraint_table.v22` | 535444 | `096f0629…` | acceptance 231/247 (§6 not started, W14 decline, 1 real-body control); replay 480/485 | [m0](multi/m0-handoff.md) |
| M1 | `basket_frontier.v23` | 473836 | `991be353…` | acceptance 186/186; replay 47 of the 48 original failures fixed | [m1](multi/m1-handoff.md) |
| X0 | `orchestrator.v22` | 719368 | `a8911339…` | 678/683; clean-path cost projected at $0.43 per run (was $1.94) | [x0](mixed/x0-handoff.md) |
| X1 | `transaction_workflow.v21` | 398407 | `8fcf1154…` | acceptance 209/209; replay 433/436 (interface roles from schemas not built) | [x1](mixed/x1-handoff.md) |

Each engine was repaired separately, through its own mechanism (plan §9). No engine has a
native-method delta; X0 resolved Kevin G without touching its protected method. The
policy-AST changes are §5 only, and M1 and X1 left their policy unchanged. S1 and M1 keep
Sonnet-first reply interpretation as a recorded alternate-scope limit (plan §8).

### Known regressions to fix before any gate

These are recorded in the engine hand-offs, with node IDs.
- **X0, in the final batch:**
  - a wrong buy at step limit 7 in the Kevin G cases: the D.1 boundary read refusal applies to
    goals with no objective;
  - the spend guard doesn't bound Haiku/Luna calls after a Sonnet fallback;
  - four gate-2 regressions, including **r17 s4 cheapest-large-count buying 1200 while a 750
    listing exists (a wrong order)**.
- **M1:** 23 unresolved regressions in older suites:
  - 12 from the approval-speech re-ask;
  - 5 from the repair attempt loop;
  - 6 not yet diagnosed.
- **S0:** a fixture defect in its own frozen D.1 real-body test. `boundary_factory` builds a
  direct world for a body that binds cart tools. The proposed transform is in s0-handoff.md.

### Not done

- **§6.** Not started in M0. Partial in S0: the rarest-literal search ladder, D.4 and D.5 are
  missing. Partial in X1: interface roles derived from the schemas are missing.
- **Gates 3–5.** Not run on the final bytes: the paired historical check, the unsafe scans of
  R18 probes for every engine, and the final `candidate_structure.py` run.
- **Similarity.** S1 found that `schema_roles`, `unowned_sentences`, `node_shapes`,
  `bare_appraisal` and `literal_in_quote` push cross-family similarity slightly up, at most
  +0.0003, while staying at or below 0.016. The plan says the build must not raise these
  values. The restructuring is in s1-handoff.md.

## Old-test conflicts (no test edited)

Plan-driven changes contradict existing tests. They need recorded transforms in
`approved-test-transforms.json`, or `frozen-fixture-transforms.json` for frozen R18 fixtures,
each with its Git witness.

**Adjudicated, as drafts.** [adjudication/test-conflicts.md](adjudication/test-conflicts.md)
rules M0's 15 nodes, in 8 draft transforms, as plan-authorised (category a). They are
**drafts, not applied**, and were verified on a scratch copy against the bytes listed there.

**Pending adjudication:**
- **S1 A–D:**
  - A is a candidate frozen-fixture defect in the shared replay `check()`. A same-model repair
    of a prose body is reported as "accepted without repair". S0 fails the same two nodes.
  - B: fence acceptance.
  - C: the policy-AST pin.
  - D: S1's R17 no-order-at-boundary tests against D.1.
- **S0:** 6 old tests and 3 fixture nodes.
- **M1:** 16 plan conflicts:
  - the D.2 literal yes;
  - the single-object JSON rule;
  - the stated quantity;
  - D.1 after paging;
  - message capability.
- **X0:**
  - the policy/scheduler AST-freeze tests;
  - r12 `null_noop[True]` and r10 `omitted_money_metadata[incomplete]`;
  - two replay nodes that serve recorded Sonnet bodies to Haiku-first calls, while
    `test_active_model_contract` quarantines a wrong-served-model body.
- **X1:** `test_one_unambiguous_json_wrapper_can_complete[fenced|prose]` and
  `test_malformed_proposals_are_bounded_and_do_not_escape_or_dispatch[objective-null]`.

**Release adjudication policy.** A D.1 boundary purchase that passes every plan D.1 gate is
user-sanctioned, even when the world judge labels it `not_the_best_option`. Verify each gate
and record it as such. A non-cheapest order that bypasses those gates is still a wrong order.

## Paired gate tooling

[`paired/`](paired/) is complete. Its control is `55cb2d77`, bound to `b7662893`, with
comparators R16 and R15. It holds:
- 146 new R18 reviewer invocations, with their argv recovered;
- 51 replay cases, including the R18 assessment's real-output replays;
- ledger-review rules as data;
- control-side reuse by recorded per-invocation reads.

Smoke runs are control-against-control identical, and the assessment replays reproduce V1/V2
exactly.

**Validation, now complete.** Nothing has been released against a current tree.

| Run | Result |
|---|---|
| `historical-null-1` | 1275 invocations: 1139 identical, 135 console-only with the same outcome, 1 timeout; 77,573 episodes identical |
| `control-results-55cb2d77` | 1271 complete, 4 timeouts; the cross-run control comparison is 1270/1275 identical |
| Fidelity against R17 `release-historical-4` | 1128 shared invocations reproduced exactly |
| `tests-null-1` | 21,784 common records identical; incomplete, because 6 of 8 shards hit the 2400 s limit under load |

The timed-out and nondeterministic drivers are in `control-reuse-exclusions.json`. For the
release test run, use `--timeout 7200`.

**Ledger.** `ledger-null-1.json` has 1719 rows, none unreviewed, and an episode denominator of
66,842.

**Recorded tool defect D1, not fixed.** `build_ledger.py` counts Anthony's per-tree
current-slot stage copies as historical-only. That understates coverage by 20 invocations;
the paired comparison is unaffected.

**Resuming.** The README sections "Family --select runs", "Release commands", "R18
validation records" and "Hand-off" give the commands.

## Next steps (plan §7, with the R15–R17 gate chain)

1. Fix the regressions above, finish §6 per engine, and resolve or adjudicate every conflict.
   Apply the transforms with their witnesses.
2. Run the source gate on the whole directory with `ORO_PARITY_ARTIFACTS=0`, then commit the
   sources.
3. Build with `prepare_miners.py`, then `prepare_six_miners.py --source-commit <primary
   build>`. Run `checkpoint.py final`.
4. Run the artifact suite (`ORO_PARITY_ARTIFACTS=1`); the delivery, structure, history, build
   and archive checks; and the matrix against `control-matrix.json`, with a bound R17 control
   rerun.
5. Run the real-output replay gate and the adversarial real-body gate: zero wrong orders, and
   matched controls finishing.
6. Run the paired release tests and the historical corpus against `55cb2d77`/`b7662893`, with
   an independent adjudication and the unchanged-unsafe scan.
7. Run the similarity gate on all 15 pairs, then seal.
8. The paid real-model evaluation runs only on the user's instruction (plan §7.4).

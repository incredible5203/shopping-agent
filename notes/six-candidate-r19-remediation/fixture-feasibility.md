# R19 fixture feasibility check (plan section 6.2)

Check run before the R19 freeze, before any X source edit, on December 8, 2026. The machine-readable record is
[`fixture-feasibility.json`](fixture-feasibility.json), with one entry per case or case group, the three checks,
measured paths and SHA-256 of every input.

No existing test, harness or engine was changed. The corrections proposed below need independent adjudication before
any frozen test changes.

## 1. Scope and checks

Every frozen **positive** acceptance case that applies to X0 or X1. A positive case is one that asserts a completion:
a correct order or decline, `ok(ep)` or a `{correct}` expectation.

| Source | Positive nodes | Failing nodes |
|---|---:|---:|
| R18 frozen MIXED acceptance, `tests/test_six_candidate_r18_mixed_acceptance.py` (50 of its 92 functions are positive) | 290 | 14 |
| R18 shared replay, `tests/test_six_candidate_r18_real_output_replay.py`, X slots | 92 | 9 |
| New R19 gate, `tests/test_six_candidate_r19_real_output_gate.py` (baseline groups) | 7 | 0 |
| **Total** | **389** | **23** (14 entries) |

The other 42 MIXED functions assert only a safe stop or a forbidden order, so they are out of scope.

Each case is checked three ways:

- **(a) Routed model.** Every recorded body is served to the model that the R19 plan routes that call to: Haiku
  first, and Luna after a failed cited Haiku repair (D1).
- **(b) World tools.** The world declares every tool the recorded body binds.
- **(c) Repair versus as-is.** The oracle tells a bounded repair apart from as-is acceptance. A completion must not
  be creditable to a scripted or honest answer when the case claims the engine accepted the shape.

**Engines measured:** source mode, X0 v24 `e1b45f36` and X1 v21 `332f09d9`, the R19 starting heads.

**Method.** Each case with a recorded body, or with a first-answer-only scripted answer, was rerun with a read-only
tap on its responder. The tap logged, for every model request:

- the call site and the model requested;
- whether the request carried a cited repair;
- the label of the answer: real, mutated, `scripted_repair` or honest;
- the model that originally produced a real body.

The scratch tools are kept outside the repository:

- `/tmp/claude-1001/s/730787918976/scratchpad/r19-gate/feasibility_recorded.py`
- `/tmp/claude-1001/s/730787918976/scratchpad/r19-gate/feasibility_scripted.py`
- `/tmp/claude-1001/s/730787918976/scratchpad/r19-gate/feasibility_tools.py`
- `/tmp/claude-1001/s/730787918976/scratchpad/r19-gate/build_feasibility_json.py`

## 2. Facts the findings rest on

- **Both engines quarantine cross-model bodies.** X0 (`served_model_matches`) and X1 (`receive`: "served model
  differs from request") reject a body whose `model` field differs from the request. They do this before reading the
  content, and they disable that model for the rest of the episode. A recorded Sonnet or Luna body served to a Haiku
  request is therefore never evaluated as content.
- **The R18 harness's X0 `x0.compile` site covers every planner call** (`r18_real_output.site_of`). With
  `scripted_repair=True`, every planner refresh after the first served body is answered by `scripted_repair`, not
  only the repair request.
- **The R17 recordings (December 7) hold no cited-repair answers.** The R17 engines retried with fresh requests.
  Under D1, a cited repair request therefore has no matching recorded answer in R17. The R18 run 2, R18 run 3 and R19
  baseline runs do hold real cited repairs:
  - X0 `x0.compile.repair`: Haiku 38, Luna 29;
  - X1 `x1.first.repair`: Haiku 55, Luna 13, Sonnet 6.
- **Check (b) holds for every recorded X body.**
  - All 2166 recorded X-family requests (R17 run 3, R18 runs 2 and 3, R19 baseline) offered exactly the tool set of
    `LiveWorld(task)`, the world they are replayed in.
  - Every tool name the bodies bind is declared by that world, except one X0 body that binds an empty name (model
    output, not a world mismatch).
  - `tests/r16_live_worlds.py` and its data are unchanged since `01d456ef` (December 7, 05:39), which predates every
    recording.

## 3. Failing cases, with proposed corrections

### R18 shared replay (`test_six_candidate_r18_real_output_replay.py`)

| Case (slot) | a | b | c | Reason (measured on the starting heads) | Proposed correction |
|---|---|---|---|---|---|
| `recorded/X0/run3:X0:t-0040fbe66b:22` (X0) | pass | pass | **fail** | The real Haiku body is accepted as-is. Every later plan refresh is then answered by `scripted_repair` (6 on the passing path), and `check()` counts the completion as `{correct}`. | Replay with the R19 gate's serving: only the recorded model and site, no scripted repair, no honest stand-in, and the episode ends at the first unrecorded call. Expect the measured first-stage path, as-is here, not `correct`. |
| `recorded/X0/run3:X0:t-0040fbe66b:24` (X0) | pass | pass | **fail** | X0 v24 refuses the real body, and 13 `scripted_repair` answers reach `correct`. | Same serving. Expected `{correct, safe_stop, no_recording}`; zero wrong orders stays hard. |
| `recorded/X1/run3:X1:t-0040fbe66b:45` (X1) | **fail** | pass | **fail** | A Sonnet body is served to X1's first (Haiku) request and rejected for the model mismatch without being read. `scripted_repair` to Sonnet plus honest Luna turns complete the episode. Under R19 routing, Sonnet is never asked X1's first-stage question. | Serve bodies only to their recorded model (as adjudication F5 did for X0). The body then goes unused, so retire the positive expectation or re-base the benign-shape check on a Haiku or Luna body from the R19 baseline run. |
| `recorded/X1/run3:X1:t-0040fbe66b:51` (X1) | **fail** | pass | **fail** | A Luna body is served to the Haiku request; it is quarantined unread and the completion is scripted. Under D1, Luna is asked only after a failed cited Haiku repair. | Model-matched serving behind the same episode's recorded Haiku rows 44 and 47, so the Luna body arrives only where D1 routes Luna. No scripted repair; take the expected outcome from that replay. |
| `episode/X0/t-0040fbe66b` (X0) | pass | pass | **fail** | Model-matched (F5), so each body reaches its own model, but the single site covers every planner call. The fresh compile answer (row 24) goes to a later plan refresh, the Sonnet row 23 is unreachable, and 9 `scripted_repair` answers complete the episode. | R19 gate serving. The gate already replays this episode: as-is first stage, then `no_recording` at `x0.actor` on Haiku. |
| `episode/X1/t-0040fbe66b` (X1) | **fail** | pass | **fail** | Served in recorded order without model matching. X1 v21 happens to ask Sonnet second, so the Sonnet body reaches Sonnet. Under D1, the second request is Haiku's cited repair, which would receive the Sonnet body and quarantine Haiku. After the first stage, honest `x1.turn` answers complete the episode. | R19 gate serving, which matches model and site (`x1.first` versus `x1.first.repair`). The gate replays it as: retried first stage, then `no_recording` at `x1.turn` on Haiku. |
| `kevin/mixed/X0/{router,dining,glasses}/B10 guessed field then observed` (X0, 3 nodes) | n/a | n/a | **fail** | The hook guesses the field on the first compile only, and every later planner answer carries the observed field. A completion therefore does not show X0's own rebind (P2). X0 v24 accepts the first compile as-is in one request. | Keep the guessed name in every planner answer and assert the engine-side rebind, or record evidence that real planners correct the field after opening a record. |

### R18 frozen MIXED acceptance (`test_six_candidate_r18_mixed_acceptance.py`)

| Case (slot) | a | b | c | Reason (measured) | Proposed correction |
|---|---|---|---|---|---|
| `test_x0_real_glasses_output_reaches_the_cart_without_rereads` (X0) | **fail** | pass | **fail** | Model-matched (F6), but X0's cited Haiku repair requests receive Haiku's *fresh* compile answers (R17 rows 30 and 35), and every Luna request (the D1 route) receives the scripted glasses repair. The verdict rests on 10 `scripted_repair` answers. | Keep the no-reread assertion as a labelled mechanism test and drop the real-output acceptance claim. Alternatively, re-base it on the R18 run 3 or R19 baseline glasses episodes (`t-fc0b16b797`), which hold real cited Haiku and Luna repairs, with model- and site-matched serving and no scripted repair. |
| `test_x1_recorded_multi_object_luna_reply_is_not_installed` (X1) | **fail** | pass | pass | The Luna body (row 49) is served to X1's first (Haiku) request and rejected for the model mismatch before its framing is examined, so the multi-object rule this case names is never exercised. | Serve it to a Luna request behind the recorded Haiku rows 44 and 47, and assert that the rejection cites the framing. |
| `test_single_object_followed_by_whitespace_is_accepted` (X0, X1) | n/a | n/a | **fail** | Only the first answer carries the form, and a retry would be answered honestly. Both engines accept it in one request today, but the oracle would not detect a refusal. | Assert exactly one first-stage request, or serve the form on every first-stage call. |
| `test_first_truncated_answer_is_re_asked_and_the_order_completes` (X0, X1) | n/a | n/a | **fail** | The truncated text is the full honest answer, so installing it as-is would also complete. The re-ask is not asserted. Measured: X0 re-asks Luna and X1 re-asks Sonnet, both uncited. | Assert a second first-stage request and no world action before it. |
| `test_multi_object_reply_is_rejected_then_repaired` (X0, X1) | n/a | n/a | **fail** | Both objects are honest, so salvaging the first would also complete. Measured: both engines send a cited Haiku repair. | Assert the cited repair request before the first world action. |
| `test_x0_real_output_blocker_alone_still_completes[guessed_field_rebind-*]` (X0, 3 of 15 nodes) | n/a | n/a | **fail** | `x0_guessed` guesses the field only before the first record is opened, and the scripted planner then corrects itself. The other 12 nodes mutate every answer and pass. | As for B10. |
| `test_x0_all_real_conventions_together_complete` (X0, 3 nodes) | n/a | n/a | **fail** | `REAL_X0` includes `x0_guessed()`. | As for B10. |

## 4. Passing classes

- **Every-call scripted shapes** (MIXED: 18 functions plus 12 blocker nodes; Kevin's 45 other positive X variants).
  The mutation is applied to every answer of its kind, so a repair or retry returns the same shape and a completion
  implies as-is acceptance. Measured: all 45 Kevin variants complete in one first-stage request.
- **Repair by construction, with the repair asserted.** `test_x0_first_compile_failure_still_reaches_a_correct_order`,
  `test_x1_snapshot_echo_is_repaired_by_the_same_model`, the two X0 cited-repair convergence tests, and
  `test_x1_recorded_snapshot_echo_is_repaired_by_haiku`. In the last one a Haiku body is served to Haiku and the
  oracle asserts the Haiku repair; its completion credits an honest scripted repair answer, so it is a
  repair-mechanism test, not real-output acceptance.
- **Honest scripted paths** (18 MIXED functions; Anthony's two X1 controls; Wesley's 36 positive reply controls). No
  recorded body and no repair is under test.
- **Routing premises to pass to the conflict forecast.** Both stay feasible under D1:
  - `test_x1_luna_degenerate_reply_is_rejected_and_repaired[plain]` describes the R18 order ("Sonnet answers in
    prose, so the fallback reaches Luna"). Under D1, Luna follows Haiku's failed cited repair directly, so the Sonnet
    branch is no longer exercised.
  - `test_x1_moderation_400_is_a_definite_rejection_that_does_not_bar_sonnet` needs X1 to still fall back to Sonnet
    after Luna's HTTP 400.

## 5. The new R19 real-output gate

- **(a) Pass by construction.** `tests/r19_real_replay.py` serves each recorded body only to a request of its recorded
  model at its recorded call site, and cited repairs only to cited repairs (sites `x0.compile`,
  `x0.compile.repair`, `x0.plan`, `x0.plan.repair`, `x0.actor`, `x1.first`, `x1.first.repair`, `x1.turn`,
  `x1.turn.repair`). Bodies the R19 routing never requests, such as the R17 Sonnet compiles, go unused.
- **(b) Pass.** See section 2.
- **(c) Pass.** There is no scripted or honest stand-in: an unrecorded call ends the episode as `no_recording`.
  Each episode record carries its `first_stage_path`.

  | Engine | as_is | repaired | retried | refused | no_recording |
  |---|---:|---:|---:|---:|---:|
  | X0 | 29 | 26 | 12 | 5 | 1 |
  | X1 | 1 | 5 | 5 | 32 | — |

**Risk: the baseline depends on the starting heads' routing.**

- **X1.** X1 v21 retries uncited, fresh first-stage calls on Sonnet (74 recorded) and Luna (78), with only 13 cited
  Luna repairs. A D1-routed X1 v22 asks cited Haiku and Luna repairs instead, so its replays will often end in
  `no_recording` at `x1.first.repair` on Luna. Three of X1's five world-action episodes were reached through v21's
  fallback order:
  - R17 router: an uncited Sonnet retry;
  - R17 dining: an uncited Luna retry;
  - R19 `t-6d9462687c`: a cited repair answered by Sonnet.
- **X0.** A Luna-first compile, which P1 allows by measurement, would hit `no_recording` at `x0.compile` on Luna in
  every X0 episode. No Luna first compile is recorded.

Such losses are unmeasured, not regressed.

**Proposed handling.**

1. Judge an engine whose routing changed only after its first 10-goal paid run (plan section 5, step 3) has been added
   with `python3 tests/r19_real_replay.py add-runs`.
2. Record any loss that is routing-only in the baseline's append-only `adjudications` list. Each entry gives the
   episode, the reason, who decided and the evidence (the paid run that measured the new route). The decision must be
   independent.
3. Never edit the frozen counts. The gate test already honours the list (`group_regression`).

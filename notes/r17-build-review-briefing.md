# Briefing for the reviews of the R17 build

For: the Kevin, Wesley and Anthony review sessions. Prepared December 7, 2026,
under the user's
[December 7 workflow decision](submission-review-workflow.md#december-7-2026-paid-real-model-evaluation-joins-the-cycle).
This briefing gives every reviewer the same known facts. It is not a review
and does not replace an independent assessment.

## Review target and what follows

Review the six-file R17 set that Anthony freezes after his post-build gates.
The current inputs are the implementation commit `1f6c733f`, the primary build
`86830260` and the six-file build `b393eeb4`:

| Slot | Artifact | Identity | SHA-256 |
|---|---|---|---|
| S0 | `miners/01_single_precision/agent.py` | `single_precision.verification_fsm.v22` | `bc5cd1de…5c3682` |
| S1 | `miners/01_single_precision/agent_v1.py` | `single_precision.obligation_graph.v20` | `ea298fa0…f1dd0b` |
| M0 | `miners/02_multi_optimizer/agent.py` | `multi_optimizer.constraint_table.v21` | `b5690509…6e7907` |
| M1 | `miners/02_multi_optimizer/agent_v1.py` | `multi_optimizer.basket_frontier.v19` | `fc2ea743…8a8732` |
| X0 | `miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v21` | `5537960f…6f4c9b` |
| X1 | `miners/03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v19` | `9ef022ce…fc04ee` |

If the frozen bytes differ from these, say whether each item below still
applies.

After the three reviews, the user confirms one comprehensive plan. It joins
the review findings, the search and final-decision work in the
[Claims follow-on plan](six-candidate-claims-follow-on-plan.md) (A.4 and D),
and the defects below. Anthony builds that plan, and a paid real-model
evaluation of the built bytes precedes any submission.

## Live events on December 7

- **hot1:** an empty file was uploaded by mistake. It was rejected, no version
  was created, and the cooldown runs until 2026-12-08 09:28 UTC.
  [record](submissions/hot1-empty-upload-2026-12-07/README.md)
- **hot2:** the R17 M0 bytes were submitted as version `06b16db3`.
  - Qualifying score: 0.0.
  - All 60 episodes ended with zero steps after exactly two inference calls
    per task. This is the same signature as v19.
  - Cooldown until 2026-12-08 10:13 UTC.
  - [record](submissions/r17-m0-hot2-2026-12-07/README.md)
- No other submission was made. The user decided there would be no submission
  on December 7.

## Confirmed defects from paid real-model evaluation

[Full record](submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md).

The user authorized the run. The exact artifacts ran on three public
qualifying goals in the R16 live world, with approved OpenRouter models and the
public proxy's request transforms:

- `t-0040fbe66b`: router
- `t-20fcb00ff0`: dining set
- `t-fc0b16b797`: glasses

All responses were HTTP 200 JSON. **The engines reject the real output in their
own first stage.** 17 of 18 episodes ended before any world action. Only X0 on
the glasses goal passed, and it then searched and opened products until the
test's call cap.

| Slot | First stage | Confirmed cause and source location |
|---|---|---|
| S0 | 0/3 | Haiku and Sonnet fill unused `paths` slots with `[]`. `compile_checked` rejects any empty path list in the tool-binding check (`invalid_tool_paths`), on the first tool. |
| S1 | 0/3 | Objective criterion `"order": 1` is rejected: `order` must be a list (`typed_extraction_unresolved: objective.criteria`, then `request_incomplete`). All 5 Sonnet repairs hit `finish=length` at the 2500-token cap. |
| M0 | 0/3 | Haiku lists interpretive notes as `unresolved`, so `complete:false`. Luna labels checkout as `procedure` instead of `purchase`, omits `cart_add` and puts placeholders in `args` ("purchase contract unresolved"). Other goals fail the money-interval and literal-unit checks. There is no validator-guided repair; M0 just moves to the next model. |
| M1 | 0/3 | `quantity` arrives as `{"value":1,"unit":"unit"}` ("unbound item/quantity"). Luna fails with "invalid required procedure", the money-interval check and "fixed procedure text not requested". No repair. |
| X0 | 1/3 | Procedure `steps` arrives as text, but an integer step cost is required. `contains` is allowed only on `@title`. All 3 Sonnet repairs hit `finish=length` at 2500. |
| X1 | 0/3 | Protocol shape checks fail, for example "goals must be an object" and "profile must contain objects". Two Luna turns hit `finish=length` at 3500, which leaves undecodable JSON. The engine then reports "no approved non-thinking inference path". |

Common patterns:

1. Output caps are too small for compile and repair calls.
2. Typed validators reject benign variants in real output.
3. Repair is missing or does not converge.

The scripted responders in the offline harness never produce these variants,
so the R16/R17 acceptance suites and the post-build gates cannot detect them.

Two further facts come from the
[R17 reserve-defect request](r17-reserve-defect-verification-request.md),
resolved in `37c1f1cb`:

- Items 3 (M1 reply-error exit) and 4(b) (M0 finishing rereads) were confirmed
  and repaired in R17.
- Items 1, 2 and 4(a) lose no proven purchase on their own and moved to
  follow-on D.1.

## Reproduce for free

Recorded real responses replay without any paid call. Use a scratch copy and
leave the recorded evidence unchanged.

```bash
cd /work/_tensor/oro/private/oro
R=notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro
W=$(mktemp -d); cp -r $R/run1 $R/run2 $R/run3 "$W"/
git show 86830260:miners/01_single_precision/agent.py   > "$W"/run1/S0-86830260.py
git show 86830260:miners/02_multi_optimizer/agent.py    > "$W"/run1/M0-86830260.py
git show b393eeb4:miners/01_single_precision/agent_v1.py > "$W"/run3/S1-b393eeb4.py
git show b393eeb4:miners/02_multi_optimizer/agent_v1.py  > "$W"/run3/M1-b393eeb4.py
git show 86830260:miners/03_mixed_adaptive/agent.py     > "$W"/run3/X0-86830260.py
git show b393eeb4:miners/03_mixed_adaptive/agent_v1.py   > "$W"/run3/X1-b393eeb4.py
python3 -I $R/replay_trace.py "$W"/run1            # S0/M0: validator trace
python3 -I $R/replay_exceptions.py "$W"/run3 S1 M1 # or X0 X1
```

For run2, stage `S0-86830260.py` and `M0-86830260.py` in the same way. The
replay uses `tests/r16_live_worlds.py` and `/tmp/oro-private-test-deps`.

## What each review is asked to do

- **Do not re-report the defects above as new findings.** Cite them, and add
  only new scope, a counterexample or a disagreement with the stated cause.
- **Follow the real-model path inside your focus.** Kevin covers output, roles
  and adversarial behavior. Wesley covers source, replies and preservation of
  each native specialty. Anthony covers end-to-end behavior, resources and
  build fidelity. Within that focus, check what happens to real model output in
  compile, repair, procedure messages and decisions, not only to scripted
  output. The recorded responses in `run1`-`run3/calls.jsonl` are real-output
  fixtures you can feed through replay.
- **Assess the proposed remediation** in the record. Each normalization must
  accept only benign variants and keep hard requirements, units, procedures
  and consent strict. Point out any proposal that would weaken safety.
- **Note interactions** with the Claims follow-on plan, so the user can merge
  everything into one plan: the finishing purchase (D.1), code-built
  order-time procedures (D.2), finish-only word containment (D.3) and query
  authoring (A.4).

## Boundaries

- Any new paid model call needs the user's authorization. API keys are never
  printed, committed or placed in review files.
- Keep earlier reviews, probes, raw outputs and this evidence unchanged. Write
  new material in new files.
- Treat findings as claims for independent confirmation, rejection or
  qualification, as the workflow requires.

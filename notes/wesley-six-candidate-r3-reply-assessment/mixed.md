# Mixed candidates: assessment of Wesley's round-three feedback reply

Status: reply assessed; the existing candidates and original assessment remain
unchanged. This note records an attribution correction to our own assessment
separately from Wesley's accepted factual errata.

The reply is
[wesley-six-candidate-r3-feedback-reply.md](../wesley-six-candidate-r3-feedback-reply.md)
at `ee82453eb4b86c36dcb7b139f75b8849d912195e`. Its new evidence is
[r9_mixed_checks.py](../review-evidence/wesley-probes/round9-30333ee/r9_mixed_checks.py).
The assessed checkpoint was `30333ee`; the candidates still match delivery
`e139b4b` / source input `d017022`:

| Target pair | Identity | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| X0 source and generated primary | `mixed_adaptive.orchestrator.v5` | 401810 | `31e9d96795668b6c50624762eea9cdc36d2b6bfd96e97a296b56da9a60fb74ec` |
| X1 source and generated alternative | `mixed_adaptive.transaction_workflow.v3` | 125807 | `551767a666568080294b075e87044500d8d6786c0b285b129b575aa2a2d5c59c` |

## Replay

The new script was read before execution. It invokes only scripted current
mixed controllers through the existing round-eight harness: four optional
property cases, six proposal-approval cases and two negative-clause cases.
It neither calls the providers nor loads an archived winner implementation.

The unchanged script returned zero across those 12 controller scenarios.
[The replayed stdout](mixed/r9_mixed_checks.replay.out) is byte-identical to
[Wesley's saved stdout](../review-evidence/wesley-probes/round9-30333ee/r9_mixed_checks.out):
2485 bytes, SHA-256
`d0cf3e8d3d9346721a635e34d38279a8577ef7195ffdedff289da62e46d0de12`.
Stderr is empty. [replay.json](mixed/replay.json) binds the script, saved/replayed
output, reply, original review/assessment, helper modules and all four current
source/artifact files. All 13 monitored original files are unchanged.
The runner is [replay.py](mixed/replay.py). No broad earlier replay, build,
source/test/policy edit, live call, submission or commit was performed.

## Decisions

| Reply item | Decision and evidence |
| --- | --- |
| **X0-A2 wrong budget-reminder cause** | **Accepted.** The reply correctly identifies the residual as `Any bulb is fine`. Round nine reproduces the same three-message stop with or without the reminder, while `No preference. Keep it within my budget.` and plain `No preference.` both buy L01 using two messages. The existing budget gate should remain; the repair concerns a scoped optional-property answer. The earlier assessment's captured state separately establishes that the reminder itself was accounted for. |
| **R8-X5 amount/unit denominator correction** | **Accepted.** A reply about 30 credits is not matching monetary consent for 2400 US cents. The new matched `Yes, 2400 US cents is fine.` still fails in both controllers, as does `Perfect, please buy it.`, while literal `Yes.` buys L02 in both. Therefore the real completion defect survives the corrected denominator. This is scripted wording coverage evidence, not a live failure rate. |
| **X1-A2 wrong entailment explanation** | **Accepted with evidence scope stated precisely.** The new script explicitly prints both proposed targets, `test:bulb` and `test:nohalogen`; the comma case stops and the full-stop case buys L02. The new stdout itself prints proposals rather than the committed internal state. Both committed rules were independently captured in the [earlier scoped controls](../wesley-six-candidate-r3-assessment/mixed/scope-controls.json), so the reply's committed-union explanation is supported by the combined evidence. The fix must account for both validated clauses; it must not infer a general LED/halogen or steel/plastic ontology. |
| **Objection to our attributed “X0 is the objectively superior candidate” claim** | **Accepted; our attribution was incorrect.** Wesley's [original review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r3.md), summary and section 6, recommends keeping X0 because no wrong-purchase path was found in the reviewed scenarios and calls X1 a sound alternative. It does not claim an objective or measured ranking. Our [earlier assessment row](../wesley-six-candidate-r3-assessment/mixed.md) strengthened his recommendation into a claim he did not make. The caution that scripted evidence does not establish a universal ranking remains valid, but it was not a rebuttal of his actual statement. Preserve that assessment as history and use this separate erratum in future summaries/feedback. |

The accepted remedy qualifications still apply: source spans establish
provenance rather than the truth of a semantic label; a generic later Yes
cannot withdraw another condition; optional-property no-preference cannot
establish mandatory consent or remove an initial rule; and combination must
respect exact proposals, actual procedure phases and question reserves.

The proposed reviewer-held-out corpus is a useful evaluation step if it remains
unseen until the next implementation is frozen. The recorded TF6 request at
459 PHP and below/equal/above operator controls should remain acceptance
requirements for all six candidates. These are future verification proposals,
not evidence that the planned repairs are implemented or pass. The reply's
multi short-name referent discussion is outside this mixed-only check.

# fork_4 v50 implementation and physical verification

December 19, 2026 · [Confirmed plan](../../update-plan-agent-v50-2026-12-19.md) · [Reproduction](replay.md) · [Manifest](out/verified.json) · [First public comparison](out/gate.json)

[Source](../../agent.py) at `b65f9e25d7965017724949b33f0f03acd048494a` and [distribution](../../dist/agent.py) reproduce F selected at `29fd562d62d00decb99bd7e307f821b35d6dbc3d` from [v49](../../agent_v49.py), frozen at `e578363fcac724174c429219dd5b415bebfa7092`. Both files measure 899,375 bytes and have SHA-256 `dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10`. This uses 33 additional bytes and leaves 624 below the strict ceiling. The verification checks all 45 earlier frozen versions, records and public gates against the plan commit.

## Change and scope

The [only changed method](out/controls-source.json) is [CartGate.send_allowed](../../agent.py#L10304). For an occupied basket, US-cent request, permission question and no recorded charge, the existing tightly framed check now recognizes a positive padded integer, a positive decimal with a zero-padded or omitted integer part and an instruction to add a delivery, shipping or service surcharge. A fractional value below one requires a nonzero digit. The existing handling, integer tax and charge-in-cents branches remain. The prefix, terminal question and sentence boundary are unchanged.

[Runtime.act](../../agent.py#L2207) evaluates the predicate before an outgoing message, contact consumption and scope capture. [HrCore.check_duties](../../agent.py#L17989) also calls the predicate. The guard conveys no authority to edit the cart or approve an order. Search, ranking, model prompts, receipt interpretation, payment and refusal logic retain their prior implementations. Roll back to the exact v49 bytes on any unexplained difference in a supported quote, valid purchase, consent, notice, refusal, cost or timing check.

## Results per file

- [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and eleven controls. [Twenty-one planning programs](out/panels-source.json) emit 37 records per path. Each is compared with its v50 planning record. Fourteen additional comparisons, [570 held-cart controls](out/fresh-source.json) and both physical implementations of the surrounding historical panels are checked.
- The [ordinary reader](out/integrated-source.json) preserves 331 correct purchases, 88 justified refusals, 115 missed purchases and six unfinished among 540 tasks, plus 163 rejected-group repeats. [Direct hydration](out/history-source.json) preserves 329 purchases, 88 justified refusals, 117 missed purchases and six unfinished, plus 38 repeats. The tasks overlap. [Saved requests](out/receipts-source.json) exactly match 65 of 74 episodes and 1,146 of 1,254 requests. Nine episodes stop at their first request mismatch. No improvement on historical outcomes is established.
- The [third repeated group run](out/repeat-group-3.json), [six challenge runs of 153 per file](out/repeat-checks.json) and [50 independent repetitions per reference and physical file](out/isolated-request.json) check prior variance. Two [resource runs](out/timing.json) per path preserve result digests. Wall-clock time varies under shared load.

## New independent panel

The [v49 control](out/independent50-base.json), [source](out/independent50-source.json) and [distribution](out/independent50-distribution.json) run 1,530 probes each. Trays of twelve tiles, compatible rails and edging by the quarter metre use distinct prices and quantities. Vary one to three lines, single calls, translated tools, partial and full batches and rejected groups. Compare actual arguments, prefix, held lines, messages, evidence, checkout and outcome.

| Observed change from v49 on each v50 path | Count |
| --- | ---: |
| Previously credited purchase withheld before an unsupported question | 210 |
| Previously unfinished, now stopped before sending | 105 |
| Identical | 1,215 |

Seven expressions account for 45 stops each. They include four fractional rates and three named surcharges. The uppercase padded integer control was already stopped by v49 and contributes zero new stops. The earlier [planning test](../v50-plan/out/extension-F.json) separately detected a padded integer. No affected case spent a new contact or submitted a payment. All 315 changed cases finish open in the controlled probe, with no justified-refusal credit. This debit and the ordinary score must be kept separate.

An affirmative reply accompanied by a nested negative still leads to payment in 45 deliberately contradictory probes. A coherent wrapper and an unrelated product label each retain 15 valid orders. Changes in prose-only pack size, step metadata, replay provenance and charge components still need investigation.

**Hold release.** The first public comparison passed against 474 peers. Archive only after the second public gate on committed bytes. No paid run, sealed practice, registration or submission.

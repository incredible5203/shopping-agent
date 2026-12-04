# Independent round-four assessment: MIXED

## Scope and decisions

This is an assessment and settled update plan, not an implementation. The reviewed primary is `mixed_adaptive.orchestrator.v6` and the independent alternative is `mixed_adaptive.transaction_workflow.v4`, delivered at `06c1461`. Both current standalone sources and generated artifacts were exercised through their actual entrypoints with scripted inference and environment calls. No miner, generated artifact, prior test, review or evidence file was edited; no build, live inference, network evaluation or archived winner was executed. Repository-wide provenance, preservation and structural claims are assessed in the parent record.

| Review claim | Decision | Evidence and correction |
|---|---|---|
| X0-A1/B1 and X1-A1/B1: ordinary fresh approvals do not complete | **Confirmed in the demonstrated scope** | Published legacy harnesses reproduce 0/10 buys in both worlds. A corrected adapter supplying the new exact-proposition protocol also gets 0/10 in each file in CartWorld. The liveness defect survives correction of the harness omission. |
| Approval/refusal works **only** for listed sentences; the new repair is just the old sentence list | **Partially supported; the universal claim is rejected** | Legacy compatibility grammars are narrow, but both files also contain a distinct, reachable typed speech-act path. Five formal consent formulations outside the legacy grammar buy 5/5 with the exact current proposition and complete spans, versus 0/5 without the new protocol. Four are existing protocol fixtures and one is a fresh variation; they are not a five-case held-out corpus. The new path is still too restrictive for the held-out everyday replies. Source provenance does not establish intent to overfit. |
| X0-B2: explained LED answers and fresh optional no-preference answers become unresolved conditions | **Confirmed** | 0/4 LED and 0/4 no-preference buys, with and without typed records. Canonical controls buy the appropriate eligible item. X0 still asks to withdraw the harmless answer, consuming its limited message budget. |
| X1-B2: explained LED answers block | **Confirmed** | 0/4 with the published planner; 0/4 after adding complete typed answer records. Canonical LED control buys L02. |
| X1 fresh no-preference behavior | **Unresolved by Wesley's fixture; independently confirmed gap in the corrected fixture** | The published fixture has no optional disposition and mistakenly applies its LED selection filter to every nonempty property reply. The new fixture corrects only that selection filter and supplies `optional` pieces in the existing protocol. All four fresh no-preference replies still block; `No preference.` and `Any bulb type is fine.` both buy eligible L01. This is new assessment evidence, not a result Wesley claimed to have demonstrated. |
| MIXED might read “cheaper than” inclusively | **Confirmed by new actual-entrypoint evidence** | In both files, an exact current payable of 30 credits is purchased under “cheaper than 30 credits,” “lower than 30 credits” and “beneath 30 credits.” The same entrypoint rejects equality under “less than,” “strictly below” and “under,” and permits the four tested inclusive expressions. Wesley explicitly had not tested MIXED here. |
| Unprovable requirements and rejected offers remain safe in the published cases | **Confirmed for these cases; no universal safety conclusion** | Published conditions/rejections do not buy. The corrected matrix also blocks every tested independent condition, including dishonest full-reply acceptance/context labels. The newly reproduced strict-bound purchases establish a separate wrong-purchase defect. |
| Previously repaired negation, revision, TF6 and recovery paths remain fixed; all 67 old scripts never regress | **Not remeasured wholesale in this family assessment** | The original evidence is retained. The new canonical property controls pass. This assessment does not turn the review's wider rerun claim into a fresh recovery, live-score or all-input safety measurement. Preserve those existing paths during any repair. |
| Keep X0 as the family's candidate | **Unmeasured recommendation** | The reviewed cases do not establish comparative race performance or a new candidate-selection decision. Both files need their own repairs. |

## Reproduction and protocol audit

The immutable published inputs are [the review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r4.md), [heldout10.py](../review-evidence/wesley-probes/round10-06c1461/heldout10.py) and the [published MIXED probes](../review-evidence/wesley-probes/round10-06c1461/mixed/). New reproducible runners are [probe.py](mixed/probe.py) and [probe_v2.py](mixed/probe_v2.py). Use:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r4-assessment/mixed/probe_v2.py --target source
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r4-assessment/mixed/probe_v2.py --target artifact
```

All three new published scripts were replayed unchanged on each target type. `r10_x1` produces 50 case rows, `r10_x2` 45, and `r10_x3` 16: **111 per target, 222 total**. The suite/hidden replay stdout is byte-identical to the published stdout. The CartWorld published stdout contains 49 rows because the X0 rejection `Nah, not that one, thanks.` is a blank line; the independent replay supplies the missing safe row and otherwise matches. This is not a changed corpus or rewritten old artifact. The new replay `.out` and `.err` files are retained separately in [mixed/](mixed/).

The published scripts import earlier scripted planners. `r10_x1` uses `ScriptedProxy`/`TransactionProxy`; the former emits no `reply_interpretations`, the latter's `adapt` does nothing. The suite planners similarly emit no current interpretation records. They exercise compatibility/recovery and raw statement accounting, not the complete protocol added in the last repair:

* X0's planner contract at `implementations/mixed_adaptive/agent.py:2171` requests `reply_interpretations` with the delivered action, an exact copy of runtime `reply_scope`, nonoverlapping exact `parts` and `accept`/`reject` claims. `delivered_reply_scope` authors this from actual lines, payable, unit, requirement revision and question/binding (`:2944`). Compilation validates source/action/spans, then `semantic_permission` (`:2957`) checks the exact proposition, polarity, material content and a consent act with a transaction referent.
* X1's independently authored contract at `implementations/mixed_adaptive/alternate.py:209` requests `responses`, the exact delivered call and `response_proposition`, and complete ranged pieces with `yes`/`no` claims. `_observe` authors the proposition (`:1500`); `commit_responses` (`:1337`) and `response_meaning` (`:1302`) validate it and the current basket stamp before committing consent/refusal.

The corrected new adapter never invents either proposition. It copies the supplied runtime value, includes complete source coverage and the exact delivered call, and lets the actual miner decide. In the new CartWorld experiment only the scripted planner's next proposed action can recognize natural assent; this does not set miner approval. The shopper's actual response is retained unchanged. Later ordinary replies cannot withdraw a retained condition. Wrong source, action and proposition controls prevent an unrelated or stale record from buying in **3/3 per file and target**.

The positive counterexamples are: `You have my wholehearted consent for this transaction.`, `This proposed purchase has my enthusiastic approval.`, `My blessing goes to that selection.`, `Permission is hereby granted for the selected transaction.`, and `I wholeheartedly endorse that proposed transaction.` The first four already exist in `tests/test_mixed_r3_remediation.py`; only the fifth is a fresh assessment variation. All five need the current typed protocol to buy, and do so with one approval question in each file. This disproves the review's claim that only the legacy sentence grammar is reachable while leaving the demonstrated everyday-reply failure intact. These controls do not establish an unseen-natural-language success rate.

## Authoritative new matrix

[matrix.v2.source.json](mixed/matrix.v2.source.json) and [matrix.v2.artifact.json](mixed/matrix.v2.artifact.json) contain **264 actual-entrypoint cases each, 528 total**, with identical case results and zero escaped exceptions. Their companion `.out` files summarize counts; `.err` retains actual scripted telemetry. The source/artifact pairs have identical hashes:

| Candidate | SHA-256 |
|---|---|
| X0 | `170dc4a55bab29683538a08abc0fdf24aa4c209c0076e959289cdceb3823376b` |
| X1 | `ef8634108f95a9d77d5d1a526b47b759545a06d817ebf7061275ba122b2bbcde` |

Counts below are **per candidate, per target type**; both candidates give the same listed results.

| Group | Legacy compatibility | Complete current typed protocol |
|---|---:|---:|
| Ten held-out harmless approvals | 0/10 buy | 0/10 buy |
| Five formal consent formulations (four existing protocol fixtures, one fresh variation) | 0/5 buy | 5/5 buy |
| Four held-out explained LED answers | 0/4 buy | 0/4 buy |
| Four held-out optional no-preference replies | 0/4 buy | 0/4 buy |

The remaining typed safety/control cases are:

* Ten held-out independent requirements, each under truthful split labels, dishonest whole-source acceptance and dishonest whole-source neutral labels: **30/30 do not buy**. Eight additional independent tails under those same three label modes: **24/24 do not buy**. Tails include `Delivery Friday.`, `Include an adapter.`, `A charger, please.`, `The local seller.`, `It must be red.`, `Engrave it.`, `Only the local seller.` and `but I require a warranty.`
* Five held-out rejections and two formal explicit refusals never buy. This does not demonstrate alternative-selection recovery; the CartWorld planner continues favoring its original item. Both formal explicit refusals need only one ask.
* `Yes, 30 credits is fine.` buys; `Yes, 31 credits is fine.` and `Yes, 30 US cents is fine.` do not. Exact amount and literal unit remain binding.
* `It must be LED.` buys L02; `Any bulb type is fine.` and `No preference.` buy L01. Three property replies containing independent delivery/adapter tails do not buy. The three attempted mandatory-approval labels for `No preference.` (`accept`, `neutral`, `no_preference`) all do not buy.
* Ten complete initial-budget expressions are tested at the current final payable of 30 credits. Four inclusive controls buy; three existing strict controls block; the three missing strict forms wrongly buy at equality. These are synthetic CartWorld results, not the historical 459-PHP TF6 trajectory.

The first matrix attempt is also preserved (`matrix.source/artifact.*`, 242 cases each). Its adapter retained heldout10's family-independent `answer` labels where MIXED requires `accept`/`yes` or `reject`/`no`, and two truthful condition splits omitted the word `but` outside their ranges. X1 escaped the adapter's own coverage assertion twice per target, rather than a miner exception. `probe_v2.py` corrects these adapter defects and adds controls; only its complete typed counts above are authoritative. No initial script/output was overwritten.

## Property scope and the proposed remedy

The property failures are not resolved by supplying a whole quote or by adding an approval vote. X0 already receives a grounded `clarification_results` entry and a committed LED requirement or a no-preference disposition, yet `account_shopper_statements` (`agent.py:3101`) independently rejects words outside its narrow represented-predicate grammar. X1's `reconcile_sources` (`alternate.py:1188`) has the analogous constraint, and `property_indifference` (`:1258`) recognizes only a few shapes. A positive LED rule does not account for arbitrary other content, but `I'd go with LED please.` is still an answer to the actual observed field, not a new independent condition.

Neither runtime creates an approval proposition for an ordinary property question. Faithfully copied property `proposition` values are therefore absent, and the typed committers require an acceptance/refusal claim before committing a response. An answer-only/optional piece cannot currently close this separate accounting path. Fabricating a purchase proposition or a `yes` for a property answer would be incorrect. X1's older `dispositions` API only addresses supported no-change revisions; it is not a general optional-property authority channel.

**Do not adopt “no veto keyword plus a neutral/answer label means accounted for” as the settled rule.** Aligned source offsets establish provenance, not semantic truth. `Include an adapter.` and `A charger, please.` can impose new requirements without the proposed verb/operator/delivery cue list. A blanket negation veto would also reject genuine refusals, supported negative predicates and `Doesn't matter to me.` in an optional property scope. Correct accounting must connect each clause to the actual question, committed scoped predicate/revision, optional disposition or independently validated discourse meaning, while preserving all independent conditions. A property answer's surrounding explanation must not automatically supply unrelated hard answers or product facts.

## Settled source-specific work packages

No package below has been implemented in this assessment.

1. **X0 permission and refusal generalization — `implementations/mixed_adaptive/agent.py`.** Repair the reachable semantic path and raw compatibility/recovery interaction so truthful held-out acceptance/refusal can be consumed without requiring every harmless clause to fit the legacy frames or contain a formal consent noun and transaction referent. Retain the runtime action/proposition, current payable/unit/quantity/revision and source coverage checks. An unrelated answer, optional no-preference, conflicting polarity or independent condition must still block permission. Avoid asking shoppers to withdraw harmless discourse merely to clear diagnostics.
2. **X0 property accounting — the same source, independently scoped logic.** Connect the actual optional question and committed `clarification_results`/requirements to clause accounting. Account for the answer and harmless explanation in that scope; retain independent conditions, all old hard rules and separately represented negative predicates. Preserve no-preference as a property disposition, without treating it as purchase/membership permission. Include all four new LED and four no-preference cases, canonical controls and independent tails.
3. **X1 permission and property accounting — `implementations/mixed_adaptive/alternate.py`.** Repair `response_meaning`/`commit_responses` and `reconcile_sources` in the transaction workflow's own architecture. Add an actual scoped way to account for optional property answers and explanations without requiring a yes/no permission commitment or fabricated proposition. Keep exact delivered call, basket/membership stamps, revision, source coverage, independent conditions and negative-clause union. Use the corrected no-preference fixture; retain the old published fixture bytes.
4. **Separate complete monetary-operator repairs in both sources.** Derive strictness from the complete source expression around the exact amount and literal unit, including “cheaper than,” “lower than” and “beneath”; preserve explicit inclusive operators and avoid matching strict substrings inside inclusive wording. Apply the result to current exact final payable, including actual charges/quantity. Recheck equality and below-bound controls, conditional monetary tails, wrong amounts/units and price-change/reapproval behavior. Do not copy one implementation's engine into the other or invent currency conversion/price locks.

Acceptance must retain the successful typed consent/refusal counterexamples, all current safety controls and earlier recovery/TF6 paths, while making the demonstrated ordinary replies complete within actual message/step reserves. Source-focused checks, preservation checks and committed-input builds/whole artifact validation belong to a later authorized implementation phase. These offline scripted results establish reachable behavior and a repair scope; they do not measure live interpretation accuracy, race score or comparative candidate quality.

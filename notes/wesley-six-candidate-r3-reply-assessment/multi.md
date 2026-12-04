# Same-question short-name clarification: multi optimizer

**Decision: accept Wesley's narrow clarification.** In Q03, the agent's own immediately preceding question can supply the scoped referent for “Tritan” in “Tritan is a plastic” when the asked observed value is “Tritan copolyester”. This does not require a global alias dictionary or material ontology. The existing update plan already permits witnessed scoped aliases; the question and its exact product/field/value binding can be that witness. An additional shopper message is needed only if the actual context remains ambiguous, contradictory or materially incomplete.

This assesses only “Where I differ”, item 1, in [Wesley's reply](../wesley-six-candidate-r3-feedback-reply.md), commit `ee82453`. It does not reopen the rest of the review, change the existing candidates, or implement the proposed repair. The earlier [round-three multi assessment](../wesley-six-candidate-r3-assessment/multi.md) remains an unchanged historical record.

## The actual question supplies useful evidence

Q03 asks about one observed material value of one exact product, compared with the requested criterion. The two sides of the comparison are not two competing observed material referents:

- M0: “For Widget A (a), is its material value Tritan copolyester the same as plastic ? Please answer about this fact alone, rather than the whole shopping request.”
- M1: “For Widget A (ID a), is the observed material value Tritan copolyester equal to plastic ? Answer this comparison alone, not whether the complete order is suitable.”

The immediately following “Yes, Tritan is a plastic” is a direct, consistent answer about that named observed material. The shorter subject can be resolved through this local question rather than assumed to be a universal equivalent of every label beginning with “Tritan”. For the `ne` question, which instead asks whether the observed material is **different from** plastic, the corresponding consistent response is “No, Tritan is a plastic”. A repair must preserve that operator/polarity distinction.

The current defect is visible in both layers. M0 `fact_reply` at [source line 143](../../implementations/multi_optimizer/agent.py:143) requires the complete normalized actual value to occur in the reply; M1 `explained_vote` at [line 134](../../implementations/multi_optimizer/alternate.py:134) has the same full-observed-value requirement. Their subsequent source-accounting fact witnesses also require the full actual literal, at M0 [line 1823](../../implementations/multi_optimizer/agent.py:1823) and M1 [line 1010](../../implementations/multi_optimizer/alternate.py:1010). A correct model vote plus the exact whole reply therefore cannot currently use the question to establish this referent; the reply becomes an unresolved shopper clause.

This is the bounded completion defect already identified as M0-A3/M1-A3. The old plan's requirement for a “witnessed referent” should not be read as demanding external alias evidence or a clarification in every abbreviated answer. Its P3 explicitly permits actual scoped evidence **or** a bounded rephrased atom. The narrow same-question evidence is compatible with that plan.

## Focused entrypoint evidence

The new [controls.py](multi/controls.py) imports the inspected, unchanged round-eight offline harness and runs the actual `run_episode` entrypoint. It executes nine minimal cases per source, 18 executions total; this is not a broad replay. [results.json](multi/results.json) records complete questions, replies, actions, telemetry and input hashes. [stdout.json](multi/stdout.json) records the compact outcomes. There were no hangs or escaped exceptions. [validation.json](multi/validation.json) verifies the seven original inputs against their Git blobs: all unchanged. Six of ten expected-positive runs buy; the four short-name positives reproduce the defect. All eight expected-negative runs block.

| Case, per implementation | Contractually expected behavior | Current M0 / M1 |
|---|---|---|
| Positive plastic request; exact “Yes, Tritan copolyester is a plastic” | Buy `a` | Buy `a`, one question |
| Same question; shortened “Yes, Tritan is a plastic” | Accept the locally resolved atom and buy `a` | No purchase; extra unresolved-clause question |
| Same question; “Yes, it is” | Buy `a` | Buy `a`, one question |
| Not-plastic request; exact “No, Tritan copolyester is a plastic”; exact consistent steel answer | Reject `a`, buy `b` | Buy `b`, two questions |
| Same `ne` world; shortened “No, Tritan is a plastic”; same steel answer | Reject `a`, buy `b` | No purchase; extra unresolved-clause question |
| Deliberately contradictory “No, Tritan is a plastic” to the **eq** question | Do not silently invert the No and buy | No purchase |
| Observed “Tritan coating with steel core”; reply classifies only the coating and explicitly leaves the whole unknown | Do not infer the whole-material answer | No purchase |
| Short factual answer plus “It must arrive by Friday” omitted by the scripted interpreter | Retain the independent delivery condition | No purchase |
| Short factual answer plus “I do not want Tritan” omitted by the scripted interpreter | Retain the independent acceptability restriction | No purchase |

The exact-name negative-selection twin supplies “Yes, steel is not plastic” for `b`, avoiding the separate “steel is a metal” explanation-accounting defect. Thus the shortened `a` reply, rather than that unrelated residual, explains the failure in the short-name negative-selection control. The contradictory case is intentionally adversarial, not presented as a truthful shopper answer. The component case is a truthful expression of uncertainty, not a must-buy positive.

Current source identities remain `multi_optimizer.constraint_table.v5` and `multi_optimizer.basket_frontier.v3`, from `d017022438be9dd40bcf8b6ae7ce965fa1774b50`; artifact delivery is `e139b4bb889d2a2290db93bb754aa7813c0db810`:

| Source and matching artifact | Bytes | SHA-256 |
|---|---:|---|
| M0 `implementations/multi_optimizer/agent.py`; `miners/02_multi_optimizer/agent.py` | 232703 | `4d76ba5024354dadc827b275a930b6ed2550b6f927550f8994962ab6c7c47f88` |
| M1 `implementations/multi_optimizer/alternate.py`; `miners/02_multi_optimizer/agent_v1.py` | 149511 | `92e5692841749d9549b4090a0a543b475982d70fff7ce6a9b45b2d626326aeda` |

The focused run exercised sources only; source/artifact byte equality is a recorded input fact, not a claim that artifacts were rerun in these 18 executions. The hashes of both sources, both artifacts, the original harness, Q03 and Wesley's reply are unchanged before/after. The successful command was `PYTHONDONTWRITEBYTECODE=1 timeout 90 /usr/bin/python3 notes/wesley-six-candidate-r3-reply-assessment/multi/controls.py`. An earlier default-interpreter attempt failed while importing `requests`, before any episode ran; its output is preserved separately in `multi/dependency-failure.*`. No dependency was installed and no network call was made.

## Settled implementation interpretation and controls

For M0, the existing planned source table should bind the proposed shortened noun phrase to the pending fact-question row: exact product/SKU, observed field/value, actual/expected/operator, source action and revision. Credit only the clause that consistently answers that atom; then reconcile the remaining source clauses as separate obligations. For M1, the frontier's answer/revision transaction should carry the same scoped referent evidence through its current question and selection epoch. Neither implementation needs the other's grammar or a shared alias engine.

The same-question witness may avoid an unnecessary clarification when there is one clear referent. It is not a rule that every leading substring is an alias. Opaque product/SKU identifiers, literal units, signed operands and materially distinct value tokens retain their exact semantics; shortening a noun phrase does not authorize truncating them. Required controls for the subsequent repair are:

1. Both `eq` and `ne` short/full/pronoun twins, and `NOT(eq)` with the atomic vote kept separate from formula truth. The same explanation has different Yes/No polarity for different questions.
2. Consistent shortened explanation versus contrary first vote, question, uncertainty or conditional explanation. Do not repair a contradiction by selecting whichever fragment gives a purchase.
3. Multiple candidate referents, component-versus-whole material, shared-prefix values, a reply explicitly naming a different product/field, and a stale question after item/value revision. Resolve only the actual pending question; do not install a cross-product or permanent alias.
4. A factual clause with an additional delivery, budget, color or acceptability restriction. Correct source spans and an empty model condition array cannot make that independent clause disappear. A later generic Yes must not clear it.
5. Short forms not matching a leading substring where a scoped semantic interpretation nevertheless resolves the referent, alongside arbitrary substring/truncated-symbol negatives. This prevents the implementation from turning this clarification into a prefix whitelist.

The focused evidence demonstrates current completion behavior under a scripted interpreter, not deployed model extraction quality or the frequency of ambiguous aliases. It supports accepting this local referent now while retaining bounded clarification for actual uncertainty. Models, non-thinking controls, billing policy, dispatch caps, source size limits, frozen baselines and all original review/probe bytes remain unchanged.

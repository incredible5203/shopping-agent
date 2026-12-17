# Fork 2 v29 follow-up plan after cross-feature testing

December 17, 2026 · [Frozen control](freeze-agent-v28-Codex-2026-12-17.md) · [Earlier decision](update-plan-agent-v29-Codex-2026-12-17.md) · [Protocol](analysis/v29-review/protocol-Codex.md) · [Reproduction and input names](analysis/v29-review/README.md)

**Decision.** Permit one additional implementation candidate alongside the one-action reserve guard. In a recognized customer exchange, a delivered explicit cancellation must stop subsequent cart writes, including those attempted after a later bare assent. Keep this change isolated. Reject the combined edit, substitution and payment package. Defer the read exchange. The working source and distribution remain frozen v28. No new build, paid evaluation, submission or release took place.

## Comparison basis and priorities

The working file, distribution and `agent_v28.py` agree at 893,601 bytes, SHA-256 `47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08`. The v27 control is `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The [20 disposable inputs](analysis/v29-review/sources-Codex.json) preserve these controls. The results below distinguish real archived observations, method-level interventions and full agent loops with simulated stores and model responses.

| Priority | Mechanism and risk | Decision |
|---|---|---|
| 1 | Withdrawal, cart permission and the intended product can diverge. Payment can still succeed on an obsolete basket. | Select only the bounded withdrawal rule and its persistence. Redesign replacement handling before integration. |
| 2 | Mixed clauses and later replies share price, context and approval state. An unchanged quote can still breach a forgotten limit. | Keep payment experiments separate. Unsupported currency, reply attribution and recovery cost remain open. |
| 3 | Multi-product coverage is the strongest measured score opportunity. The same product detail can be redundant in one store and correct a misleading comparison in another. | Preserve direct reads. Test the visibility of already-read facts separately. |
| 4 | Repeated preparation can be eliminated only where dispatch was already impossible. | Retain the earlier one-action reserve guard. Keep review, retry order, choice and contact duties. |

The priorities are unchanged. Safety issues block release. Score work starts with the 33 credited positions out of 72 across 14 archived baskets, then stock recovery and stalled choices. These records do not estimate the frequency of the generated payment and edit failures.

## 1. Cancellation, replacement and approval

### Why a valid old basket can be wrong

1. [Request.request_scope](agent_v28.py#L3185) maps an edit prohibition combined with an approval hold to the same `stop` value as cancellation. The line that should be purchased after a later revision is absent from that state.
2. [Interview.note_reply](agent_v28.py#L8609) observes the delivery envelope, customer text, current question and permission. It can set `cancelled_order`. [refusal_stands](agent_v28.py#L10880) consults it at payment. [Runtime.act](agent_v28.py#L2305) uses `mandate` at the edit boundary. An explicit cancellation can therefore prevent payment while permitting further writes.
3. [cart_calls](agent_v28.py#L11505) can emit a removal followed by an addition. [run_cart](agent_v28.py#L5010) handles them sequentially. A refusal of the first call leaves the prior product in place. Failure of the second can leave a partial cart and trigger recovery. [note_cart](agent_v28.py#L11601) reconciles resulting observations. A failed operation does not prove that the customer wanted a different line.
4. The old approval may still refer to the unchanged basket when a requested replacement never reached the store. [purchase_hold](agent_v28.py#L13728) and [finish](agent_v28.py#L13897) can then accept a perfectly current receipt for the superseded line. No incorrect quote or stale store response is needed. A previously authorized blue cardigan cost 1,500 simulated cents. The requested brown one cost 1,100.

### Supported change and limits

The [bounded experiment](analysis/v29-review/veto-Codex.py) reuses the recognized cancellation signal. It requires a direct cancellation or withdrawal of the order, purchase or checkout in a supported delivered envelope, answering a short order or final-instructions question. It sets `mandate` to `stop` before the next write. Persistence requires both the earlier stop and recorded cancellation. A later property answer or simple yes cannot reopen editing. A payment refusal alone is a different instruction. No new global checkout shortcut is introduced.

| Check | v28 | Cancellation only | With persistence and reserve |
|---|---:|---:|---:|
| Additional 78 paths | 24 | 36 | 42 |
| Independent 86 paths | 40 | 42 | 42 |
| First 36 substitution paths | 28 | 28 | 28 |
| [One proposal in a scripted loop](analysis/v29-review/loops-Codex.json), 48 paths | 12 | 18 | 18 |
| [Repeated proposal in a scripted loop](analysis/v29-review/retry-Codex.json), 48 paths | 24 | 36 | 36 |

The first loop can intercept a proposed cart call to ask a question. No positive purchase completed with that schedule. Retrying supplied the necessary positive control. All 24 previously valid purchases then remained unchanged. In those 48 retry loops the bounded candidate used 288 store actions and 558 simulated model calls versus 384 and 684. No individual row increased either count. These totals describe the scripts only. The same 12 cancellation paths still allowed writes after a natural property question or a price-bearing approval question. The rule cannot yet cover arbitrary dialogue, reauthorization after cancellation or general cart permissions.

**An existing test exposes a conflict.** [The original consent case](checks/v23_consent.py#L62) requires changing the scarf after the customer says “Please cancel the order.” It then requires a decline. The [separate action record](analysis/v29-review/contract-Codex.json) shows that the control and the narrow candidate remove one line and add another, then decline without charging. The generated question contains the total and falls outside the narrow rule. The broad candidate blocks both writes and also declines, failing the intermediate assertion. The independent exclusion control still permits the wanted replacement. Keep the original result visible. Add a dedicated customer-authority test before expanding this scope. Passing the old assertion gives no evidence that post-cancellation edits are permissible.

### Why the wider package is rejected

The [first trial](analysis/v29-review/target-Codex.py) combined optional-schema handling, explicit permission, observed destination, write sequencing and checkout checks. The [revision](analysis/v29-review/revision-Codex.py) retained a known price condition over a replacement, invalidated the old approval, limited mutations to the requested transition and kept a combined edit ban plus approval hold distinguishable from a true cancellation.

| Independent 86-path comparison | Correct | Gained vs v28 | Lost vs v28 |
|---|---:|---:|---:|
| v28 | 40 | 0 | 0 |
| Earlier edit package | 34 | 16 | 22 |
| Payment check alone on the earlier edit mechanism | 58 | 36 | 18 |
| Write check alone on that mechanism | 52 | 20 | 8 |
| First combined target check | 60 | 28 | 8 |
| Revised destination and prior term | 74 | 38 | 4 |
| With amount and reply changes | 82 | 46 | 4 |
| With separate stop provenance | 86 | 46 | 0 |

The wider package also passed the previous 269 early checks, 36 late checks and 128 plus 64 mixed checks. A [further 78 paths](analysis/v29-review/compare-Codex.json) reversed that conclusion. It gained 46 and lost **12 previously valid purchases**. Ten paid for the superseded product at 1,500 instead of 1,100 cents. Two declined the requested replacement. The losses cover six instructions or question contexts across both terminal routes. Other remaining cases include a renewed no-add instruction and text assigned to a caption. Two apparent failures in the original wrong-hue test recovered the intended brown product after blocking an erroneous proposal. The raw expectations and the recovery annotation are both retained. They do not account for any of the twelve losses.

The [regular test report](analysis/v29-review/together-checks-Codex.json) had 48 of 49 current checks pass and stopped before the later gate stages. [Six input combinations](analysis/v29-review/recheck-Codex.json) also failed the consent assertion before a full matrix result. No score was imputed. Even if the intermediate consent expectation were revised, the twelve independent regressions still block adoption.

**Next design, outside selected scope.** Resolve who is speaking and whether the reply supplies literal product text before modifying state. Store the affected owner, requested operation and target facts separately from permission to write or pay. Treat a confirmed revision as invalidating the old target match and approval before any tool call. Use current product evidence and the customer's instruction to validate proposed lines. Reconcile each receipt and any failed or partial operation. A new restriction must invalidate an old mutation permission. An unrelated or rejected model proposal must preserve an explicitly authorized unchanged cart. Require valid substitutions across unfamiliar wording, quoted text, shared terminal tools, multiple owners, changed prices and unsuccessful second writes. Roll back the write and checkout components together if target state is removed.

## 2. Conditions, denials and recovery

The [price study](analysis/v29-review/amounts-results-Codex.md) isolates two causes. A recognized cart-only clause remained in the list required to contain only price conditions. Separately, an empty payment mandate bypassed the denial reader. The same empty state can occur after a customer assigns the next reply to a caption. A broad interpretation lost 46 previously valid paths. Dropping every unrecognized clause lost ten.

The bounded reader first validates the direct order and recognized modifiers. It preserves attribution only through recognized ordinary assents. On 2,783 overlapping paths relative to the prior price package, it gained 94 outcomes with no losses, plus 94 internal-only differences. A separately tested continuation gained eight more. The 118 fresh amount paths moved from 66 to 112 and then 116. Two routes still paid 1,100 US cents with a Canadian-cent limit and no confirmed conversion. On 128 mixed paths, the isolated price variant reached 72 from 48 and the full package reached 128. Neither establishes safe performance on other customer dialogue.

Keep intake, denial, later amount and replacement recognition independently removable. Next test an explicit unknown-currency state through final fees, repricing, waiver and both terminal paths. Require verified units or a verified conversion before dispatch. Preserve all affordable replacements. The earlier intervention could spend five extra searches and seven extra model requests after preventing an overcharge. The new reader preserved its 20 recovery traces. That leaves the original resource question open. No early decline or unconditional restoration of an obsolete term qualifies.

## 3. Product evidence before final selection

The [archive and fixture study](analysis/v29-review/evidence-Codex.md) reproduced 300 model requests and 1,335 actions in 14 basket histories. Every one of the 72 positions had an affordable eligible detail opportunity and an actual eligible read. The four missing positions in the two short baskets were first visible at steps 9 and 13 and read at 14 and 15. Late discovery alone does not explain the shortfall.

In K6, action 63 returned a nested comparison. Recursive absorption populated two full products while the shallower record enumerator returned none. Ranked recovery queued both again. Actions 64 and 65 returned identical detail despite 11 and eight other provisional candidates for the affected owners. The bounded read exchange never fired in that history because the budget used six scoped limits. The broad trial diverged at action 64 after 63 matched actions and 16 model requests. Its continuation is unknown.

An equal-step exchange gained seven of 40 constructed paths, lost three correct purchases and increased a prior charge by 180 on a fourth. The visible input before the read matched across the constructive and negative cases. A direct detail can correct price, stock or color. Preserve the schedule. Next expose the already absorbed comparison facts to the caller in an observation-only trial. Check ranking, row counts, prompts, owner budgets, review, contact reserve and every prior credited line before changing any read. Revert only that observation if it changes a protected outcome.

## 4. Implementation order and rollback

1. Reproduce the [audit](analysis/v29-review/audit-Codex.py) and freeze hashes. Apply the previously accepted one-action guard independently. Then introduce the bounded delivered cancellation and persistence as a single unit. Removing persistence alone reopens edits after a subsequent turn. On regression remove both cancellation changes, retaining the already tested reserve guard. No source was changed in this planning pass.
2. The exact selected temporary input `narrow` is 894,391 bytes with 5,608 available under the strict limit. SHA-256 is `644d5c3a5e9abefc59a42dcdc82c148cba61b820128e5b0870782d425f631f04`. Only `Interview.note_reply` and `Ending.refresh_checkout` differ. The optional layout study saved 5,352 bytes in total, 1,396 beyond the previous study, with 398 simple guard placements. It preserved the original syntax tree and 2,089 compiled units excluding locations. It is unnecessary for the selected scope. The 899,562-byte wider input still fails behaviorally.
3. Require the exact selected results again on any implementation. The [49-group comparison](analysis/v29-review/recheck-Codex.json) covered 4,156 overlapping paths with four gains, no lost or altered success and no measured increases. The [regular gates](analysis/v29-review/narrow-gates-Codex.json) passed 49 current checks, 67 duties, 56 holds, 672 recovery cases with 156 orders, static, transport and local corpus comparison. Five historical suites retain their incomplete baselines. [192 reserve paths](analysis/v29-review/reserve-Codex.json), [112 safety controls](analysis/v29-review/endpoints-Codex.json) and [792 paired basket comparisons](analysis/v29-review/narrow-paired-Codex.json) preserved their outcomes.
4. Both [narrow](analysis/v29-review/narrow-replay-Codex.json) and [wider](analysis/v29-review/together-replay-Codex.json) trials retained the same 288 complete histories out of 296, including 201 prior successes and 68 repeated-attempt wins. Two v25 and six v24 paths matched only through their prior stopping points. No transcript continued after a changed request. The wider trial illustrates why matching the archives cannot override a new safety failure.
5. Reject any new unauthorized action, changed valid receipt, lost approval, lost product, incorrect charge, excess step, contact, cost or unsafe termination. Repeat static, identity, originality, similarity and size checks on the actual built artifact. Keep release blocked until unresolved safety cases are addressed. Only an authorized new comparison can establish paid performance.

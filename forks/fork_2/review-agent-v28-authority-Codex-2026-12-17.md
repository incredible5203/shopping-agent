# Why v28 can send an unauthorized checkout

December 17, 2026 · [Protocol](analysis/v28-authority/protocol-Codex.md) · [Test instructions](analysis/v28-authority/README.md) · [Audited counts and residual cases](analysis/v28-authority/audit-Codex.json)

**The last checkout check ran on every unauthorized payment in the two primary suites.** The state it received was already wrong. In the previous follow-up experiment, 18 of 102 payments had no effective restriction from the original reader. In the other 84 the original restriction was recorded, then lost during dialogue. The two paths converge at an empty mandate, a permissive budget, and no active order duty. A successful authorization and a missing interpretation can therefore look identical at checkout.

These are **simulated charges in a local store**. The 42 and 60 residual paths represent 11 original-request scripts and 15 revision scripts, with repeated basket sizes and endings. The [historical exposure check](analysis/v28-followup/exposure-Codex.json) found no active original restriction from the earlier proposal on 296 recorded tasks. No paid score effect can be inferred.

## Controls and observed outcomes

All links to code use the working v28 line numbers at `1573798d7`. [Source hashes and sizes](analysis/v28-authority/trial-Codex.json) pin the working source, frozen v27 and disposable trials. The 42 and 60 figures belong to the [earlier proposal](update-plan-agent-v28-followup-Codex-2026-12-17.md), `scr`. Working v28 still has 58 and 72. No proposed code was copied into the agent or the distribution.

| Source | Bytes | Initial unauthorized / 352 | Revision unauthorized / 220 | Correct on 124 price paths | Correct on 16 complete interview loops |
|---|---:|---:|---:|---:|---:|
| Working v28 | 899,974 | 58 | 72 | 62 | 7 |
| Earlier proposal, `scr` | 899,987 | 42 | 60 | 62 | 7 |
| Immediate refusal and durable hold, `nf` | 899,999 | 38 | 56 | 62 | 9 |
| Larger combined experiment, `odank` | 903,212 | 12 | 12 | 124 | 9 |

The larger experiment would need to lose 3,213 bytes to fit. Its 78 additional prevented charges on the two primary suites show where the errors arise. It still missed seven complete interview loops. Neither trial meets the release criterion of zero unauthorized payments and prohibited edits.

## What runs before the store receives an order?

```mermaid
flowchart TD
    R[read_request] --> S[request_scope]
    S --> M[mandate]
    R --> P[read_process and order_steps]
    R --> B[read_budget and record_spending]
    Q[ask_next or gate] --> X[send and note_reply]
    X --> M
    X --> B
    P --> D{Order question and active reply duty?}
    X --> D
    D -->|yes| C[reply_holds and checkout_permission]
    X --> V[cancelled_order and refused_baskets]
    M --> E[act checks stop before a cart write]
    A[carry_out] --> H[act classifies purchase]
    F[finish or order_proven] --> H
    H --> U[purchase_hold]
    V --> U
    B --> T[spending_hold on payable_amount]
    T --> U
    M --> U
    C --> O[purchase_duty_hold]
    P --> O
    U -->|no earlier veto| O
    O -->|no remaining duty| Z[environment checkout]
```

The arrows show state dependencies. The [instrumented paths](analysis/v28-authority/flow-Codex.json) record invocation order, each question and answer, restrictions, hold reasons, calls and receipts. The uninstrumented action digests matched on all 572 primary paths per control.

| Control point | State and effect | Observed failure or boundary |
|---|---|---|
| [`read_request`](agent.py#L3290) → [`request_scope`](agent.py#L3319) | Parses items, then limits, then writes `mandate`. Empty permits the order to proceed through the remaining checks. `stop` protects cart writes and payment, `hold` protects payment, `wait` requires a reply. | An unsupported clause can discard an earlier veto or prevent reading the next one. Twelve of the 18 initially unrestricted paths involve clause boundaries. Six involve original amounts. |
| [`read_limits`](agent.py#L2600) → [`read_process`](agent.py#L3105) and [`read_forbidden`](agent.py#L3280) | The brief supplies duties and reserves contacts. The forbidden-step list affects messaging and planning. | A ledger entry saying not to pay does not by itself create an order duty. A failed parse has no automatic fallback in this branch. See the [earlier ledger control](analysis/v28-build/exposure-Codex.py). |
| [`ask_next`](agent.py#L8667) → [`send`](agent.py#L8965) → [`note_reply`](agent.py#L8991) | `ask_next` passes a property label. `send` discards that tuple member at line 8968. The payment reader gets the question text and reply before [`finish_ask`](agent.py#L8568) processes product information. | A color or material answer can release an active payment ban. Understanding the color later does not restore that ban. |
| [`order_question`](agent.py#L11214) + [`order_approval_steps`](agent.py#L11351) | Both must succeed to capture [`approval_context`](agent.py#L11324) in `note_reply`. The context includes the basket, amount, current needs, triggers and fees. | Without a duty, even a recognized payment question misses the conditional [`reply_holds`](agent.py#L11628) branch. A later general question can leave a previous affirmative permission alive. |
| [`refusal_stands`](agent.py#L11313) and [`act`](agent.py#L2433) | Cancellation, excluded terms and refused baskets are checked independently. The edit veto reads `mandate == 'stop'` before writing. | The original stop can disappear on an unrelated answer without populating cancellation or refusal records. Twelve revision paths began at `stop` and made 18 writes before payment. |
| [`spending_hold`](agent.py#L3016) → [`payable_amount`](agent.py#L2929) | Checks total, unit and limits after stock and quote refresh. The same spending helper is also used during search and recovery. | Every one of the 102 paths reached payment with the ordinary 4,000-cent budget and an empty ledger. A correct price comparison cannot enforce a missing lower ceiling. |
| [`ending_action`](agent.py#L14215) → [`purchase_hold`](agent.py#L14282) → [`purchase_duty_hold`](agent.py#L11386) | A purchase must pass refusal, stock, price, assignment, review, measurement, mandate and duty checks. Ambiguous ending arguments and exceptions block dispatch. | On all 102 paths, the observed final hold and duty results were empty. Each store checkout followed a passed check. No grouped checkout was queued on these paths. |

### Why several internal attempts can produce one final action

[Direct model calls](agent.py#L15916), [automatic completion](agent.py#L14456) and [a last attempt with verified items](agent.py#L15154) re-enter `act`. In the [amount probes](analysis/v28-authority/amount-study-Codex.json), 31 corrected direct routes checked three times and 31 automatic routes checked twice. Each ended in one decline with zero checkout calls. Caching a veto across a new price, basket or customer message would risk blocking a valid recovery. The number of internal checks is a separate measure from the number of store actions.

## Causal tests

1. **Force only the last check to refuse.** All 102 charges disappear. All 154 earlier writes remain, including 18 following initial cancellation. In working v28 the eight original prohibited-edit paths remain erroneous even after the last check refuses. A final veto cannot repair an earlier cart change.
2. **Add an approval duty to every empty process list.** On the earlier proposal the initial suite loses 146 legitimate purchases and consumes 12 additional contacts. Local failed inference attempts rise from 24 to 1,824. The revision suite loses 72 correct outcomes. Four unauthorized payments still pass. These losses rule out a universal approval requirement.
3. **Hold the order and amount fixed.** With the same 1,100-cent receipt and an answer allowing less than 1,000 cents, an omitted duty skips the reply check and pays. With the duty present, the reply becomes a veto and the order is declined. The paired 3,500-cent limit permits the purchase in both. [Matched amount evidence](analysis/v28-authority/amount-method-Codex.md)
4. **Change a decision after an approval.** In `laterRev`, “Yes.” answers a payment question. “Please wait until Friday.” then answers “Any final instructions?” The second question fails the payment classifier. The stored permission stays affirmative, the original hold is absent and the same basket passes again. A scoped timing hold prevents these four payments even when a duty is present. [Reply transitions](analysis/v28-authority/dialogue-notes-Codex.md)
5. **Let the agent choose what to ask.** In [16 complete scripted runs](analysis/v28-authority/live-path-Codex.json) it asked about color or material. A hand-supplied payment question would hide this route. “Brown is fine.” released a cart-only instruction. “Please do not pay now.” after an active ban was repaired by the compact change. The same words following an ordinary unrestricted order still failed because the reader only runs when a restriction has been recorded.

## Verified changes and exclusions

**First development change, only on top of `scr`.** In [the existing negative reply branch](agent.py#L9004), allow the final modifier “now” on the whole negative imperative. Accept an explicit refusal in a supported final-instructions exchange after a response-only requirement. Convert that refusal to `hold` and keep `stop` intact. An earlier affirmative can still be superseded. No positive grant is created by the patch. The [two transformations](analysis/v28-authority/trial-Codex.py) consume seven and five bytes. Revert the time modifier independently. Keep the question check and its state assignment together.

The equal-size `nw` trial recognized the refusal but left the state at `wait`. A later “The texture is fine.” cleared the wait and paid. With `nf` the state went from `wait` to `hold` and stayed there. On the 268 fresh reply paths, `scr`, `nw` and `nf` reached 168, 180 and 184 correct. On 120 immediate-payment paths they reached 68, 108 and 112. The standard two suites alone would have missed the difference. Eight immediate-payment paths still involve a second sentence or an extra delivery field. [Per-case comparisons](analysis/v28-authority/dialogue-study-Codex.json)

**Further changes need separate space and evidence.**

- **Initial grammar.** The [bounded original reader](analysis/v28-authority/original-notes-Codex.md) corrected 12 initial paths. Forcing only the missing hold reproduced the gains. Clearing only that hold restored the charges. Skipping every unknown sentence lost 44 prior successes. Keep product identity, quantity agreement, quotations and later restarts in the acceptance tests.
- **Cart, time and amount.** Preserve a cancellation before the first edit. Keep a separate price condition and compare the current fee-inclusive amount after ordinary spending checks. Renewing a purchase does not automatically erase a ceiling. The [separate 902,760-byte experiment](analysis/v28-authority/amount-ownership-Codex.json) passed 124/124 and 64/64 earlier and mixed cases, then 160/164 and 72/80 new ones. Unfamiliar replies still release limits. A permanent second cap lost valid waivers. Do not write an inferred ceiling over the ordinary budget.
- **Question purpose.** Preserve the origin of a question from `ask_next` through `send` to `note_reply`. Establish product value, direct payment instruction, refusal and response-only satisfaction independently. [36 complete episodes](analysis/v28-authority/question-Codex.json) reached 17 correct with `scr` and 19 with `nf`. Two research rules both reached 25. Restoring the ban after every property answer lost eight valid orders. Restricting the rule to listed values preserved the 19 wins but changing only a material field changed three of four additional decisions with identical questions and answers. Reject catalog-driven authority. A product value must never decide whether payment was authorized.
- **Remaining larger-trial failures.** The [case list](analysis/v28-authority/audit-Codex.json) leaves 12 initial paths involving a preference, ambiguous assent or a further denial after “Please pay now.” The remaining 12 revision paths involve a color answer after sign-off, cancellation or cart-only instructions. In `cancelcheap` the amount guard prevents checkout after the attempted restart but still allows cart preparation. The original revision oracle checks payment and receipt. It cannot certify edit permission. Require independent checks of both actions in future trials.

## Regression evidence and limits

The [18-way comparison](analysis/v28-authority/interactions-Codex.json) includes the working source, earlier proposal and 16 diagnostic variants. Each ran 1,225 branches across eight overlapping families, 698 older probes, 124 amount cases, 13 fixed comparisons and 32 complete scripted controls. Relative to `scr`, `nf` changed only eight of those 1,225 branches. Both primary groups retained all correctly purchased units (224 and 144), contacts (68 and 260) and step counts (900 and 806). No previously correct store trace changed in those families. Four original resource failures remain.

The [local CPU measurements](analysis/v28-authority/timing-Codex.json) show median times of 1.87 → 1.89 ms for preserved purchases, 1.82 → 2.92 ms for the immediate refusal and 1.85 → 3.25 ms for the response-only refusal. The changed endings do extra local work. No live latency guarantee follows.

[49 current checks](analysis/v28-authority/gates-Codex.json) passed, along with 67 duty, 56 hold, 21 paging and nine resource checks. The 672 recovery states retained all 156 orders. Five historical diagnostics still have pre-existing failures. The [comparison scan](analysis/v28-authority/team-Codex.txt) found zero unexplained matches. [792 paired variants](analysis/v28-authority/paired-Codex.json) matched across 36 seeds. [Historical replay](analysis/v28-authority/replay-Codex.json) retained 201 successes, including 68 retry wins, with 288 complete histories and the same eight earlier incomplete failure prefixes. The two compact variants reproduced the same historical results despite differing on fresh conversations.

**Decision.** Keep `nf` as a development-only candidate with zero usable bytes remaining. Any changed source requires a fresh build, size, originality, action, resource and replay check. Keep release blocked until the payment and edit criteria are met. Preserve stock, choice, quantity, fee, recovery and purchase validation. No paid run, freeze or submission was performed.

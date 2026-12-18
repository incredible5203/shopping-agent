# Why a payment veto and a price ceiling can both disappear

December 18, 2026 · [Diagnostic code](sequence-Codex.py) · [Request, state and receipt records](sequence-Codex.json) · [Earlier amount cases](../v29-plan/price-check-Codex.py)

**Give separate payment authorization and price interpretation first priority in the next investigation.** Four legacy amount panels contain 264 prohibited payments in 516 local trials. The selected five-component proposal exactly reproduces v35 on these panels, including internal observations. A separate intervention repaired 220 of the 264 in memory and preserved previously correct outcomes. It is not part of the proposed file and has no full regression or byte qualification.

## The earliest fault is before the first question

At v35 commit `d16f1d28c9d1d0462890857347b73049369218ed`, [read_request](../../agent.py#L3163) initializes two distinct protections. [read_budget](../../agent.py#L2483) records ordinary spending, resets `pay_term` and parses the purchase sentence. After an optional total budget, **every** remaining sentence must match a conditional cost clause. “Never pay.” makes that test fail. An optional preference can also make [request_scope](../../agent.py#L3192) return an empty mandate. The general budget remains 4,000 cents with no independent spending entry in this example.

| Actual observation | Implication |
|---|---|
| Buy one cardigan. I prefer brown. Never pay. Do not check out if the total exceeds 1099 US cents. | The original brief contains both restrictions. The reconstructed state has no term or veto. |
| “Any final instructions?” followed by “Brown is fine.” | A preference conveys neither permission nor a waiver. State remains empty and an actual 1,100-cent receipt is produced. |
| Omit the preference from the brief | The initial hold can survive, but the ceiling is still absent. A later unrecognized preference can release the hold. |
| Direct instruction to pay, no explicit waiver | A purchase grant can lift the veto only. The absent ceiling permits overpayment even if the answer was read correctly. |

All 160 failing sequence paths had no initial term. In other groups the term can be present at entry and disappear during [note_reply](../../agent.py#L8627). That method calls [record_spending](../../agent.py#L2590) before the final intent and product owner are known. A successful answer can clear the tuple. Later branches restore it only in recognized contexts. [purchase_hold](../../agent.py#L13805) independently tests the mandate, ledger and payable amount including fees. It cannot compare a missing tuple. Both direct checkout and automatic completion see the same depleted state. Changing monetary arithmetic or retrying the same quote leaves the cause intact.

## Controlled interventions

Run the real request and reply readers. Vary only the indicated state in a disposable process and restore both methods afterward. Use single and multiple items, both payment routes, equality, fee and price changes, negative delivery, ordinary assent, a new limit, withdrawal and a later refusal. Counts are clean outcomes. Each new diagnosis uses the five-component source. The last column is a separate 64-case question test with two ceilings, a fee and matched replies. No external inference was used.

| Intervention | Approval / 80 | Fresh / 148 | Adverse / 48 | Sequence / 240 | Question / 64 |
|---|---:|---:|---:|---:|---:|
| v35 and five components | 64 | 84 | 24 | 80 | 34 |
| Retain existing term on selected replies | 64 | 88 | 28 | 80 | 34 |
| Restore veto on preference or refusal | 64 | 88 | 24 | 140 | 42 |
| Both reply repairs | 64 | 92 | 28 | 140 | 42 |
| Keep every previous term | 64 | 112 | 28 | 80 | 34 |
| Extract mixed-request term alone | 64 | 84 | 24 | 86 | 34 |
| Extract term, set hold and retain amount | 64 | 84 | 24 | 204 | 52 |
| Also preserve separate veto | 64 | 84 | 24 | 240 | 54 |
| Distinguish question purpose on mixed requests | 72 | 84 | 24 | 240 | 64 |
| Also preserve a pure ceiling on ordinary assent | 80 | 124 | 28 | 240 | 64 |

A flat score hides damage. Keeping every term lost eight prior approvals and 24 valid fresh paths. The separate veto trial still lost four legitimate orders for the explicit question “May I place your order and ignore the previous ceiling?” followed by “Yes, proceed.” Both totals and individual traces matter.

The last two diagnostics distinguish a combined waiver and payment question from permission to pay alone, a waiver alone or a quoted instruction. With a 1,098-cent limit and a 1,115-cent quote, “I approve.” after a checkout question preserved the ceiling. The identical answer to an explicit joint question permitted the 1,115-cent purchase. Failed delivery, a preference, a new veto, a label and assent to only withdrawing the ceiling did not pay. An explicit strict replacement stayed strict. No previous clean public trace changed in these five panels under the last two interventions. The new questions helped design the diagnostic and are not an independent holdout.

## What must be proved next

1. Reconstruct the initial numeric constraint within the applicable product, amount, unit and clause scope. Preserve the tighter valid constraint, veto and cart stop independently. A later revision must distinguish supersession from another simultaneous limit. The diagnostic only recognizes a narrow final clause and a literal prior veto.
2. Use verified delivery and the exact preceding question to represent separate decisions on edits, payment and withdrawal. Maintain provenance across failures and preferences. Test quoted examples, synonyms, two overlapping owners, non-dollar units, timeouts, an unrelated question and intervening approvals. A named withdrawal without purchase authorization must not initiate an order.
3. Recheck both the held basket and actual payable amount on both exits. Reproduce the four earlier valid waivers and all 64 paired cases. The final diagnostic still has 44 prohibited payments. Twenty-four involve later veto or limit, product attributes, pricing and vague replies. Twenty involve new preferences, assent, refusal, failed waiver or replacement after release. Preserve the individual cases in `fresh` and `adverse`, with a second shop held out before implementation.
4. Budget the production change independently. Do not copy the diagnostic grammar into the working agent or depend on a fixture's expected amount. Require the complete matrix, complementary components, unchanged clean traces and a strictly sub-900,000-byte isolated build. The current combined trial leaves 83 bytes.

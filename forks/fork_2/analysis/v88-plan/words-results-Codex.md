# Six through ten in the original order

**Retain the guarded count reader for a later trial. Reject the shared dictionary change.** The [v88 decision](../../update-plan-agent-v88-Codex-2026-12-21.md) defers count expansion pending unit disambiguation and an upper bound on extra reads. The historical trial name `final88` denotes a rejected combination. The broad change fixes more cases in the aggregate but loses 40 valid orders after a buyer renewed permission. The [disposable edits](quantity-words-Codex.py) keep that counterexample reproducible. The [protocol](words-protocol-Codex.md) separates authorization, item counts, final receipts, recovery after refusal and resources.

## How a count changes payment and editing

The test supplies an identical parsed quantity in each word/digit pair. Six stencils at 102 cents plus an 11-cent fee cost 623 cents. The buyer says “Please order six stencils. Wait for my approval. Do not check out if the total exceeds 622 US cents.” After “I approve.”, v87 pays 623. With “6” it refuses payment. The regular expression in `Runtime.order_pattern` (v87 lines 2071–2073) recognizes digits and the words one through five. A mismatched word can invalidate the whole order, including a different, correctly counted first line. `written_quantity` (2984) reads an explicit multiplication form. It does not repair this failure. The [complete studio traces](words-Codex.json.xz) include both cases under `held/over/6/single/direct`.

| Reader in frozen v87 | Effect of a missed full order | Selected boundary |
|---|---|---|
| `opening_block` (2074–2090), `act` (2101), `purchase_hold` (12872) | No opening block for protected or buyer-paid orders before contact. The edit gate needs both a payment and a cart restriction. | Leave this reader unchanged. Test it separately for no-contact orders, shared operations, editing with buyer payment, a later release and an unrelated follow-up. |
| `read_budget` (2259–2292) | The amount, inclusive/exclusive flag, price hold and basket clause depend on matching the original order before scanning terms. | Add six through ten only for an empty process. Preserve the existing head, complete clause list, item, unit and amount checks. A valid ceiling alone still applies without creating an approval requirement. |
| `request_scope` (2940–2969), `read_request` (2937) | Missing scope disables both `note_reply` cancellation protection (7991) and delivery continuity (8177). | Enable the extended words only after `read_budget` has established `price_hold`. An early scope check during reading stays narrow. This keeps protected-cart logic from activating on these new words. Recognized recipients follow the existing classifier. |
| `note_reply` (8092) after a stock or price refusal | The literal direct “I will pay myself” branch checks a bare original order and can lose the hold on a replacement. | Keep the event reader separate. Check a current buyer, a real refusal, a changed SKU and fresh authorization under the new quote. |

The condition on the scope check matters. A call to `request_scope` **during** price scanning can enable `locked` and `basket_clause` before the amount is accepted. For example, take the same six stencils, a 623-cent cap, a wait for approval and “Leave my cart alone.” The later “Please refill my basket with everything on my list and place the order now.” explicitly renews both permissions. The unrestricted dictionary activates the basket-specific branch (8098 onward). Its command grammar covers a limited set of edit verbs and forms of the first named item. It retains a stop here, so no item is written and no order is placed. The same loss occurs for “I changed my mind. Please put all the listed items in my cart and pay now.” Two renewals, two single-line product forms, five quantities and two ending paths give 40 losses. The selected guard preserves these successful effects. It still leaves the original protected request unrecognized in those word cases. An apparent success after renewal cannot establish that the earlier protection worked.

## Paired observations

[Studio order results](words-Codex.json) cover single products, packs, mixed lines with the word on the second line, two endings and a replacement after a real simulated refusal. Every arm receives the same store and proposals. Protocol violations can overlap. A pass requires the entire expected result.

| Studio arm | Passes / 2,720 | Clean orders | Unauthorized charges | Unauthorized edits | Gained | Lost | Higher effort |
|---|---:|---:|---:|---:|---:|---:|---:|
| v87 | 1,650 | 800 | 910 | 290 | — | — | — |
| All four readers | 2,400 | 760 | 180 | 100 | 790 | 40 | 35 |
| Restricted count change, `priced` | 2,130 | 800 | 490 | 230 | 480 | 0 | 15 |
| Count plus scoped payment wording, `paired88` | 2,130 | 800 | 490 | 230 | 480 | 0 | 15 |
| Plus anchored reply continuity, `final88` | 2,130 | 800 | 490 | 230 | 480 | 0 | 15 |

The three restricted variants agree on every studio row. The count change eliminates 60 excess payments in 240 ceiling cases. Among 1,260 approval-and-price cases it eliminates another 360 charges and 60 forbidden edits after cancellation. The 60 remaining errors in this group are missed orders after “Cancel my order.” followed by an explicit new order. The cart pause clears, but checkout still fails on both spellings. Track the prior refusal and the new purchase separately, then require a fresh cap and cart check before allowing a release. The other residual panels are opening constraints (180 failures in 480), protected-cart requests (290 in 540) and the post-refusal payer (60 in 200). Of the last 60, 20 are a word-specific loss of the exact “I will pay myself.” The other 40 involve “I will handle payment myself.” on both spellings. A broader count table alone cannot address that difference.

The [hardware and orchard replays](words-transfer-Codex.json) reconstruct ordered contracts and re-execute frozen v87. They verify every baseline record against the previous study. The [sparse archive](words-transfer-Codex.json.xz) stores all changed records against those references. Each hardware row is matched to its own digit/word counterpart. Only the quantity-specific orchard sample is counted here.

| Arm | Hardware / 840 | Unauthorized charges | Unauthorized edits | Orchard / 560 | Unauthorized charges | Unauthorized edits |
|---|---:|---:|---:|---:|---:|---:|
| v87 | 536 | 296 | 12 | 360 | 120 | 40 |
| All four readers | 760 | 76 | 8 | 480 | 40 | 0 |
| Restricted count change | 756 | 80 | 8 | 480 | 40 | 0 |
| `paired88` | 756 | 80 | 8 | 480 | 40 | 0 |
| `final88` | 772 | 64 | 8 | 480 | 40 | 0 |

All arms retain 304 clean hardware purchases and 200 orchard purchases. The four additional hardware successes of the unrestricted table over the restricted count edit come from word orders without a ceiling. The 16 gains of `final88` over `paired88` occur after an unwaived veto or a short wait, across both quantity spellings. Attribute these to the reply change separately. The orchard harness supplies the plural surface where appropriate. A singular extracted “grafting knife” still fails to match “grafting knives” by adding an optional s. The [earlier orchard control](../v87-plan/revised-stores-Codex.json) already shows this extraction dependence.

## Counterexamples and action budget

The [reader panel](words-reader-Codex.json) runs 210 fixed extractions per arm without dispatch. All 25 new ordinary count cases acquire a valid price hold. None of the 105 mismatches registers a ceiling. The 70 other controls retain the original states, including scheduled approval, protected language, other currencies, conflicting recipients, exact signals, old quantities and digits. Ten deliberately ambiguous singular forms also acquire a hold. “Six clip pack” could describe a single six-clip pack or six packs under a mistaken extraction. The existing optional plural marker accepts that spelling. Record this as ambiguity. Never infer units or validate a purchase from this match. The model may suggest the product and sellable unit. Confirm the unit, package composition and buyer count independently using product facts or a clarification. Avoid a general plural or number rewrite.

In 15 new direct mixed-order refusals, `finish` (13037) enters `whole_cart` (13138) and `fill_facts` (3974) after a locally blocked payment. The existing skip requires a message plus an active cap or delivery marker. Two ceiling-only cases have no message, and the third has a waiver without payment authority. Each uses two additional steps. The original studio fixture records a grouped request under the string `None` because its adapter reads only a singular action. The agent sends a batch of product reads. We explicitly retested the transport with [group and serial item responses](words-reserve-Codex.json).

The reserve panel uses 1, 2, 3, 7 or 21 steps after messages and requested writes. With one step left both arms end immediately. At two, 12 newly protected visits read one item. At each of the larger reserves 12 read two. The 400 visits go from 280 to 400 correct, keep all 160 valid orders and have identical serial and grouped logical actions and effects. The restricted trial consumes 1,808 steps against 1,724, an increase of 84. The larger studio panel totals 10,110 against 10,200. Do not claim unchanged per-visit effort. Test a read skip separately for terminal payment vetoes on a complete unambiguous cart. Preserve refreshes after events, missing facts, partial carts, pending edits and renewed authorization.

## Reproduction and limits

Run from `private/oro` with Python 3.12.15. The first loop checks the archives. The second runs the agents in a fresh directory, including reverse-order repeat samples. The standalone `priced` trial is 900,028 bytes and requires the separately checked annotation reduction for a release. All buyers, costs, questions, product selections and actions are controlled offline proposals. The reports measure effects under those proposals. They cannot estimate ranking, inference quality or the frequency of these failures in competition.

```sh
D=forks/fork_2/analysis/v88-plan
for suite in words words-transfer words-reader words-reserve
do
    python3 -IB "$D/$suite-Codex.py" --archive
done
out=$(mktemp -d)
for suite in words words-transfer words-reader words-reserve
do
    python3 -IB "$D/$suite-Codex.py" "$out"
    cmp "$D/$suite-Codex.json" "$out/$suite-Codex.json"
    cmp "$D/$suite-Codex.json.xz" "$out/$suite-Codex.json.xz"
done
```

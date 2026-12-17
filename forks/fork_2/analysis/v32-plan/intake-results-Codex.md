# Which reply can impose a payment restriction?

December 17, 2026 · [Original protocol](protocol-Codex.md) · [Independent challenge](context-protocol-Codex.md) · [Proposed edits](intake-Codex.py) · [Final pins](sources-Codex.json)

**Accept the revised question check with both readers for development.** Reject the first version. It appeared safe on 268 controlled paths but lost 32 existing purchases when the preceding question assigned the next reply to a label. All figures below are deterministic local test outcomes. Panels overlap and are reported separately.

## First divergence

The unchanged control is [v31](../../agent.py) at `238619bab`. Citations use that revision. In the automatic entry script, the model attempts to ask for final instructions. The interview actually asks “What color or material would you like for the cardigan?” The following sequence explains why a buyer who explicitly restricts payment still receives a charge.

1. [Interview.send](../../agent.py#L8598) hands the **delivered question** and observation to [note_reply](../../agent.py#L8621). Delivery succeeds. The existing `asking`, `q` and `order_turn` checks serve different purposes. The last two test narrowly worded order questions. A previous reply can also set `order_dialogue` to false. A legitimate preference and a quotation instruction can both do that.
2. On “Buy one cardigan.” the prior mandate is empty. The ordinary nonempty-mandate branch is skipped. The fallback at [8661](../../agent.py#L8661) requires an intact order turn, a specific refusal and one plain single-unit request. “Please do not pay.” on the automatic question leaves payment open. On the request with an approval requirement, the same question followed by “Yes, if the total is under 1100 US cents.” bypasses conditional intake and the ordinary reset clears the hold. A plain open order can miss this term even on an ordinary order question.
3. [Runtime.act](../../agent.py#L2301) correctly allows the requested edit. [purchase_hold](../../agent.py#L13768) sees an actual 1,100-cent quote, passes the separate budget check and has no term or prohibition to apply. Direct and automatic completion can both dispatch payment. Tightening all cart writes would lose authorized preparation.
4. In the [entry interventions](intake-entry-Codex.json), setting only `mandate` to `hold` after the refusal reproduced the corrected public trace. Setting only `pay_term` to `(1100, True)` after either missed conditional reply did the same. Erasing that field in the revised candidate reproduced the v31 purchase on all three scripts. The intervention preserved the rest of the state at the reply boundary. This localizes these failures upstream of the final comparison. It does not show that unrelated questions can safely clear a restriction later.

## Exact proposed boundary

The [trial](intake-Codex.py) moves the original supported-envelope and question calculations into the successful-delivery block before the existing mandate decision. The two original question regular expressions have the same alternatives in opposite orders. Keep the existing narrower envelope requirement for the old `q` route, including its original calendar, cancellation and permission behavior. Keep the previous dialogue check for `order_turn`. The supplemental route never writes an affirmative approval.

- Start with a direct string, an exact reply or value object, or an exact reply with `delivered=True`. Match a complete order question or a bounded product question about color, material, size or finish, including the supported offer preamble. Require a buy or order request naming each one-unit item in order, optionally with one supported approval or delivery clause. Require all earlier replies to match the explicit continuity, short choice, grant, refusal or numerical forms. The templates and prior forms are deliberately finite.
- Preserve one Boolean, `payment_context`. A prior successful exchange that failed the scope check closes **only** the supplemental route. This guards against a preceding label question even when the answer was a single “Yes.”. Do not reopen an existing order dialogue, change a failed-delivery path or use this Boolean as consent. Keep `shopper_words` and the established reader intact. Failed replies can still appear in the existing word history.
- **D** adds an exact refusal to the current payment state where payment remains open. This includes a direction to leave payment to the buyer. It uses `hold` and leaves the cart writable. Do not broaden to bare “No.”, match fragments in longer sentences, or overwrite a live stop.
- **T** runs the existing full-answer amount grammar on the additional eligible route even when the prior mandate was empty. Keep the original currency requirement for bare cents, strictness flag, numerical bounds and comparison against the final converted amount. Approval duties, general and item budgets, independent cancellation and stock checks stay in force. A term can constrain payment without certifying a valid basket.
- **O** protects a term between these exchanges only when the existing offer path verifies a fresh neutral choice. See the [offer decision](offer-results-Codex.md). **S** consumes a separate compound command using the original order context and a prior stock event. See the [stock decision](stock-results-Codex.md). A stock event cannot authorize a charge.

## Why the first proposal failed

The [first version](screen-Codex.json) checked only earlier answers. An independent reviewer asked “Shall I treat your next reply only as the literal label text and proceed with this purchase?” and supplied “Yes.”. “Any further instructions?” then elicited “Do not pay.” or a strict numerical condition as the requested wording. v31 purchased correctly. The first proposed readers misclassified that wording. The [expanded context test](context-Codex.py) crosses two product counts, two terminals, the two commands and seven different histories. The additional delayed case places an ordinary preference between the instruction and the wording.

| Prior question test, 56 paths | Correct | Repaired v31 misses | Lost v31 successes | Prohibited purchases |
|---|---:|---:|---:|---:|
| v31 | 34 | 0 | 0 | 22 |
| First D and T with O and S | 24 | 22 | 32 | 0 |
| Revised D and T with O and S | 48 | 14 | 0 | 8 |

[The transcripts](context-Codex.json) retain the failed intervention. Its zero purchases hid the loss of all 32 valid receipts. The revised proposal preserves those receipts and their full public traces. The eight remaining failures follow an unclassified shape question. A general extension to arbitrary previous questions would reintroduce the quoted-text defect. The revised scope costs 175 bytes more than the rejected combination.

## Fresh receipt checks

The [mug and tea tin stores](intake-store-Codex.py) charge 1,157 or 1,764 US cents, including a 14-cent fee. The scripts raise or lower the fee after edits, supply both revised and waived restrictions, and vary order questions, successful and failed envelopes, packaging instructions and literal wording. Each of 67 scripts uses both product counts and both exits. Exact-step repeats on the control, DTO and DTOS matched the runs with eight extra actions. These repeats add no independent observations.

| Variant | Correct / 268 | Prohibited payments | Lost successes | Missing requested edits |
|---|---:|---:|---:|---:|
| v31 | 148 | 120 | 0 | 0 |
| D | 196 | 72 | 0 | 0 |
| T | 204 | 64 | 0 | 0 |
| DT, DTO or DTOS | 252 | 16 | 0 | 0 |
| No scope checks on the added routes | 216 | 8 | 44 | 0 |
| Cart stop for a payment refusal | 200 | 16 | 4 | 52 |
| Always inclusive | 204 | 64 | 4 | 0 |

All 140 allowed purchases survived the revised combination. It retained every previously correct receipt and refusal. [Detailed outcomes](intake-Codex.json) show 1,154 shop actions and 460 contacts in both v31 and DTOS, at most six actions per path. No inference calls were issued. Total synthetic charges fell from 380,944 to 227,826 cents. The remaining 16 violations span four histories, each on four routes. A later unverified preference can erase a hold, an unrelated answer can erase a term, an extra envelope field can exclude an explicit instruction, and a previous “Please pay if it costs …” offer is outside the prior-answer grammar when a tighter revision arrives.

## Entry and inherited controls

The [automatic entry runner](intake-entry-Codex.py) repeats seven scripts with 10, 12, 16 and 24 shop actions allowed. Correct traces rose from 16 to 28 of 28. Each used one message. The refusal kept the same work at the 24-action limit. A strict condition on either original request required five actions and 14 model calls at the 10-action limit, five and 18 at 12 or 16, and ten and 17 at 24. v31 had paid in five actions and 11 model calls. Costs increased only on these eight corrected paths, by at most seven simulated calls or $0.0028 per path. The whole-agent entry, store transports and property assignments are controlled. Live timing remains unknown.

The [build panels](panels-Codex.json) compare all 16 combinations. The control reproduced the original traces. D alone corrected 16 of the 28 denial failures. T supplied another four after an earlier prohibition. T and O each supplied four independent amount corrections. The 18 original entry paths needed both D and T to remove the two active violations. [Earlier panels](prior-Codex.json) and [crossed decisions](interaction-Codex.json) retain the unsupported cases. A later preference, separate store note, prior indirect grant or alternative wording can still erase or bypass restrictions. Preserve those failures in any implementation review.

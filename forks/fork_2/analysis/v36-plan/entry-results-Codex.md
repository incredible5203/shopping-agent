# Compound replies, optional attributes and tool identity

December 18, 2026 · [Protocol](entry-protocol-Codex.md) · [Reader variants](entry-Codex.py) · [Control replay](entry-panel-Codex.json) · [Joint replay](entry-joint-Codex.json) · [Additional challenges](entry-challenge-Codex.json)

**Keep the narrowly scoped reader E.** Defer optional choice binding and shared dispatch. Both require information that a single sentence or an argument name cannot establish. The joint trial closed 12 of 39 failures in the six existing groups and nine of 37 in the four additional groups. No previously clean public trace changed in either comparison. The groups share scenarios and must be reported separately.

## The path from an answer to a write

Line references are to v35 commit `d16f1d28c9d1d0462890857347b73049369218ed`. [Interview.send](../../agent.py#L8604) receives the reply. [note_reply](../../agent.py#L8627) advances the contact counter and checks delivery, then uses the question, original request, current limits and actual reply to determine the buyer's authority. The ordinary fallback can clear the mandate before choice interpretation finishes. [choice_due](../../agent.py#L7898) concerns an outstanding requirement. An optional question can have a valid product answer without creating that requirement. [take_heard](../../agent.py#L8747) then has no resolved owner to update.

In the teapot case `optional-owner` the recorded question has no outstanding attribute, no assigned choice and no interpreted requirement. These remain empty through `finish_ask`. A payment-only patch can still prepare or buy the wrong color. In the compound cases a mandatory choice does exist, but the reply fails the narrow text test. A comma after the cart instruction, “pay for it myself”, a four-word preference or the request sentence “It is a gift” is sufficient. Authorization then disappears before the pending edit recheck in [Runtime.act](../../agent.py#L2301) and the final check in [purchase_hold](../../agent.py#L13805). Changing only checkout would leave a prohibited write possible.

The [staged comparison](entry-explore-Codex.json) separated these causes. Punctuation, payment wording and a fourth word recovered three teapot and four skillet paths. Admitting the exact gift sentence in the original scope check recovered one teapot. Recording the turn of a compound stop and honoring the immediately following preference or edit-only restriction recovered four skillet paths. In the selected reader the follow-up must be direct, about the order, outside an order event and exactly one contact later. Preserve a stop for a single preference word excluding payment or approval terms. A complete instruction allowing an edit and prohibiting payment changes the restriction to `hold`. A bare preference never grants a right to edit. The stock reader owns its separate event sequence.

| Group | v35 clean | Joint clean | Unresolved behavior |
|---|---:|---:|---|
| Candle | 40/40 | 40/40 | None in this group |
| Carafe | 33/44 | 33/44 | Shared tool roles and missing selection |
| Skillet | 86/94 | 94/94 | Tested stops and later edit-only permission recovered |
| Limited action budget | 20/28 | 20/28 | Optional owner, payment or preparation |
| Teapot | 25/32 | 29/32 | Optional pay, purchase and hold |
| Shared roles | 15/20 | 15/20 | Five forbidden attempts |
| Existing groups | 219/258 | 231/258 | 27 remain |
| Additional shops | 44/81 | 53/81 | 28 remain |

The teapot used 301 → 299 actions, 436 → 440 simulated model calls and 32 contacts. The new teapot used 186 actions, 259 → 276 calls and 21 contacts. Those increases occur on formerly failing traces. The new groups improved from 11 to 16 of 21 teapots and six to ten of 16 skillets. Shared roles stayed at 16/22 and carafes at 11/22. Five-word and optional preferences, a two-word follow-up, another denial and cancellation remain unsafe on covered routes. Test the latter three on both direct and automatic exits.

## Why the broader alternatives were rejected

* Keeping the marker longer and matching preference prefixes lost both full-grant routes. An initial preference can be followed by genuine permission. Never let a prefix settle the whole answer.
* Binding a guessed color through `take_heard` reached 32/32 teapots, increasing actions from 299 to 326 against the preceding trial. The limited-budget group improved from 20 to 23, with 200 → 251 actions and 390 → 430 model calls. Require one verified question owner, actual offered values, a matching current catalog and a bounded retry before reconsidering it. Compare against asking no extra question. Test duplicate owners, explicit release and two products with reversed choices.
* [Ending.ending_action](../../agent.py#L13742) can classify a tool as terminal before ordinary cart handling when it has more than one role. Dispatch based on item and quantity lost `stopped/conflicting-decline` and `same-input/purchase`. Even a declared edit operation changed three protected traces. The strict variant lost six shared cases. Do not reinterpret a legitimate terminal call from the payload alone. Separate true edit calls from ambiguous inputs using verified operation provenance, preserve decline and purchase routing, and observe actual attempts as well as successful writes.

The selected change adds 492 bytes on the compact control. Revert it by omitting `e` during generation and compare `qrsc`. The [additional tests](entry-challenge-Codex.py) retain all rejected variants. No model or store service was contacted.

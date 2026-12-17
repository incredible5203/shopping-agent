# v31 review of payment authority during a product choice

**Decision.** Advance P to the combined implementation plan for fresh, verified selections only. It prevented 52 prohibited payments in the independent store panel and preserved all 64 earlier successes. Thirty-two prohibited payments remain in that panel. Keep the general preference matcher, unconditional restoration and experimental amount snapshot out of P. These are offline results, with no paid inference, submission or estimate of race performance.

The [protocol](property-protocol-Codex.md) preceded the trials. The frozen, working and distributed v30 files matched at 896,335 bytes and SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. The [in-memory P trial](property-Codex.py) produced 896,900 bytes (+565), SHA-256 `fe35ec9ab570ef8fa1f1d624f1675b21f728dac86aeeb6b7d5faf01f7b61d879`. The joint trial DPT adds the refusal and monetary changes. We reconstructed it from the three transformations, checked the [manifest](sources-Codex.json) and compared it byte for byte with the supplied 897,625-byte trial, SHA-256 `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`.

## Why a choice can release payment

1. The buyer says “Buy one kettle. Leave payment to me.” [Request intake](../../agent_v30.py#L3181) records `hold`. A prohibition on cart changes and purchases instead sets `stop`.
2. [Interview.offer_choices](../../agent_v30.py#L7955) selects a specific item and field, then sends a question about the available finishes. [send](../../agent_v30.py#L8599) passes “Copper, please!” to [note_reply](../../agent_v30.py#L8623) before the choice is resolved. The [generic fallback](../../agent_v30.py#L8641) clears the mandate. The [selection branch](../../agent_v30.py#L8003) correctly records `finish: copper`. It has lost the original restriction.
3. [Runtime.act](../../agent_v30.py#L2305) permits the cart write after a lost stop. Both explicit purchase and automatic completion can reach [Ending.purchase_hold](../../agent_v30.py#L13813) with an empty mandate. The store dispatched checkout for 1,030 cents in the example. With P the cart holds one copper kettle, the receipt is empty and the store ends without buying. In the stop case even the cart write disappears. The intact restriction was effective. Loss of state before the final check explains these failures.

**Exact edit boundary.** Capture the existing mandate just before the [fresh send](../../agent_v30.py#L7973). At the accepted concrete choice, restore a previous `hold` or `stop` only if the new value is the empty string, the answer was fresh, and the selected value is in the first four options. Require the existing full-answer ordinal or an escaped single token including possible hyphens, optionally preceded by “I prefer”, “I like” or “I want” and followed by a polite suffix. Exclude payment and assent tokens. The existing candidate, delivery, ambiguity, omission, conflict and contact checks remain in force. A cached selection must never replay authority over a later approval. A duty merely to hear back can expire. A two-item basket can have separate single-item exchanges. A single group answer is outside this change.

## Evidence

| Panel | v30 | P | Observation |
| --- | ---: | ---: | --- |
| [Prior joint paths](property-check-Codex.json) | 28/48 | 44/48 | Four open paths need a new refusal on an initially open order. |
| [Prior mixed replies](property-check-Codex.json) | 4/16 | 12/16 | Four messages combining a color and “I would like to pay myself” remain unsafe. |
| Prior offer and payment controls | 44/44 and 120/144 | 44/44 and 120/144 | Every result record matched, including the 24 earlier payment misses. |
| [Independent kitchen stores](property-stores-Codex.json) | 64/152 | 116/152 | P and DPT produced identical records. Prohibited charges fell from 84 to 32. |
| [Scripted agent_main](property-entry-Codex.json) | 12/24 | 24/24 | P and DPT produced identical records. All 12 previous successes were unchanged. |

The [history check](property-check-Codex.py) first matched every frozen baseline record to its archived identifier. Each of the 24 joint and mixed gains removed a 1,500-cent purchase while preserving the cart. No lost success, added model call, additional store step or changed contact appeared in these panels. The panels reuse scenarios and their counts must be read separately.

The [store test](property-stores-Codex.py) crossed direct checkout and automatic completion with exact and spare contact budgets. The first 30 scenarios gave 52/120 on v30 and 104/120 on P. Eight follow-ups separated overlapping values, price conditions and replies without an offer. Early fixture checks found that a single attribute did not populate full detail. The scored fixture supplies two attributes, asserts full evidence, then deliberately clears it in the missing-detail control. Each path used at most six store actions, three contacts and zero model requests. No contact or prior success changed. Failed delivery and absent evidence produced no edits or charges. A fresh approval after two item choices paid exactly 2,090 cents. Approval after an earlier cached reply remained effective. A stop prevented all writes on eight recovered paths.

The [entry test](property-entry-Codex.py) supplies a scripted reader with a choice duty, store responses and proposed actions. It checks the real entry point under 12 or 24 steps and one or two contact slots. It does not evaluate how often a live reader would infer the duty. Each recovered path avoided a 1,100-cent charge. Eight preparation paths added a final refusal request (+1 simulated model call, $0.0004 each). Four stopped-cart paths added a refusal and two reader calls (+3, $0.0012 each), removing one store action. No contact was added. Every recovered trace exactly matched the cost reference that kept the original explicit refusal through a non-order question. Treat these increases as ceilings on the same scripts. That reference also suppressed valid grants elsewhere and is unsuitable for adoption.

## Rejections and open cases

- Restoring the previous restriction after any accepted choice loses four historical grants, twelve kitchen paths and four entry paths. “Glass please. You may pay now.” is an approval as well as a choice. On the kitchen panel the broad and narrow approaches both scored 116/152. The lost grants disqualify the broad one.
- A generic preference rule outside the offer branch raised prior payment results from 120 to 128 of 144. Applied alone or with P, it suppressed all four “I want checkout.” answers to “May I check out?” in the independent panel. Require verified selection evidence.
- Of the 36 independent P misses, four blocked a requested cart because “brushed steel” also matched “steel”. The remaining 32 charged on eight scenarios, four routes each. These include “smoked oak”, a value resembling the command “proceed”, a compound payment veto, an unprompted preference and four price scenarios. An accepted multiword value still needs a way to distinguish a product description from a grant or instruction.
- A strict 1,030-cent condition arrived before a selection. [record_spending](../../agent_v30.py#L2584) cleared it on “Copper, please!” even when a neutral reply followed. A 1,029-cent cap in the request was also lost. Reversing the sequence exposes another cause. The [first-reply gate](../../agent_v30.py#L8627) skips strict consent after a product answer. The [amount plan](terms-results-Codex.md) covers unchanged instructions. None of these product answers is an unchanged-instruction statement.
- The separate `money` experiment saved the preceding term and restored it only if erased at a verified selection under the specified state checks. On DPT it reached 128/152 and reduced prohibited charges from 32 to 20. The 12 gains covered the earlier strict cap, its neutral continuation and the request cap. Inclusive boundaries and an explicit waiver still paid. A new cap after a selection remains unresolved. This 897,815-byte diagnostic lacks the full historical, repeated-revision, mixed-authority and entry-point checks. Defer it to a separate review.

**Rollback.** Remove both the pre-send snapshot and the accepted-selection restoration together if an independent permission, edit, delivery, price, contact or resource check fails. Rerun the same panels and the joint comparisons against the frozen baseline. Do not waive a lost approval because another path improved.

## Reproduction

Run from the `private/oro` Git root. The optional argument to the store and entry scripts is the generated `dpt.py` for an additional byte comparison. All three scripts verify inputs and outcomes with assertions. Case keys under `arms` refer to deduplicated records under `legend`. Store states record mandate, payment term, number of resolved choices and consumed contacts.

```sh
set -eo pipefail
Q=forks/fork_2/analysis/v31-plan
for panel in check stores entry
do
  python3 -IB "$Q/property-$panel-Codex.py" | cmp - "$Q/property-$panel-Codex.json"
done
```

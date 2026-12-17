# When a new prohibition reaches an open order

December 17, 2026 · [Protocol](protocol-Codex.md) · [Frozen source](../../agent_v30.py) · [Trial](denial-Codex.py) · [Test](denial-check-Codex.py) · [Receipts and state changes](denial-Codex.json)

**Advance D within the tested boundary.** A new explicit refusal on an initially open order was lost before the next product choice or purchase check. The single change prevented 40 premature or prohibited payments in 106 paths without losing a successful outcome. The full DPT trial corrected two additional strict-limit paths. Twelve paths still paid against the test shopper's instructions.

## Causal test

In the simplest reproduction the original request is “Buy one cardigan.” The shopper answers “Do not pay.” to “Any final instructions?” The [reader](../../agent_v30.py#L8623) passes the delivery check and runs the separate spending reader. Its test assigns `limit` but skips the authorization branch when `mandate` is the empty string. That is exactly the state of this ordinary request. The [later cancellation reader](../../agent_v30.py#L8643) can detect a cancelled order. Prohibiting payment leaves the cart authorized. The [cart dispatcher](../../agent_v30.py#L2301) writes the requested unit and [purchase_hold](../../agent_v30.py#L13813) sees an empty restriction. The store charges 1,100 cents.

Inserting only `hold` immediately after the message in v30 reproduces the corrected D trace, including the cart, contacts and decline. Removing only that state after the D reader reproduces the original payment. Both interventions work on explicit checkout and automatic finish. This rules out a later choice or a defective terminal tool as a necessary cause for this reproduction.

Use the existing `order_turn` test only after successful delivery. Require a direct supported reply, a recognized order question, intact dialogue, empty prior scope and an exact prohibition of paying, buying, checking out or placing the order. The original task must be a plain buy or order request for a single unit of the sole named item. Set `hold` before processing the existing cancellation branch. Leave all edits, quote and cart checks, budget processing, grants and actual cancellation handling in place. The role shared by checkout and refusal still dispatches only the decline variant. The trial adds 446 bytes.

## Results and falsification

| Panel | Paths | v30 correct | DPT correct | Lost wins |
|---|---:|---:|---:|---:|
| Receipt and turn history | 70 | 34 | 58 | 0 |
| Preloaded cart, keep or replace, exact or spare steps | 16 | 8 | 16 | 0 |
| Combined checkout and decline tool | 2 | 0 | 2 | 0 |
| Scripted `agent_main` | 18 | 10 | 18 | 0 |
| Total | 106 | 52 | 94 | 0 |

PT alone reached 54/106. D alone reached 92/106. Assigning a hold on the phrase alone also reached 92 but lost six cases involving a literal label, a prior caption instruction and a store attribution. Checking only the current order question reached 94 but lost two earlier caption instructions. A rule for bare “No.” lost two ordinary orders after a question about additional instructions. Preserve these adverse controls.

On a previously correct trace, no contact, step, model request, charge or receipt changed. Six repaired whole-agent histories used more work. With a spare contact and no later release, each of two paths rose from 5 actions and 11 model calls to 10 and 18, using just the original contact. On four paths the script supplied actual later permission through a second exchange. The checkout must occur after it. Immediate grants took 7 actions and 12 model calls. Delayed grants took 12 and 16. The original agent paid before the second exchange. The unextended, spare and delayed answers each matched the corresponding intact-hold controls. Across all six the increment was 28 shop actions, 26 simulated calls and four scripted contacts. The model rate in this fixture implies $0.0104 additional simulated spend. No provider was called. The second exchange is a controlled opportunity for approval. Its appearance in live traffic is unknown.

## Interaction and remaining risk

In the [factorial test](interaction-Codex.json), D alone fixes none of the 64 combined offer paths. P alone fixes 24 and DP fixes 26. After D records a refusal, a later fresh choice can otherwise erase it. In 28 independently sequenced mixed exchanges, v30 reached 8, P reached 10, DP and DPT reached 16. The 12 mixed misses all charged 1,500 cents. Their first divergence can occur before a denial, before a cap is parsed or after a valid cap has been set. The stored per-turn states distinguish those paths.

The twelve remaining first-refusal failures are two endings each for multiple products, an indirect refusal, prior neutral dialogue, bare refusal, a qualified initial request and a stricter conditional reply after a refusal. A property question can also end the dialogue before a later refusal. These failures rule out release. Remove the single insertion if D causes a lost grant, new contact on a protected history, lost edit or increased charge. Retest PT on its own and rebuild the joint evidence after any modification.

# Authority boundary before the v28 trials

**Superseded after further testing.** The [context study](authority-context-Codex.md) found 56 lost permitted orders. The proposed payment guard remains excluded.

The SHA-256 of the working source, distribution and frozen v27 is `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The [prior instruction controls](../v27-followup/permission-Codex.py) found 54 unauthorized checkouts in 99 targeted fixtures. These stress tests do not measure race incidence.

In [note_reply](../../agent_v27.py#L9014) a delivered reply can cancel the whole order. However, the structured approval path reads a refusal only if the question is recognized **and** the process already has an approval duty. An unambiguous instruction to withhold payment after a general question can therefore leave no stop at [purchase_hold](../../agent_v27.py#L14346), even when there are no contacts left. A missing structured duty is one explanation. A competing explanation is that a general question invited a product preference or quoted text. Trace ordinary purchases, clean approval, deferred consent, denial and explicit restart on the same path.

The trial will recognize only a complete, directly delivered final reply to an explicit purchase or general instruction question. It will add a negative check before dispatch, with no affirmative authorization. This is separate from selecting a product, changing the cart, and the original request's instructions. Avoid changing the general cancellation latch, used by selection, recovery and order retries. The proposed payment-only flag has one writer in `note_reply` and one reader in `purchase_hold`, shared by model actions and automatic finishing via `act`. Confirm a fresh instance per episode. If a valid contact is still possible, a latch risks displacing an authorized restart. If the reply is a quotation, product text, delivery error or qualified denial, a substring match can suppress a valid order.

Compare the frozen source, a broad veto, a stale latch and a final-reply-only trial. Keep existing acceptance expectations for the 99 instruction cases, subsequent reversals, quotation cases, both checkout paths, cart revisions and known approved orders. Independently test non-payment questions, failed replies, one and several items, remaining contacts and conditionals. Reject any lost legitimate purchase, extra edit, changed successful contact, new charge, unapproved checkout, missed duty, unsafe ending or additional model call. No extra inference, store request or contact should be needed to classify the reply. A failed trial stays out of the selected plan. Narrow or remove the check independently if either route is unsafe.

## Trial results and recommendation

The [controlled store records](authority-Codex.json) cover the unmodified source, two intermediate versions, the final narrow veto and three rejection controls. The [script](authority-Codex.py) constructs every version in memory. Running it with optional candidate paths appends their results. Inspect each group separately because the questions overlap.

| Cases | v27 correct | Final correct | Lost prior successes | Final unauthorized purchases |
|---|---:|---:|---:|---:|
| Original instructions, 51 | 22 | 22 | 0 | 26 |
| Additional instructions, 48 | 19 | 21 | 0 | 26 |
| Subsequent reversals, 16 | 6 | 7 | 0 | 9 |
| Quoted speech, 59 | 27 | 28 | 0 | 30 |
| Extra punctuation, 16 | 8 | 8 | 0 | 8 |
| Selection and coverage interactions, 80 | 42 | 42 | 0 | 30 |
| Independent branch tests, 144 | 88 | 128 | 0 | 16 |

The first 99 cases show **54 → 52** unauthorized payments. The two corrected cases are the late payment veto and a newer refusal following an earlier approval. The additional reversals and quoted-speech fixtures each gain one case. Earlier failed cases remain visible in the traces. A prohibition of payment leaves an authorized cart edit intact. A demand to stop all edits is a separate, unresolved contract.

The independent cases cross 36 prompts and payloads with direct checkout and automatic finishing on one- and two-item carts. All 40 gains prevented a forbidden payment. The same 216 edits and 164 contacts were made. Store charges fell from 217,070 to 155,050 cents. No prior successful trace changed, no route added a store call and all cases terminated within the step and contact limits. The fixtures turn off paid models. Their zero model spend cannot predict inference behavior on new histories.

The first version missed the replica's single-field value payload and suppressed four controls where a mixed response described a title. The second version also missed explicit delivery confirmations. The final version removes only a literal true delivery marker in a local copy. It requires a direct string or a single reply or value field exactly matching the spoken words. Extra metadata can be ambiguous, so the control treats product-title metadata as contextual. A real prohibition in a mixed response can still be missed. The guard requires the last available contact and one tightly scoped question and response. Its terminal flag cannot grant approval. It adds 920 bytes before any independent source-size work. The original source has only 38 bytes of room.

The early latch lost four valid independent restarts and the earlier explicit-reversal control. Omitting the question check lost 20 independent cases. A blind substring veto lost 64. Reject all three. Four unresolved conditions remain across 16 independent routes. These are a prior denial followed by a color answer, an undelivered reversal, a binding condition and an unsupported paraphrase. The broader original-request omissions, cancellations and approval lifecycle remain release blockers.

The [archive check](authority-exposure-Codex.json) found 837 canonical customer replies on 296 v24–v27 episodes. All used a single value field. Neither the tested question nor denial pattern occurred. No paid decision improvement is established. The candidate is defensible only as a limited safety backstop subject to combined checks. A broader design needs a durable representation of payment permission, source, applicable basket revision and actual question purpose. Require tests of conditional releases, valid restart, failed delivery, product text and price changes before expanding. Roll back both the local writer and final veto together if a permitted order, contact or cart action changes.

Run from private/oro with CPython 3.12. The second command takes the four local paid directories in chronological order.

```bash
B=forks/fork_2/analysis/v28-plan
python3 -IB "$B/authority-Codex.py"
python3 -IB "$B/authority-exposure-Codex.py" ../../local-runs/fork2-v{24,25,26,27}-2026-12-17/paid
```

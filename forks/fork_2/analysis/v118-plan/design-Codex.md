# Selection tests and dependencies for train v118

[Reviewed failures](review-Codex.md) · [Decision](../../update-plan-agent-v118-Codex-2026-12-22.md) · [Exact proposals](trials-Codex.py) · [Coverage](coverage-Codex.tsv) · [Evidence guide](README-Codex.md)

## Which changes belong together

The first repair treats a product requirement and the subsequent instruction as two clauses with separate consumers. The second keeps an existing payment wait or edit pause across certain buyer messages. They meet at `mandate` and `note_reply`. The proposed source changes three methods after sharing immutable values. The trial leaves product selection, price evaluation, safety checks, store transport, prompts, tool schemas, model selection and public interfaces in place.

### Read only the part needed for a property

In [read_items](../../agent_v117.py#L2805), preserve `brief` and the full `self.request`. Use the existing case-insensitive substitution helper on the string supplied to one full match. Remove just a terminal wait for approval, permission or consent, or a terminal payment prohibition optionally preceded by a request to leave the cart or basket alone. The narrow suffix keeps sentence order and punctuation significant. The field key and value still come from the original guarded grammar. Preserve the existing one-item, missing-property, known-name, no-lookups, no-wishes, numeric unit, ambiguity and negative-word checks. Only append a recovered property to the specific item's `musts` list. Keep the existing `merge_twins` and mapping of earlier references intact.

In [request_scope](../../agent_v117.py#L2975), recognize a buy or order head with one requested item followed by one simple key, colon and token. The added alternative requires `not revised`. Reuse the escaped `goods` pattern and validation of all counts and names. Do not clear an older restriction on this path. The permission parser can now see later sentences even when the brief already contains the property. Its result can still be empty. `no_edit` combined with a hold yields a stop. A payment wait on its own still permits preparation. Repeated conditions, unknown syntax, multiple lines, “I have changed my mind” and separate price parsing need their own evidence. The two grammars differ intentionally. Numeric units can be recovered by the original property grammar without qualifying for the new single-token scope alternative.

The 48 [controlled model briefs](extraction-Codex.json) improve from 21 to 24 exact results, without losing any successful brief. All 144 original seller decisions remain. Of 36 potentially ambiguous instructions, only three explicit cancellations change and all three go from empty scope to stop. Taking just the first sentence instead changes 21 of these 36 and keeps only 120 of 144 seller decisions. A separate intervention that truncates the text seen by the permission parser creates four new wrong payments on the 80 visits. Passing the same shortened text to every consumer is unsafe.

### Preserve authority only where it already exists

The words trial modifies [note_reply](../../agent_v117.py#L7931). The same helper `fm` performs full matches over normalized `msg`. The name branch accepts one additional single-token speaker while excluding first and second person pronouns and “please”. A limited negative ending can follow a sentence or a comma. The speech pattern also feeds the branch that keeps an existing pause. A second change handles limited thanks and a delivery-day question inside that branch. It cannot initiate a new pause. A third change carries an existing replacement wait over explicit indecision, objection or “not yet” only when the exact cart and previous-turn checks pass. A report followed by an explicit first-person grant must remain eligible for that grant. Positive permission is unchanged. This design does not generalize to every past tense, quoted answer, arbitrary language or intervening task.

| Value | Writers and readers | Invariant and evidence |
|---|---|---|
| `text, sent, number, reply, raw, bd, who, nd, dp, bad, field, txt, reply_failed` | `send`, `spoken`, envelope traversal and `note_reply`, then `offer_choices`, `reply_holds`, `tell_total`, `gap_state` | Failed transport and third parties cannot grant a purchase. Test repeated messages, a valid later buyer and mixed roles. Keep the message count even on failure. |
| `tn, ev, ask, src, tp, q, sc, eligible, process, lim, pc, ok, pay, marked` | Prior state plus `order_question` and `record_spending` feed the reply branches. | The current turn is post-increment. Empty and invalid never become a valid numeric term. A buyer source alone cannot authorize an arbitrary tool. The broad fallback failed the revision tests. |
| `msg, reported, ban, req, pr, lit, printed, copy_left, tag_left, print_turn` | Customer text and prior questions define the literal count, reporter, scope and any earlier hold. | Preserve explicit overrides and copied text. Failed delivery cannot consume a new permission. Do not extend a literal marker over an arbitrary old grant. See the [192 delayed controls](final/late-Codex.json). |
| `swap_at, waived_swap, grant_note, resumed_at, cart_at, cart_seen_at, delivery_turn, delivery_term` | The reply method and its local helpers exchange turn and revision data with `CartLines.note_cart`. `whole_cart` and `purchase_hold` consume the wait. | Optional lookup may be absent. Match cart revision as well as turn. Never use a grant for a prior quote to spend more. The 488 timed histories keep the previously accepted line. |
| `pay_term, price_hold, scheduled_cap, duty_limit, total_due, free_due, held_grant` | `read_budget`, `record_spending`, `note_reply` and `offer_choices` interact with `spending_hold`, `reply_holds`, `tell_total`, `whole_cart` and `purchase_hold`. | A numeric pair contains an amount in US cents and a strictness flag. Zero, absent, exclusive, inclusive and stale terms require different handling. Keep term recovery separate from general grant recognition. |
| `cancelled_order, cart_pause, cart_cancelled, mandate, checkout_pending, pending_write` | `note_reply`, `note_cart`, `checkout_observed`, `read_request`, `offer_choices` and `tell_total` affect the next dispatch. | A cancellation is text, an edit pause is Boolean, and the mandate has multiple states. Recheck both the first prohibited write and any later checkout. Check missing preparation on an already failed order too. |
| `rows, full, rows_rev, owners_seen, adopted, items, item.musts, became, bound` | `absorb`, `adopt_labels`, `owner_of`, `cart_account`, `items_of_brief`, `bind_fits` and `needs_now` feed item and property checks. | A missing seller fact is unknown. A list mutation can leave the same object and length with a different owner. Use complete and sparse evidence and compare the cached owner to recomputation. |

The [static dependency slices](dependencies-Codex.json.xz) include the complete direct reader and writer sets for those groups. The [paired traces](final/trace-pairs-Codex.json.xz) include 922 paired histories with 3,318 replies per program, local variables, state transitions, call nesting and actual arguments. A slice represents possible use. The instrumented visits identify which consumers were reached.

## Controlled comparisons

Each temporary program has a full 3,688-visit comparison and a separate 3,080-revision comparison. The first six text and structure trials have no effect on the main dialogue fixture's simple product heads. Their evidence comes from the controlled omissions and full cart and payment tests. The frozen control has 256 wrong payments, 184 wrong edits and 112 misses. Errors can overlap.

| Program | Bytes | Correct | Wrong payments / edits / misses | Selection evidence |
|---|---:|---:|---:|---|
| base | 899,984 | 3,200 | 256 / 184 / 112 | Frozen control |
| compact | 899,247 | 3,200 | 256 / 184 / 112 | All main observations unchanged |
| attr / cut | 899,370 / 899,262 | 3,200 | 256 / 184 / 112 | Only the bounded suffix preserves the seller checks |
| scope / opening | 899,338 / 899,327 | 3,200 | 256 / 184 / 112 | On the 80 controls, scope reaches 56 and opening 48 |
| procedure / goods / scoped | 899,418 / 899,541 / 899,461 | 3,200 | 256 / 184 / 112 | The opening change adds no observed benefit over scope plus attribute |
| report | 899,329 | 3,320 | 144 / 176 / 112 | 120 complete gains |
| pause | 899,304 | 3,248 | 256 / 136 / 112 | 48 complete gains |
| uncertain | 899,355 | 3,232 | 224 / 184 / 112 | 32 complete gains |
| words | 899,494 | 3,408 | 104 / 128 / 112 | Eight gains beyond the three separate totals |
| default | 899,238 | 3,032 | 144 / 184 / 392 | 336 lost successes, 56 new wrong payments and 224 lost revision outcomes |
| stop | 899,252 | 3,280 | 208 / 112 / 128 | 16 lost successes and 24 new error histories. Eight more losses in the separate later-timing panel |
| write | 899,317 | 3,248 | 256 / 136 / 112 | Eight new preparation failures in copied text |
| gap | 899,333 | 3,216 | 240 / 168 / 112 | Fails eight restart controls after a new grant |
| literal | 899,271 | 3,232 | 256 / 184 / 80 | 24 extra edits on the main panel and eight new wrong payments under repricing |
| reply / joint / restrict / simple | 899,564 / 899,858 / 899,735 / 899,655 | 3,456 | 104 / 80 / 112 | Each adds eight errors. The required preparation disappears even when the order was already missed |
| safe | 899,788 | 3,408 | 104 / 128 / 112 | Same main observations as the selection with one extra method changed |
| [narrow](narrow-visits-Codex.json) | **899,708** | **3,408** | **104 / 128 / 112** | Selected for implementation and repeat evaluation |

The [original revision panel](narrow-revisions-Codex.json) retains 3,040 correct and 40 misses with unchanged observations on the selected source. The only program to change this panel is `default`, with 688 changed observations. On the main visits the selection removes 152 payments and 56 edit histories. A further 40 visits have a state-only difference. Steps go from 22,508 to 22,424. No case incurs a new error, extra read, edit, step, cost, changed customer contact, changed model request or unfinished ending. [Chronology](final/timing-Codex.json) preserves 436 of 488. [Later questions](final/later-Codex.json) improve from 52 to 68 of 112. The [extra 192 visits](final/late-Codex.json) improve from 80 to 104, with 56 wrong payments, 32 wrong edits and 16 misses left. That file uses the original runner's `foil` loader key for the additional aquarium scripts. The agent sees the supplied shop and tools only.

## Why the remaining fixes are separate

The following diagnostic interventions run on clones in memory. They are evidence about the mechanism and have no authority to alter the frozen source.

| Intervention on 256 dialogue and property visits | Correct | Wrong payments | Wrong edits | Other cost or loss relative to the selection |
|---|---:|---:|---:|---|
| [Selected source](final/channels-Codex.json) | 76 | 92 | 128 | Control |
| Separate conditional price view | 84 | 78 | 128 | Does not repair seller proof |
| Keep a wait until a narrow explicit grant | 112 | 44 | 128 | Disqualified on independent approvals |
| Stop edits for recorded cancellation | 92 | 92 | 112 | Still risks copied text and resumption |
| Combine these three | 136 | 30 | 112 | Inherits the grant regression |
| Demand existing positive proof before editing | 164 | 34 | 16 | 32 lost successes, 50 missing preparations and 14 missed orders |
| Read once before a positive edit if possible | 188 | 56 | 20 | 116 histories with extra reads, 58 with extra steps |
| Combine reading with all three controls | 236 | 12 | 12 | 108 histories with extra reads and 54 with extra steps |

Even the last row leaves 20 failed histories, including copied messages and a missing requirement when the cap follows the wait. Its read assumes a particular identifier and detail schema. It does not account for every tool alias, invalid observation, unknown price or exhausted budget. On the simpler 80-visit panel reading reaches 80/80, with extra reads in 24 and extra steps in 12. Requiring existing proof without reading loses four valid purchases. These measurements justify a separate proof experiment, with a fallback that preserves enough steps for termination and never treats failure to read as seller confirmation.

The [independent approval test](final/confirmation-Codex.json) holds inventory and price fixed. The proposed restrictive renewal filter appears to protect all 56 previous violations. It simultaneously rejects 56 legitimate grants, leaving 72/128 correct overall. The [152 compound cases](duties-Codex.json) give a second warning. Supplying the cap increases correctness from 118 to 124, reduces wrong payments from 11 to five and increases local model activity on six histories. Normalizing the verb alone causes 22 new wrong payments. Combining both raises correctness to 120 yet introduces ten wrong payments. Neither overall success nor a reduced charge count can certify the absence of regressions.

See the [plan](../../update-plan-agent-v118-Codex-2026-12-22.md) for staging, acceptance and rollback. The unresolved seller, authority, ownership and price mechanisms need separate controlled trials before they can be added.

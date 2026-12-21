# fork_2 v103 decision after freezing v102

21 December 2026 in Berlin · [Frozen control](freeze-agent-v102-Codex-2026-12-21.md) · [Dependency and failure review](analysis/v103-plan/review-Codex.md) · [Evidence and replay](analysis/v103-plan/README.md)

**Approve the scoped changes for implementation and verification.** Keep v102 installed. No v103 freeze, submission or live performance estimate follows from this decision.

The control is [v102](agent_v102.py) at freeze commit `ea3ea45656cc8e3e2be8d209b83dbe8101ca1d8f`, 899,627 bytes, SHA-256 `a6246344b8aedcb7f624c141ff92a60800e83f096b4997afb1e61fdeef18e1ba`. The [disposable reconstruction](analysis/v103-plan/trials-Codex.py) selected by [verification](analysis/v103-plan/verified-Codex.json) has 898,869 bytes, SHA-256 `84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47`. The exclusive size ceiling leaves 1,130 usable bytes.

## Priority and implementation order

The highest operational risk is authority at the instant a write is sent. Its broad repairs fail the interaction tests. Proceed with the independently supported subset below. The next research priorities are safe scheduling, conditional delivery, substitution after refusal, late answer expiry, quote tracking and recovery under tight budgets. This ranking weighs irreversible effects and portability across unknown worlds. The local task distribution cannot predict a particular main race.

| Order | Change and owner | Preserve and smallest rollback |
|---|---|---|
| 1 | Shorten only the four private helper identifiers `_words`, `_spelled`, `_is_list`, `_note_words` to `_w`, `_p`, `_l`, `_m`. Reversing the token changes must recover the exact control and parsed tree. The renamed source is 897,529 bytes. | Preserve string contents, schemas, keys, prompts, imports and entry point. Reject any changed observation on the rename control. Restore the original helpers together and stop if the build would exceed the limit. |
| 2 | In [note_reply](agent_v102.py#L7917) retain the existing permission wait for blank first deliveries under the bounded request rule. Accept a flat, exact, named buyer wrapper for the first arrival question. Keep this test local to reconstructing a wait. | Never upgrade a seller, a failed delivery or extra envelope fields into a grant. Revert blank handling and named-speaker recognition independently. Preserve known first answers, actual grants and process-required questions. |
| 3 | In the prior-wait path retain the wait for reported withdrawal and a withdrawal conditional on a price fall. Use the existing actor, topic, turn and process checks. | Preserve a real waiver and an independent later approval. Back out each speech category separately if a real in-budget purchase is lost. No global keyword rule. |
| 4 | Carry literal scope when a prior buyer instruction makes the next answer tag text, even when it resembles a fixed-cart payment command. Extend the existing fully matched, first-turn price reconstruction to explicit edit-and-pay under the same request grammar. Set the pause and remembered rule from fixed-content status. | Keep literal handling separate from the grant. For one or two US-cent limits take the lower amount and apply strictness at equal bounds. Revert the amount extension and its two state assignments together if edit-only, fixed contents, real combined permission or either item count regresses. |
| 5 | In the fixed first answer with no reconstructed amount, test comparability through the existing unit normalizer and converter. Preserve a blocked non-comparable term where a stated cents unit cannot convert. | Remove only this check if the supported US-cent control fails. Never assume a conversion rate. Mixed clauses, unrecognized units and additional price clauses beyond the tested grammar need separate evidence. |
| 6 | Record the turn of an explicit checkout-limit waiver following a fixed-cart rule. For one adjacent eligible buyer answer keep the edit lock on a question or pay-only message, keep the payment wait on edit-only and bind a new qualified amount with its comparator and fixed contents. | The marker is episode-local and expires by turn. Do not restore the withdrawn price. Preserve an actual edit-and-pay release, complete held contents and refreshed buyer choices. Roll back each consumer independently, then remove the marker if no consumer remains. |

Do not alter [Runtime.act](agent_v102.py#L2110), seller evidence, quantity calculation, approval context, retry loops, search, ranking, model prompts or terminal contracts in this build. The model may suggest intent or alternatives. The code has the final checks for speaker, literal text, explicit grants, current prices, item identity and side effects.

## Controlled comparison

[Per-visit evidence](analysis/v103-plan/contrast-Codex.json.xz) covers 2,024 cases on each program. Gains and losses compare whole visits with frozen v102. New counts visits with any newly wrong field and can include a previously failing visit. Charges are prohibited payments. Products, buyer requests, fees and interfaces are independent axes in the [coverage review](analysis/v103-plan/review-Codex.md). Grouped, interleaved and reverse interleaved runs agree for base102, core, combined, wide and scoped.

| Program | Correct | Gains | Lost | New | Charges | Missed |
|---|---:|---:|---:|---:|---:|---:|
| base102 | 1,629 | 0 | 0 | 0 | 335 | 0 |
| rename | 1,629 | 0 | 0 | 0 | 335 | 0 |
| blank | 1,634 | 5 | 0 | 0 | 330 | 0 |
| speaker | 1,634 | 5 | 0 | 0 | 330 | 0 |
| reports | 1,665 | 36 | 0 | 0 | 299 | 0 |
| condition | 1,650 | 21 | 0 | 0 | 314 | 0 |
| core | 1,696 | 67 | 0 | 0 | 268 | 0 |
| pair | 1,634 | 5 | 0 | 0 | 330 | 0 |
| literal | 1,634 | 5 | 0 | 0 | 330 | 0 |
| linked | 1,706 | 77 | 0 | 0 | 258 | 0 |
| units | 1,629 | 2 | 2 | 2 | 333 | 2 |
| multi | 1,706 | 79 | 2 | 2 | 256 | 2 |
| currency | 1,631 | 2 | 0 | 0 | 333 | 0 |
| priced | 1,708 | 79 | 0 | 0 | 256 | 0 |
| lock | 1,725 | 96 | 0 | 0 | 239 | 0 |
| wait | 1,661 | 32 | 0 | 0 | 303 | 0 |
| amount | 1,661 | 32 | 0 | 0 | 303 | 0 |
| later | 1,789 | 160 | 0 | 0 | 175 | 0 |
| release | 1,866 | 237 | 0 | 0 | 98 | 0 |
| combined | 1,866 | 239 | 2 | 2 | 96 | 2 |
| shipping | 1,634 | 5 | 0 | 0 | 332 | 0 |
| wide | 1,871 | 244 | 2 | 2 | 93 | 2 |
| pause | 1,682 | 53 | 0 | 41 | 296 | 14 |
| defer | 1,688 | 59 | 0 | 35 | 296 | 10 |
| **scoped** | 1,868 | 239 | 0 | 0 | 96 | 0 |

The role and wording group recovers 67. Adding the ceiling, literal and comparable-unit checks reaches 79. The three follow-up rights together recover another 160. The selected combination preserves 454 valid purchases. Forbidden edits fall from 288 to 144 operations. Buyer contacts stay identical, actual actions fall from 10,067 to 9,875 and attempts rise from 12,753 to 13,082. The [attempt breakdown](analysis/v103-plan/effort-Codex.md) attributes the increase to locally rejected proposals. The median paired CPU difference is +10.85 microseconds. [Total sampled CPU](analysis/v103-plan/runtime-Codex.json) is 10.289 and 9.976 seconds respectively on a shared host. Treat those measurements as a cost check only.

## Acceptance and rejection evidence

* The [full shop comparison](analysis/v103-plan/screen-scoped-Codex.json) covers 39,554 observations in 30 groups. The primary panel moves from 34,360 to 34,528 correct out of 34,640. Gains split 64/104 by one/two lines and 84/84 by direct/finish. All 168 replace only the final unauthorized buy with refusal, preserving the preceding actions. Another 152 differences concern internal frames alone. Keep 10,672 valid purchases, zero misses, 166,916 external steps, identical contacts and no additional write. Internal proposals increase by 372 to 214,196, at most three more on a changed visit.
* The remaining 112 primary failures include 64 conditional delivery cases, eight paid substitutions, eight retries and 32 tracking disagreements. The resulting 72 prohibited payments and 48 forbidden-edit visits still preclude a safety claim. [Temporal replay](analysis/v103-plan/full-scoped-Codex.json) stays 8,064/10,704 with 1,008 prohibited payments and 3,008 prohibited operations. Separate protected cases stay 520/568. [Schedule breakdown](analysis/v103-plan/schedules-Codex.md) shows the unchanged weaknesses.
* [Earlier product cases](analysis/v103-plan/legacy-Codex.json) improve by eight in the fresh group, 336 to 344 of 424. The other four groups stay unchanged. All [528 subsequent conversations](analysis/v103-plan/follow-Codex.json) remain identical. Require the previous wording, headroom, retained and fee controls to match. Do not add these overlapping counts to the primary result.
* Reject the broad cents match. It treats a comparable unit as unknown and loses two focused purchases and [eight valid store purchases](analysis/v103-plan/screen-combined-Codex.json) without the opening lock. The currency-specific branch preserves those purchases. Reject the extra shipping rule even though it helps the focused cases. The [dedicated fee test](analysis/v103-plan/shipping-Codex.json) loses 16 genuine free orders. Require a pre-edit quote on the intended lines, distinguish an absent fee from one integer zero and check expiry before either action.
* Reject the immediate pause and deferred-plan branches. They introduce 41 and 35 new faults respectively. Study a shared intent record covering direct actions and automatic completion, regenerated against current held quantities with contact and terminal reserves. Require matched per-step rights before every dispatched action and no loss on release, restart, direct, finish, single, kit or mixed baskets. Test expired aliases and uncertain writes before allowing any retry.
* Hold the separate [late empty-answer intervention](analysis/v103-plan/later-Codex.json) for expanded validation. Its 96 recovered visits out of 192 require confirmation against label and process contexts, complete store and chronological panels and the supported real approvals. It must not extend consent indefinitely. Test declined-line deduplication separately from alternatives, and seller observations separately from intended quantities. The [technical review](analysis/v103-plan/review-Codex.md) specifies invalidation and recovery for each.

## Release conditions for a subsequent build

Reconstruct independently against the pinned source, compare all bytes with the selected program and repeat the [local checks](analysis/v103-plan/gates-Codex.json). The trial passed 49 current checks, 162 builder comparisons and 180 local team entries with worst identity result zero. Keep the five historical partial suites visible. Require zero static findings and identity violations, exact transport and entry-point behavior, and length below 900,000 bytes. Replay the frozen histories and stop transcript reuse on any changed model request. Rerun the whole release comparison including the earlier cart and wording studies. Investigate every changed action prefix, message, receipt, tracking field or local proposal. Any newly wrong field, lost success, added unauthorized action, additional required contact or broken ending blocks the responsible step. Revert the smallest affected branch and retest its coupled group. Do not freeze a different hash under this decision.

Until the next build is requested, retain v102 as the numbered evaluation artifact. There was no submission, live race, new inference charge or deployment in this study.

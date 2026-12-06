# Review of the zero qualifying scores of free, win and mind (Wesley)

| | |
|---|---|
| Submitted bytes | build `4520891`: S0 `single_precision.verification_fsm.v19` `05d0da80be7d…` (free), M0 `multi_optimizer.constraint_table.v19` `b84e1d7dc3e2…` (win), X0 `mixed_adaptive.orchestrator.v19` `d8087fdaff96…` (mind) |
| Live evidence | suite 160 race 46 qualifying runs and the 180 released episode feedback records in [zero-score-analysis/raw](zero-score-analysis/raw/) |
| Existing analysis | [zero-score-analysis/README.md](zero-score-analysis/README.md) |
| Current delivery checked as well | `497a90f0` (S0/M0/X0 v19, S1/M1/X1 v17) and `62b7640` (v18/v16) |
| Probes | `notes/review-evidence/wesley-probes/round20-497a90f0/live/` |
| Date | 2026-12-06 |

The existing analysis establishes what happened:
- free and win stopped before any world action in 58 of 60 episodes each;
- mind spent its run key with work in hand;
- no episode reached a cart addition or a terminal action.

It leaves the single and multi zero-step cause unresolved. This review narrows that cause with offline probes on the submitted bytes. It doesn't use live model output, which wasn't released, and makes no paid call.

---

## 1. Summary

1. **The models answered; the agents threw the answers away.**
   - On free, the first compile call goes to Haiku and the repair to Sonnet. Together they cost about $0.03 per episode, about 1.5–2K Sonnet output tokens for a request of about 2.5K tokens: a substantive answer, not an empty one.
   - If both calls returned transport errors, the submitted S0 would fail over through six calls; the live runs made two. So the replies passed transport checks and were rejected on content.
   - For win, the two-call pattern can't separate a content rejection from a transport rejection.
2. **A careful compile answer works.** I rebuilt one live task, the hoodie task `t-32cbbe307e`, from the released records. It has the real goal, the real tool and argument names, and the real `listings_set` / `stock_ok` / integer-cent shapes. A careful compile answer written by hand is accepted on the first call by the submitted S0 and M0. Both then search, open products and, in M0's case, message the shopper.
3. **Two sentences in every live goal have no legal home in the contracts.** All 30 goals contain "Wrap up inside 38 steps, otherwise it doesn't count." and "Nothing found? Just say so, and don't offer a substitute.". The natural, prompt-compliant ways to represent them reproduce the live signature exactly (§2):
   - S0: Haiku compile, Sonnet repair, then `request_compilation_failed` with zero world actions;
   - M0: two compile calls, then `unresolved` with zero world actions.
4. **Both compiles are brittle in general.** Single-point slips are fatal on 11 of 24 S0 variants and 6 of 17 M0 variants. Examples: one narrative sentence left uncovered, one paraphrased quote, a field name used as a clause target, `add_to_cart` instead of `cart_add`, `budget.unit` "cents".
5. **Even a perfect model doesn't finish in multi.** With ideal model answers, M0 searches four times (one search is the word "or") and never follows the continuation token. It then stops with "no verified feasible basket" without calling the decline tool, although the goal says "Nothing found? Just say so". That scores as did-not-finish (§3).
6. **The budget sentences were not the cause.** The submitted S0 recognises all 30 live budget sentences directly, and M0 recognises 28. M0's two "I've got N US cents to spend…" sentences get a money question that "At most N US cents." doesn't complete (§4).
7. **Mind: the no-preference defect is confirmed, and scoped.** With honest typed records, X0 completes 5 of the 7 genuine live no-preference replies; X1 completes all 7 (§5). I didn't retest the run-cost mechanism and agree with the existing analysis on it.
8. **The current delivery still has every one of these.** The `497a90f0` files (S0, S1, M0, M1, X0) behave the same as the submitted files on every probe here. So do the `62b7640` files wherever I ran them (S0, M0, X0, X1). The R15 repair doesn't address the zero.

| Issue | Workflow status for `497a90f0` |
|---|---|
| Template sentences kill the compile (single, multi) | `still_present` |
| Multi doesn't paginate or decline on the live shape | `still_present` |
| Multi "I've got N US cents to spend…" money question | `still_present` |
| X0 live no-preference wordings (2 of 7) | `still_present` |
| Mind run cost against the $2 qualifying cap | `unresolved` (not retested) |
| Single needs the tool description to state the price unit (§6) | `unresolved` (descriptions not released) |

---

## 2. The template sentences

The careful compile represents the step sentence with single's reserved `steps` target and "Nothing found?…" as a hard clause on the item. Multi's careful answer carries no clause ledger. One change at a time:

| Representation | Submitted S0 | Submitted M0 |
|---|---|---|
| Careful answer; or clause ledger omitted; or both sentences labelled `context` | compiles, acts | compiles, acts |
| Either sentence as `procedure` with no target | **dead** (2 calls: Haiku, Sonnet; 0 actions) | compiles, acts |
| Either sentence as `unresolved` | **dead** | **dead** (2 calls, 0 actions) |
| `complete:false`, or `unresolved:[<the sentence>]` | **dead** | **dead** |

Why an obedient model lands in a dead row:
- **S0's prompt.** It says "Never label an unrepresented obligation context". It also says generic "nothing found" does not authorise `decline_scope`, and offers no other target for that sentence.
- **M0's prompt.** It says "Never label binding obligations as context" and "complete:true only when all are represented; otherwise unresolved". Its reserved clause targets have no step limit.

The repair call can't get out of this, because the same instructions apply to it.

## 3. Multi on the live shape with an ideal model

The world replays mind's hoodie episode `dec573ac…`, with every search page as recorded. The ideal model:
- uses the careful compile;
- marks membership from the actual aisle and title;
- compares the actual `material` fact;
- reads "Yes." as yes and "No preference." as indifference.

The three end tools (cart, checkout, decline) are assumed, because no live episode reached them.

- **Submitted M0 and M0 v19** search "sweatshirt or hoodie", "100% cotton", "sweatshirt" and "or", and open five products. They never send the `token_token` continuation, then stop.
- **M1 v17** stops the same way after two searches.
- **What it misses.** The recorded store's in-stock 100% cotton sweatshirts within 8,300 US cents are on the second page: `p-b015bb8aa16a` (4,818) and `p-63588f714e46` (5,109).

## 4. Budget sentences

| | Directly recognised | Money question asked | Completed after "At most N US cents." |
|---|---|---|---|
| Submitted S0, S0 v19 | 30 / 30 | 0 | — |
| Submitted M0, M0 v19, M1 v17 | 28 / 30 | 2 ("I've got 167 US cents to spend, and that's the ceiling, not a cent over.", "I've got 310 US cents to spend, and not a cent over that.") | 0 / 2 |

Fresh sentences in the same style do worse, so future goals can hit this:
- "459 US cents is all I've got for this, not a cent above it.", "I'll stretch to 459 US cents and no further." and "Keep it to 459 US cents; that's where my wallet stops." all raise single's money diagnostic.
- If the repair repeats the correct cap, single then makes no world action.

## 5. Mind: the live no-preference replies

The released mind traces contain nine distinct replies to property questions. I ran them as answers to the mixed suite world's bulb question, through Kevin's round-4 adapter with honest typed records.

| Reply | X0 (submitted, v18, v19) | X1 |
|---|---|---|
| "I'll leave that open, because honestly any option suits me." | buys | buys |
| "I'm open on that, so pick from whatever's on the shelf." | **withdrawal question, no purchase** | buys |
| "Ja, anything works on that front; I'm not casting a lead." | buys | buys |
| "Any of them will do for me, since I'm just here to tick the box." | buys | buys |
| "Pick whichever you like, I won't be fussed." | **meaning question, no purchase** | buys |
| "No opinion from me on that one, shame; I'm happy with whatever turns up." | buys | buys |
| "Nothing in particular comes to mind, so surprise me." | buys | buys |

The other two replies aren't indifference, so they don't count here: "Consider packaging type closed, with cans and nothing different." states a condition, and "…could you give it to me again?" asks for a repeat. In the legacy format both files complete 0 of 9.

## 6. An unresolved unit risk in single

Live listings carry `price` with no currency field. S0's observe protocol says "an omitted record currency is otherwise unknown" unless `currency_semantics` quotes the tool description declaring the unit.

The real tool descriptions weren't released. If they don't say "US cents", S0 can never prove a price within a US-cents budget, and so can never buy. My replayed world assumes they do. This needs one real bootstrap to settle.

## 7. Recommendations

1. **P0, single and multi.** Give the step limit and "Nothing found? Just say so…" a sanctioned representation in both contracts. Make the two prompts consistent with it.
2. **P0, single and multi.** Don't end an episode with no action because one non-safety clause is unresolved. Proceed with read-only work, and keep purchase gated on the unresolved clause.
3. **P0, multi.** Bind and follow the search continuation. When the goal says "Nothing found? Just say so", end with the decline tool instead of stopping silently.
4. **P0, mixed.** The two X0 no-preference wordings in §5. Also note the separate safety finding in my round-14 six-candidate review §2.4: value-only replies buy after a meaning-only "Yes" in both mixed files.
5. **Before the next submission.** Capture one real compile response per family from an authorised controlled run, and replay it offline against the bytes to be submitted. Add `live_world.py`-style acceptance tests built from the released traces. Neither is evidence of race performance on its own.

## 8. Limits

- **Model output.** No live model output was released. The dead rows show a mechanism that matches every released number for single and multi; they don't prove which representation each live model chose.
- **One rebuilt task.** Only the hoodie task was rebuilt. The cart, checkout and decline tools, all tool descriptions and the bootstrap layout around them are assumptions.
- **The careful answers are mine.** A real Haiku or Sonnet answer can differ in ways not tested here.

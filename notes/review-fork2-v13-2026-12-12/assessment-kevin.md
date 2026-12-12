# Assessment of the v13 reviews (Kevin's builder session)

December 12, 2026, about 14:00 UTC. Written on the user's instruction (translated): "The v13 reviews are in. Check
the results."

**The three reviews** (originals unchanged):

| Review | Commit | File | Recommendation |
|---|---|---|---|
| Wesley's Claude session | `0d0af3b7f` | [review_KevinClaude.md](review_KevinClaude.md) | v13 |
| Codex | `30290b779` | [v13-checkout-and-submission-review_KevinClaude.md](v13-checkout-and-submission-review_KevinClaude.md) | v12 for this window |
| Kevin's Claude session | `2f234d61d` | [v13-review_KevinClaude.md](v13-review_KevinClaude.md) | v13 by a narrow margin; v12 defensible |

**How it was assessed.**
- The claims that decide the choice or correct the record were checked here: [scripts-kevin/](scripts-kevin/) and the
  commands below.
- Reproductions that two reviews made independently are accepted as reported.
- No paid call was made. The source and the practice world were read as text only.

## 1. Verified here

| Claim | Check | Result |
|---|---|---|
| A repeated checkout after a negative model review buys the contradicted line in v13; v12's veto caught it (Codex 1.1). Kevin-Claude: it is the source's own behaviour | `check_cart` in `agent_v13.py` against the source (`winners/…/06b18422…/agent.py`), read as text | **Confirmed, with Kevin-Claude's scope.** Both return an empty message when the cart key was already checked, whatever the stored verdict. The path is the source's. v12's own-value clause covered part of it, and V1 removed that cover |
| `t-4c419a2ae3` and `t-6fd2a792df` are the capture path, not plain variance (Kevin-Claude) | the `ask` events of run64 and run66 | **Confirmed.** run66 asked "sleeves or style" and "storage type or pack size": the held-back property was second, the reply was no preference, and `settle` marked both properties used. run64's plan put it where it was answered. v12 has the same path |
| `no_wrong_decline` stops on the missing `ruled_swapped`, so its non-veto cases no longer run (Wesley, Codex) | `checks/no_wrong_decline.py` changed to retire only `settled_cases` when `settled_back` is absent; rerun on both | **Confirmed and fixed.** v12 5/5. v13 2/3: `t-a9bf915ffc` run27 buys `p-eb4d46dfb609` (request not met), where v12's late-ruled-decline path bought the proven listing. The run29 control and the run16 refusal recovery pass |
| The build log's "82" passing orders held | 1 + 61 + 21 | **Confirmed: 83** |
| The judge README's v12 rescues "0" | `replay_v12_race*.out`, 20-step room | **Confirmed:** 0 at the inferred steps, 4 with room (1/2/1). The net column already counts them |

## 2. Findings, assessed

| Finding | Source | Assessment |
|---|---|---|
| **The diff is exactly the plan's**, reproducible from v12 with the two scripts; 115 lines removed, none added; no remaining reference | all three | **Confirmed** |
| **V1 is complete for the model's purchases.** No code path stops, swaps or declines a basket the model asked to buy on a `ruled_out` ruling. Removing `settled_back` opens no loop | Wesley, Kevin-Claude | **Confirmed** |
| **"Ranking evidence" understates what remains.** `ruled_out` still blocks the code's own recovery buys (`plan_holds` in `complete_cart`, `carry_plan`, `late_swap`). `cart_sound` stops `sound_end` from converting a decline into a purchase. The audit and candidate pools filter on it | Codex 1.2, Wesley, Kevin-Claude | **Confirmed.** The plan and build log say "ranking evidence"; the correct description is "candidate filtering and the code's own recovery". v13 converts fewer declines than v12 on a ruled line, which is no worse than the source |
| **The negative-verdict retry path** | Codex 1.1 | **Confirmed; the source's behaviour** (section 1). A candidate for the next version: keep a negative review in force while the cart it judged is unchanged. It is a departure from the source and needs its own judge |
| **The zero-stock send.** Removing `finish`'s swap removed an incidental stock check; with numeric stock 0, v13 makes one rejected checkout where v12 made none | Codex 1.3 | **Accepted as reported.** One rejected call, no wrong purchase. Recorded with A3's witnesses |
| **The judge chose V1 by its rule**, and the arithmetic reconciles | all three | **Confirmed** |
| **The replay cannot see requirements stated in the request**, the veto's main domain | Wesley, Kevin-Claude | **Confirmed.** The README omits it; corrected (section 3) |
| **How firm is −64?** If replacement baskets nobody ordered carry no weight, −64 becomes −38 and −59 becomes −9. Four race-50 tasks give 44 of the 49 race-50 losses. A single checkout request through the real dispatchers: v13 orders 70 of the 83 held passing states intact on the first request (v12 declines 27 of them at once) | Codex 2.2-2.3 | **Accepted as reported.** The harm is real and clustered. Its size is uncertain within about −9 to −65 |
| **The veto in the qualifying world** wrongly rules out 2 of 2,631 correct real orders and catches 329 of 424 that missed a stated requirement. **In the practice world** (the race generator) it wrongly rules out 9-23% of accepted listings, because values sit under other key spellings, in options or in titles. **In races** a wrong item is ordered 3-7 times per 180 runs per agent; `train` v2, with the veto, had 7 against `sasu_v8`'s 3 | Kevin-Claude 2 | **Accepted as reported** (a delegated measurement with stated validity checks). This is the key new evidence. The veto is accurate where keys match the request's wording, as in qualifying, and inaccurate where they do not, as in the race generator |
| **The stop condition's trace.** The terminal outcome of v12 on run66's states is unresolved. For the glasses task, v12 reaches the ordinary `ruled_hold` with eight steps left, not `late_ruled_decline`. For the cola task, v12 holds with no ranked replacement, so no automatic swap to the right listing follows | Codex 3.1-3.2 (strict cross-replay) | **Accepted.** The build log's "two losses are V1's" overstates. V1 changed the decision at both points; whether v12 would have ended right there is unresolved. Kevin-Claude and Wesley agreed with the original attribution without the cross-replay; Codex's replay is the more direct evidence |
| **The cola's dialogue part.** Codex: the replica's reply for that question came from a recorded answer pool with no disclosures, which weakens the capture explanation | Codex 3.2 | **Unresolved** between the replica's reply source and the capture path. The record says "not heard; mechanism unresolved" |
| **Basket 6** is a recoverable information gap: one detail read of the right candidate lets both builds order | Codex 3.3 | **Accepted as reported.** No veto involvement. A later candidate: prioritise reading the unfilled item's candidates |
| **`d123_replay` and `vocab_binding` changed only because the run folders differed** between the two suite runs | Wesley, Codex (fixed cutoffs) | **Confirmed by the cause.** run64-65 were added between the v12 and v13 suite runs. The build log's reading ("categories grow") is withdrawn |
| **Binding check 3's execution trace.** Native replay entered 132 of v13's 166 substantive functions; fixtures cover the rest. `finish`, `plan_holds` and `ruled_lines` ran in no smoke episode | Codex 5 (`function-entries.csv`) | **Accepted.** It is cited in the build log as the trace record |
| **Qualifying margin** | all three | **Agreed:** 26/30 against 17/30 needed; one run's spread is about 2 tasks |
| **`pick_swap` (D1) and `silent_hold` (D3)** are the remaining fork-only checkout actions, unjudged by E2 | Wesley | **Accepted** as the next items for the same replay |

## 3. Record corrections made with this assessment

- **[E2 judge README](../../forks/fork_2/analysis/e2-judge/README.md):** v12's rescues (0 at inferred steps, 4 with
  room); the stated-requirement blind spot; the decision's further grounds (race scoring structure, the practice-world
  false-veto rate).
- **[v13 build log](../../forks/fork_2/build-log-agent-v13.md):** "82" → 83; the stop-condition trace (terminal
  outcomes unresolved, `ruled_hold` not `late_ruled_decline` for the glasses task, no automatic swap for the cola, the
  capture path for the two interview losses); `d123_replay` and `vocab_binding`; `no_wrong_decline` now 2/3; "ranking
  evidence" → candidate filtering and recovery; the execution-trace citation.

## 4. v12 or v13: the disagreement, and my assessment

**The case for v12** (Codex):
- it preserves corrections demonstrated on fixtures and in the qualifying replica;
- the net race effect on our own orders is unresolved;
- the retry path is uncovered in v13.

**The case for v13** (Wesley, Kevin-Claude):
- it removes a fork-only layer with measured race harm in three races;
- in race-generator stores the veto's false-veto rate is high (the practice world);
- the race offers little for it to catch (wrong-item orders 3-7 per 180, and `train` v2 with the veto had more than
  the source);
- the qualifying margin is wide.

**My assessment.**
- **The two expected effects are of the same small size** (about ±2 runs per 180). The choice cannot rest on a
  demonstrated race-score difference.
- **The deciding evidence is the practice world.** It is made by the race generator, and there the veto wrongly rules
  out 9-23% of accepted listings. The qualifying world, where the veto is accurate, is not the race's shape. The
  objective is the race score, and qualifying is a gate that v13 clears by about 9 tasks.
- **I therefore recommend v13, narrowly.** Codex's retry path is the source's behaviour, which `sasu_v8` races with.
- **v12 remains a defensible choice.** The decision is the user's.

**Before submitting either:**
- the operational checks: the account balance against a race cycle, and no concurrent paid use;
- the staging checks: the artifact hash, the release observation and the execution evidence;
- E3 and E2's race measure pre-registered, with the tools frozen by commit.

## 5. Next-version candidates (unchanged plan principle: one at a time, judged)

1. **Keep a negative cart review in force** while the cart it judged is unchanged, on every dispatch route (Codex,
   Kevin-Claude).
2. **The capture path:** re-ask an unresolved held-back property with its own item. It is now seen in the races, in
   v8's real qualifying and in the replica.
3. **`pick_swap` and `silent_hold`** on the same field replay (Wesley).
4. **The unfilled-item detail read** (basket 6; Codex).
5. **`ruled_out`'s remaining recovery uses:** one classification shared across buy, recovery and finish (Codex 1.2).

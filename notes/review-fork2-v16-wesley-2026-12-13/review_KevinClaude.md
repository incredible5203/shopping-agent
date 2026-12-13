# Review of fork_2 v16 (Claude review)

**Written.** December 13, 2026, about 10:25-11:20 UTC, revised after a fact-check about 11:35 UTC, by Wesley's Claude session (marked `_KevinClaude`). This
folder is separate because `notes/review-fork2-v16-2026-12-13/` holds Anthony's review.

**For.** The user, for the v15-or-v16 submission decision before race 53's qualifying closes at 19:00 UTC, and Kevin's
builder session. It answers the v16 build log's three questions.

**What was reviewed.**
- `forks/fork_2/agent_v16.py` (`18a691d7…`, 785,488 bytes, frozen) against `agent_v15.py` (`55c7c4ab…`) and the
  source, `control/agent_v8.py`.
- The [v16 plan](../../forks/fork_2/update-plan-agent-v16-2026-12-13.md), the
  [build log](../../forks/fork_2/build-log-agent-v16.md) and `analysis/v16-build/`.
- The smoke runs run74 and run75.
- The race-53 judge: [preregistration-race53.md](../../forks/fork_2/analysis/race53/preregistration-race53.md),
  `analysis/tools/g1_race_measures.py`, and the P2 instrument repairs of commit `21ac3ac9e`.
- The public harvests of races 49-52.

**How.** A review workflow ran four lenses, each checked by an adversarial verifier:
- D1-out in the code;
- the trade D1-out makes;
- the race-53 judge, the repaired instruments and the predictions;
- what is still wrong.

**A known bias, and how it was handled.** My v15 review recommended this change (R2). Each verifier was therefore told
to look for evidence of D1's value that cuts against removing it. That evidence is reported in section 4, and it
corrects parts of my v15 review (section 9).

**Records.** Only verified or corrected figures are used. Scripts and outputs are in [evidence_v16/](evidence_v16/),
one folder per lens plus its `-verify` folder. No paid call was made. The source was read as text only. Fork versions
were loaded with `-I -B`, and this review wrote no bytecode into the repo.

**The parallel reviews.**
- **Anthony's** [review_Anthony.md](../review-fork2-v16-2026-12-13/review_Anthony.md) recommends v16 with two
  conditions: the race-53 addendum, and a submission by about 14:00 UTC.
- **Kevin's Claude session's**
  [v16-review_KevinClaude.md](../review-fork2-v16-kevinclaude-2026-12-13/v16-review_KevinClaude.md) finds the trade
  right, and finds the decline fill as the endgame's second cause.

This review agrees on D1-out's scope, on v16 as the candidate, and on the decline fill. It adds three things:
- **The race-53 judge.** It is likely to stop on race 53's new tool names, and its E-3 is blind to the per-line form
  of the defect (section 6).
- **The trade.** A step-guarded D1 would beat D1-out on the replica, and both are about zero in races (section 4).
- **The source's own cheapest swap.** The source already has a disciplined code-made cheapest swap, so "the source has
  no such action" is inaccurate.

## 1. Summary

| Question | Answer |
|---|---|
| **Q1. D1-out's scope** | **Clean.** <ul><li>The diff has three hunks and 26 lines.</li><li>Only `Ending.pick_swap` goes, with its `@_soft` decorator, the `pick_swaps` state and its call in `buy_holds`. The decorator did not move onto `silent_on`.</li><li>The helpers it used keep live callers: `proven_candidates` (`silent_hold`, `proven_basket`), `others_cost` and `swap_line` (`silent_hold`), and `proven_refused`.</li><li>The gates pass on re-run (Jaccard 0.8198; team 0.0125; 158 substantive reachable changes).</li><li>Of the 46 checks, 41 are identical and the 5 that change are all `pick_swap` decisions.</li><li>Every cross-replay divergence starts at a `pick_swap` event.</li></ul> |
| **New errors or degraded functions** | **No observed defect.** One latent message defect becomes reachable (the second bullet). Side effects, none observed so far: <ul><li>`silent_hold` now acts first on cheapest-pick carts, where `pick_swap` used to pre-empt it.</li><li>On those carts `silent_hold` can now name a listing the store just refused, because `pick_swap`'s guard used to stop that.</li><li>`pick_swap`'s failed swap attempts no longer feed `proven_refused` (`silent_hold`'s, through `swap_line`, still do).</li><li>`pick_swap`'s advisory "Swap the line" branch is gone; it never fired in 41 recorded events.</li><li>The suite no longer exercises `swap_line`'s refusal and sold-out paths, which `silent_hold` still runs.</li></ul> |
| **Q2. The trade** | **Right by the project's rules, but closer than stated.** <ul><li>**In races** D1's net is about 0 ± 1 pass, for and against.</li><li>**On the replica** D1-out costs about 0.5 goals per 30-task run.</li><li>**A step guard** keeping enough steps for a refused finish (`tail()` + 6) would keep every judged rescue and block both recorded losses. It would beat D1-out on the replica and about equal it in races, where every kept-and-passed late swap sits under that guard.</li><li>**Why D1-out still wins:** no attributable race gain, simpler, source-ward, and the qualifying margin is 9 goals. The source already has the disciplined form, a cheapest swap made only after a refused checkout, with an independent check, checking out in the same handling.</li></ul> |
| **Q3. E-1 to E-3** | **Predicted for v16, race-52-like worlds:** E-1 0-2, E-2 0-1, frozen E-3 about 0-4 (report only). In race-50-like worlds frozen E-3 can still be about 3 (v0 had 3). **These counts can only falsify:** E-1 of 3 or more, E-2 of 2 or more, or a cheaper-swap-and-revert count above the race's field maximum. A low count cannot confirm D1-out, since v8, which had `pick_swap`, showed 0/0 in race 51. |
| **The race-53 judge** | **Not ready for race 53 as committed** (section 6). <ul><li>Finishing calls come from a name table. Every finishing tool name in races 50-52 was new against the earlier races read (6/6, 6/6, 4/4), so the script will almost surely exit 2 on race 53. A role-free rule (the last call of a placed run is a buy, of a declined run a refusal, with mode arguments split by value) reproduces the table on every call of races 49-52, with 0 disagreements.</li><li>Frozen E-3 is blind to the per-line form of the D1 signature.</li><li>Empty-cart writes are not read.</li><li>The no-`sasu_v8` fallback's median is not computed.</li><li>The shared-validator null is lenient by about 2 tasks.</li><li>The v16 addendum the plan requires does not exist.</li></ul> |
| **Still missing** | <ul><li>**The decline fill** (fork-only since v0) is the remaining endgame cause. On a late decline the fork can cart a listing that no record contradicts but none proves (`cart_stated_fits` uses `ranked_fits`; the source uses `stated_fit`). The model then empties the cart, the shopper's relaxation note follows, and no step is left. It is signature-linked to race 52's other two no-order runs. Source-ward fix: return the fill to `stated_fit`.</li><li>**The rest:** `PLAN` rule 2, F1's fallback, the key-name assumption, the source-shared settle and statement hold, the basket brief that misreads the cheapest rule, and the child-interpreter bytecode.</li><li>**199 fork-only items remain**, none with a demonstrated race gain.</li></ul> |
| **Recommendation** | <ul><li>**v16 is fit to race** and is the better candidate by a small margin. The decision is the user's.</li><li>**Before a v16 submission:** commit the dated addendum with the predictions above, and pre-declare the judge repairs, at least the role-free finishing rule (section 8, R1).</li><li>**v17:** return the decline fill to `stated_fit`.</li></ul> |

## 2. D1-out in the code (Q1)

**What changed** ([ast_diff.out](evidence_v16/d1-code/out/ast_diff.out)).
- **Definitions:** v15 has 1,199, v16 has 1,198. Only `Ending.pick_swap` is missing.
- **Changed functions:** `Ending._state` (the `pick_swaps` line) and `Loom.buy_holds` (`picked = self.silent_hold()`,
  `agent_v16.py:13564`).
- **Everything else:** no decorator list changed, and all 258 module-level statements are identical.
- **Orphans:** only `pick_swap` and `pick_swaps` lose every reference.
  - `proven_candidates` is still called from `silent_hold:12896` and `proven_basket:12914`.
  - `swap_line` is still called from `silent_hold:12898`.
  - No trace reader in the agent keys on `pick_swap`.

**The gates, re-run without writing `dist/`:**
- the build gate is ok, with structural Jaccard 0.8198 against `sasu_v8`;
- the team check is ok, at 0.0125;
- `source_similarity` gives 158 substantive reachable changes (v15: 159), none added but unreachable.

**The 46-check suite** classifies exactly as the build log does. The five changed checks are all `pick_swap`
decisions: `d123_replay`'s D1 rows, `no_wrong_decline`'s `t-a9bf915ffc`, `pick_code`, `review_v4_cases` f2 and
`review_v5_cases` B1/B6.

**Two record points:**
- **`d123_replay`'s new "D1 retired" branch** leaves every D2 and D3 row of each of v13-v16 as it was (v14, v15 and
  v16 are row-identical; v13 differs only by v14's own D3 change). But the check reads
  every replica run present, so it now also reads run74. v15's output today is 8 gains, not the recorded 7, and v16's
  is 178 retired, not 170.
- **The three suite cases that "change role"** (C5, C6, B6) tested shared machinery that `silent_hold` still uses:
  line ownership, a refused add, a listing that sells out on addition. Retargeted to `swap_line`, they pass on v15 and
  v16, 3 of 3. The suite should carry them that way.

**Cross-replay.** v15 replays its 36 episodes exactly. Under v16, run72 has 28 of 30 equal and run73 4 of 6, and every
divergence starts at v15's `pick_swap` event. Where `pick_swap` did not swap, its pre-swap reads are pure apart from
one memo, so removing it is neutral there.

## 3. What D1-out changes besides `pick_swap`

| Change | Effect | Weight |
|---|---|---|
| `silent_hold` now acts first on cheapest-pick carts (v15: `pick_swap() or silent_hold()`) | Where a line is silent on a requirement and 13 or more steps remain, v16 may spend up to 8 `value_search` steps plus a swap where v15 swapped directly | Noted; not measured |
| On a cheapest-pick cart, `silent_hold` can name a listing the store just refused ("swap the line for it"). On a sold-out-on-add reply it can leave that line in the cart, because `swap_line` adds before it drops | `pick_swap` used to try that listing first and its guard returned silently. For pick-any carts the gap is v15's too | **Newly reachable for cheapest picks; never observed** (0 `swap_refused` events). A one-line guard in `silent_hold` would close it |
| `pick_swap`'s failed swap attempts no longer add to `proven_refused` (`silent_hold`'s, through `swap_line`, still do) | `order_proven` and `proven_basket` read it on later refusal calls | Small |
| The advisory "Swap the line" hint is gone | It fired when a swap could not be executed. 0 of 41 recorded events | None observed |
| `silent_hold` keeps its executed swap | It runs only with `left() >= tail() + 12`, and `value_search` keeps `tail() + 8`, so a revert still leaves room. Locally 8 swaps through run75 (7 through run73), 7 of them on `t-a9bf915ffc`. One was undone by replacement (run67, `t-3553587b35`), so D3 shows the same two-decider conflict, rarely | Watch |

## 4. The trade (Q2)

### 4.1 D1's local value

**What `pick_swap` did across run40-run73** (v4-v15): it fired 41 times and moved the line every time.
- **9 judged rescues,** all on 2 tasks: `t-b47de9595e` 6, `t-32cbbe307e` 3.
- **5 probable rescues** on `t-a9bf915ffc`, whose old line is unjudged. Since v13 `silent_hold`, and in run74 the cart
  review, reach the same listing without D1.
- **2 neutral swaps** were kept.
- **24 swaps ended with the old line and no verdict change.** 16 of them are one basket artefact. In 40 of 44 basket
  runs the brief gave the sneakers item (`t-56b3551396`, no cheapest rule) the router goal's cheapest rule, and the
  model rightly undid the swap every time.
- **1 harm:** run69, basket 2, which the model then declined at the step limit.

**Expected replica cost of D1-out:** about 0.5 goals per 30-task subject-shopper run (roughly 0.2-1.0).
- It is probabilistic. On `t-b47de9595e` the model picks the correct cheaper listing itself in some runs (run72, and
  run75's basket 6).
- It is negligible against the qualifying gate: 26 observed against 17 needed.

**On the question of item kind.** In all 5 judged disputes between the model and the code about the kind of item, the
labels side with the code's store-category kind: the 4 jogger cases and the blouse. So "the proof ignores item kind"
is not a failing premise.

**What fails is the pair of assumptions** behind the design:
- a code-made change at checkout that keeps only `tail()` steps is free;
- the model keeps the change, even though the model or the cart review judges the same line differently. Neither of
  the two deciders defers to the other.

### 4.2 D1 in races

Race bodies do not show whether code or the model made a cart write, so every attribution below is by signature.

| | Race 50 (v0, no D1) | Race 51 (v8) | Race 52 (v13) |
|---|---|---|---|
| Kept cheaper swaps within 8 steps of the first finish, train vs `sasu_v8` | 22 vs 29 | 16 vs 18 | 11 vs 16 |
| Cheaper swaps later undone | 2 vs 5 | 2 vs 2 | **8 vs 1** (5 tasks against 1; task-level p = 0.21) |
| `not_the_best_option`, train − `sasu_v8` (field spread −9 to +6) | −1 | −4 | −2 |
| Runs with a kept cheaper swap under 13 steps left that passed, train vs `sasu_v8` (judge lens's reader; the trade lens's reader, last write within 3 steps of the first finish, gives race 52 6 vs 6) | 1 vs 2 | 1 vs 4 | 5 vs 1 |

- **Cost.** `t-2a1f5b1683` (2 runs, no order). Its D1 cost is 0-1: `sasu_v8`'s near-identical run swapped to the same
  pink planter by itself and failed `not_the_best_option`. `t-d2d6d53579` costs about 0.
- **Possible gain.** In `t-268da0f9b4` 5FRa6j, a single-write cheaper swap at step 42 with 4 steps left was kept, and
  the run passed. The sibling run reverted the same swap and failed `not_the_best_option`, and `sasu_v8` 5Et5W6 made
  the swap itself and passed. Kevin's Claude review names `t-5de32234d1` as another.
- **Net:** about 0 ± 1 pass. Any evidence for D1's value is weak and depends on the reader: 5 runs against 1 in race 52
  on the judge lens's reader, 6 against 6 on the trade lens's ([late_swaps.out](evidence_v16/trade-verify/out/late_swaps.out)).

### 4.3 The narrower alternative

Guard variants were evaluated on the recorded swaps
([guard_eval.out](evidence_v16/trade/out/guard_eval.out)), with steps left taken at the swap:

| Guard | Fires with | Judged rescues kept | Recorded losses blocked | Race-52 kept-and-passed late swaps still allowed ([late_swaps.out](evidence_v16/trade-verify/out/late_swaps.out)) |
|---|---|---|---|---|
| g3: `tail` + `gate_steps` + `hold_keep` | 6 or more left | 9/9 | run69 only (`t-2a1f` swapped with 6 left) | — |
| **g2: `tail` + 6** (2 swap writes + 2 revert writes + a view + a refused finish + the final finish) | 7 or more | **9/9** | **both** | 0 of 6 |
| g1: `tail` + `value_room` (as `silent_hold`) | 13 or more | 6/9 | both | 0 of 6 |

- **g2 is derivable, not fitted.** On the record it keeps every judged rescue and blocks both recorded losses, with
  zero recorded verdict cost. So on the replica it beats D1-out by about 0.5 goals per run.
- **In races it is about equal to D1-out.** None of train's six kept-and-passed late cheaper swaps in race 52 had 7 or
  more steps left, so g2 blocks every possible race gain. It would still allow a few late swaps at 7 steps left
  (`t-d2d6d53579` 5CAQAg, reverted; `t-268da0f9b4` 5CAQAg, kept and failed).

**Why D1-out is still the better choice:**
- the project's rule: a fork-only departure with no race gain returns to the source by default;
- the replica gain is irrelevant to a pass mark with a 9-goal margin;
- it removes the two-decider conflict without adding a layer;
- **the source already has the disciplined form.** The source's
  `refused_again → late_fit → check_swaps → late_swap → swap_checkout` (`control/agent_v8.py:4080-4118` and
  `12030-12080`, AST-identical in v16) swaps a cart line for a cheaper opened listing:
  - only after the store refused a checkout (the model re-sends the refused cart, or the refusal's note changes the
    requirements with 2 steps left);
  - only with an independent check verdict;
  - and then, when the order gate allows, checks out in the same handling, keeping `len(calls) + 1`, so the model has
    no window to revert.

  Any future cheapest-swap candidate should start from that design, not from D1.

**A record correction for the v16 plan.** "The source has no such action" is inaccurate: the source has the late swap
above.

## 5. The endgame measures and the predictions (Q3)

**Race 52's counts, dissected:** train v13 had E-1 4, E-2 3, E-3 4; `sasu_v8` had 0, 0, 1.

| Measure | Train runs | Signature |
|---|---|---|
| E-1 (no final order) | `t-2a1f5b1683` ×2 | D1 swap and revert |
| | `t-427b025a79`, `t-88b1a1a9da` (5FRa6j) | decline fill, then emptied (section 7) |
| E-2 (first finish refused with a note, 0 steps left) | `t-2a1f5b1683` ×2, `t-88b1a1a9da` | as above |
| Frozen E-3 (A → B → A) | `t-268da0f9b4`, `t-a8d7a4b1c6`, `t-f946f4e6b3` (whole-cart cheaper replacements) | D1-compatible |
| | `t-37bc77b5ce` | a quantity churn |

**The frozen E-3 misses the per-line form of the D1 signature.** It reads False on all four `t-2a1f`/`t-d2d6` runs,
for three reasons:
- the window drops the cart state it opens on;
- a per-line swap passes through two states (A+B, then B);
- an emptied cart is not read.

It does see the whole-cart form, where `swap_line` makes one write.

**A better monitor (proposed):** a cheaper replacement of a cart line before any executed finishing call, then a
return to the pre-swap state. Count one write or an adjacent add/drop pair, and read the entry state and emptied carts.

| | Race 50 (v0) | Race 51 (v8) | Race 52 (v13) |
|---|---|---|---|
| Train | 0 | 2 | **8** |
| `sasu_v8` | 1 | 0 | 1 (run-level one-sided p = 0.018; the 8 runs are 5 tasks in 3 worlds, and at task level, 5 against 1, p = 0.21) |

The simpler RC count (a late cheaper swap, then reverted) gives train 1/1/6 against `sasu_v8` 0/0/1, with field
per-agent maxima 2/3/4.

**Predictions for v16:**

| Measure | Race-52-like worlds | Race-50/51-like worlds | Falsifies "`pick_swap` was the fork's endgame excess" |
|---|---|---|---|
| E-1 | 0-2 (the decline-fill shape remains) | 0-1 | 3 or more |
| E-2 | 0-1 | 0-1 | 2 or more |
| Frozen E-3 | about 0-4 (the `pick_swap`-only hit, `t-268da0f9b4` at 4 steps left, should go; `t-a8d7a4b1c6` at 13 left and `t-f946f4e6b3` at 12 were within or near `silent_hold`'s reach) | can be about 3 (v0 had 3) | report only |
| Swap-then-return (proposed) / RC | 0-1 / about 1 | 0-1 | above the race's field maximum |

**These measures can only falsify.** A low count is expected whether or not D1-out works:
- the defect needs a cheapest-pick task, a refused first finish and a model revert together;
- v8, which had `pick_swap`, showed E-1 0 and E-2 0 in race 51;
- v8 is not a clean control either, since its checkout also ran `ruled_hold` and `settled_back`.

Judge D1-out pooled over several races.

## 6. The race-53 judge and the repaired instruments

| Item | Finding | Fix before it judges |
|---|---|---|
| **Finishing roles** (J7) | <ul><li>They come from the replay engine's name table. Every finishing tool name in races 50-52 was absent from the earlier races read (6/6, 6/6, 4/4; race 49 is the first race read), so race 53 will almost surely stop at `check_worlds` (exit 2), and adding names would be an undeclared departure.</li><li>The loud check tests `any()` per world, so a world whose decline tool alone is unknown passes with its declines unread.</li><li>A role-free rule reproduces the table on 120,367 / 103,903 / 179,008 / 205,103 calls with 0 disagreements ([derive_finish_roles.out](evidence_v16/judge/out/derive_finish_roles.out)).</li></ul> | Pre-declare the role-free rule (or name extension by that rule) and require that every placed or declined run's last call has a role |
| **The `hold_item` cart reader** (J1) | Correct: 2,389 of 2,389 race-52 views satisfy `sum(item_amount × line_count) = total`, and readers are byte-identical on races 49-51 | — |
| **…its scope** (J2) | <ul><li>Tied to the literal key `line_count`. Race 51's `w-4b2b46` cart views (`charge_amount` beside `pieces`) stay unread: 1,003 of 1,033.</li><li>`engine51`'s `NOT_COUNT` knows "charge"; `membership` does not.</li></ul> | Choose the count candidate for which price × count equals the cart total |
| **Empty-cart writes** (J3) | Not read as writes (`FullPicks []`, `stuff []`, a per-line reply with an empty selection): about 100-360 per race. Rebuilt-cart mismatches with the next view are 59/33/3/1 in races 49-52, and 0 with an empty-aware reader | Read an empty list as an empty cart when the reply reports success |
| **E-2** (J5) | Reads both race-52 refusal shapes correctly | Test refusal, not note presence, for robustness |
| **Messages and cart writes, role-free** (J6) | Clean on all 608,381 steps of races 49-52 | — |
| **Loud failures** (J8) | <ul><li>`field_silent.py` and `field_own.py` stop only when a world reads zero orders.</li><li>The committed race-52 `field_silent` output differs from today's re-run (1707/396/951/393 against 1645/458/625/719). The cause lies in the pipeline inputs and is untraced.</li></ul> | Fail below a coverage threshold; trace and commit the regression output the pre-registration cites |
| **Dry run** (J9) | Byte-identical on races 50-52. LS 0/+10/+13. The frozen null's maxima are 4/4/5 | — |
| **Shared-validator null** (J10) | Field agents keep both validators' runs while train and `sasu_v8` keep one, so the bar is lenient by about 2 tasks (3 and 4, not 5 and 6, in races 51-52) | Restrict each field agent to one validator at a time |
| **No-`sasu_v8` fallback** (J11) | <ul><li>The script prints one block per control but never computes the median verdict the pre-registration names.</li><li>Controls include agents with no null, and agents whose G1-3 counts are 98-180.</li><li>No exit when no agent has 150 runs.</li></ul> | Compute the median of (LS − bar) over controls with zero pre-cart non-interview runs; exit 2 when none qualifies |
| **The v16 addendum** (J15) | Not committed (`analysis/race53/` holds only `21ac3ac9e`). The plan requires it before a v16 submission | Section 8, R1 |
| **D1-out's predicted cost in races** (J16) | Not measurable: cheapest-pick tasks cannot be identified from public data | Report `not_the_best_option` and kept late cheaper swaps only |

LS, G1-2 and G1-3 carry over to v16 unchanged, since D1-out acts after the interview.

## 7. Still missing

**1. The decline fill, the endgame's remaining cause** (agrees with Kevin's Claude review).
- **The path.** On the model's decline, once no further decline hold is due (few steps left, about `finish_keep()` + 3,
  7 for one item; a category read to its end; or the decline holds spent):
  `refuse_holds → decline_hold → fill_at_decline → fill_empty_cart → cart_stated_fits` carts a listing in code.
- **The difference from the source.**
  - The fork's `cart_stated_fits` takes `ranked_fits`: proven listings first, then unproven ones not ruled out
    (`agent_v16.py:11962-11985`).
  - The source's takes `stated_fit`, proven listings only (`control/agent_v8.py:11206-11228`).
  - The fork's message is weaker.
- **It is fork-only since v0** and unchanged in v16.
- **The race-52 signature.** A fill, then an empty, then a refused decline, all within 3 steps: train 0/0/2, `sasu_v8`
  0/0/0, the field 2/7/9 over races 50-52. Train's two are `t-427b025a79` and `t-88b1a1a9da`. Only train's ended with
  no order, plus one field run.
- **Why my v15 fixture missed it.** Fixture F-B scripted that cart write as a model call, so it could not test whether
  code made it.
- **The assumption it shares with D1:** a code-made cart change will be kept by the model.
- **The source-ward fix** is to return the fill to `stated_fit`, with the source's message. It needs no reserve.

**2. Other open items:**

| Item | Status |
|---|---|
| `PLAN` rule 2 and `spread_text` | Open. A cost candidate; pooled never-listed held-back properties 51/23 tasks, confounded |
| F1's value-only fallback; the key-name assumption; "X or Y" in `silent_on` | Open, low |
| V1's completion (`cart_sound`, `proven_picks`) | Open |
| The bundled-question settle and the literal statement hold (both source-shared) | Open. The settle cost v16's smoke `t-20fcb00ff0` |
| The basket brief gives a sibling's cheapest rule to the wrong item (40 of 44 basket runs) | Open. `item_pick` still feeds other code (`agent_v16.py:2883`, `11714`, `11944`, `11991`), and `wider_hold` reads the brief's pick (`5329`), so D1-out removed one consumer, not the misread |
| `order_proven` at exactly 2 steps left buys on the last step | A narrow corner, not a v16 issue. It is a net gain at 3-5 steps left in the same fixture |
| `proven_basket` prefers a held proven line over a cheaper proven one under a cheapest pick | Older, small |
| Bytecode | `authority_r1_r2`, `purchase_validation` and `review_v5_cases` still start child interpreters without `-B`. An `agent_v16` cache appeared at 10:33 UTC from another session |
| M1 refit, schema-derived roles | Open |

**3. The inventory.** 199 fork-only items remain (v15: 200): 64 changed functions, 95 added, 4 removed, 33 constants
added and 3 changed. None has a demonstrated race gain. Two carried a race-cost signature: D1, now gone, and the
decline fill, still in place.

## 8. Recommendations

**R1. Before a v16 submission, commit the dated addendum to the race-53 pre-registration:**
- **Scope.** v16, with LS, G1-2 and G1-3 carried over.
- **The endgame predictions** of section 5, stated as falsify-only bars: E-1 of 3 or more, E-2 of 2 or more, and RC
  above the race's field maximum. Split E-1 by signature (swap-and-revert, decline fill).
- **The swap-then-return monitor,** in both its one-write and add/drop forms, with the entry state and emptied carts
  read.
- **The judge repairs, pre-declared:**
  - the role-free finishing rule with full coverage (without it the script will likely stop on race 53);
  - empty-cart writes read;
  - the fallback median;
  - the shared-validator null restricted to one validator per agent.

If the addendum cannot be committed in time, v15, with its committed judge, is the fallback. v15 meets the same
blocker on finishing roles, though.

**R2. v17: return the decline fill to `stated_fit`.**
- **Judge it** by the decline-fill signature, E-1 split by shape, and the replica decline tasks.
- **One change per version,** as before.

**R3. The record:**
- the v16 plan's "the source has no such action";
- the v16 plan's revert counts: over run40-run73, 41 swaps and 25 ending with the old line, 16 of them one basket
  artefact;
- the v15 plan's section 3 still lists the arbitration as queued;
- `d123_replay`'s corpus drift (it now reads run74);
- the three swap cases retargeted to `swap_line`.

**R4. Hygiene.** Add `-B` to the three child launches.

## 9. Corrections to my v15 review

1. **"The model reverts about half of the swaps"**, together with my remark that the race-52 planter swap "fits a proof
   by key that ignores the kind of item".
   - Most reverts are one basket brief artefact: 16 of the 25 (24 with no verdict change, plus run69).
   - In the 5 judged kind disputes the labels side with the code, so kind-blindness is not a failing premise.
   - The failing premises are the `tail()`-only keep and two deciders with no deference.
2. **"None has a demonstrated race gain"** (of the 200 fork-only items, D1 among them).
   - It has no attributable gain, but there is one candidate rescue (`t-268da0f9b4` 5FRa6j) and a weak shift (kept
     late cheaper swaps that passed, 5 against 1 in race 52).
   - The net is about 0 ± 1.
3. **"Leave the cheapest-pick rule to the ledger and the model, as the source does."** The source also has its
   disciplined late swap (section 4.3).
4. **"The emptied-cart commit traces to no fork code."** It is signature-linked to the fork-only decline fill. My
   fixture scripted the fill as a model call and so could not test it (section 7).
5. **The LS field null "−5 to +6".** Under the frozen null the maxima are 4/4/5 (range −5 to +5). The difference is
   membership: the frozen null drops agents with a pre-cart non-interview run (race 50's MINATO, +6 in my null), and
   its own property-question counter admits race 50's Turnstone42 (4).

## 10. What this review ran

| Where | What |
|---|---|
| [evidence_v16/d1-code/](evidence_v16/d1-code/), [-verify](evidence_v16/d1-code-verify/) | AST and orphan scans, gates without writing `dist/`, the 46-check suite (children patched to `-B`), `d123_replay` per-row comparison, cross-replay, `swap_line` fixtures, `silent_hold` refused-listing fixture |
| [evidence_v16/trade/](evidence_v16/trade/), [-verify](evidence_v16/trade-verify/) | every `pick_swap` event in run40-run75 with labels and counterfactuals, race swap tables for races 50-52, the guard evaluation and sweep, the reverse replay of the v16 smoke, variance |
| [evidence_v16/judge/](evidence_v16/judge/), [-verify](evidence_v16/judge-verify/) | cart-reader audits, the role-free finishing derivation, loud-failure simulations, the dry-run reproduction, endgame dissections, field nulls, fallback and shared-validator checks, RC with full price parsing |
| [evidence_v16/remaining/](evidence_v16/remaining/), [-verify](evidence_v16/remaining-verify/) | the status audit, endgame fixtures F-A to F-G on v16 and source-like stubs, the decline-fill comparison and race signature, the v16 inventory |

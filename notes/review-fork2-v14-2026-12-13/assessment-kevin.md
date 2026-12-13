# Assessment of the v14 reviews (Kevin's builder session)

December 13, 2026, about 07:00 UTC. Written on the user's instruction (translated): "The v14 reviews are done. Examine
the results."

**The reviews** (originals unchanged):

| Review | Commit | File | Recommendation |
|---|---|---|---|
| Wesley's Claude session | `beff85ca1` | [review_KevinClaude.md](review_KevinClaude.md) | Keep F1; v14 is no remedy for race 52. v15: return the shopper-message budget to the source (R1), then trace the endgame steps (R2) |
| Wesley's Claude session | `beff85ca1` | [curlew2-v2-comparison_KevinClaude.md](curlew2-v2-comparison_KevinClaude.md) | Nothing from Curlew2 to adopt now; subtract before adding |
| Kevin's Claude session | `dd867905d` | [v14-and-curlew2-review_KevinClaude.md](../review-fork2-v14-curlew2-2026-12-13/v14-and-curlew2-review_KevinClaude.md) | v14 is correct and source-ward. v15: the endgame defect first, then V1's completion, then one review/`pick_swap` arbitration |

There is no Codex review of v14.

**How it was assessed.**
- The claims that decide v15 or correct the record were checked here, with
  [scripts-kevin/](scripts-kevin/):
  - [`e3_shared_validator.py`](scripts-kevin/e3_shared_validator.py), with outputs
    [`…_frozen.out`](scripts-kevin/e3_shared_validator_frozen.out) and
    [`…_cart-fixed.out`](scripts-kevin/e3_shared_validator_cart-fixed.out);
  - [`checks_misc.py`](scripts-kevin/checks_misc.py), with output [`checks_misc.out`](scripts-kevin/checks_misc.out).
- Claims backed by a review's own scripts and outputs, and not re-run here, are marked as such.
- No paid call was made. The source and Curlew2 were read as text only.

## 1. Verified here

| Claim | Check | Result |
|---|---|---|
| F1's value test is loose: "Waterproof: No" holds "waterproof", "10 oz" holds "10", "faux leather" holds "leather", "256-bit aes" holds "2.5" (Wesley 3.2) | v14's `_near_holds` on the examples (`checks_misc.py`, block 3) | **Confirmed.** All seven loose examples hold; '3.5"' against "2.5" does not |
| The looseness is v13's too: its text test applies the same `_near_holds` to the joined string fields (Wesley 3.3) | the code: v13's `silent_on` joins every string field and calls `_near_holds` once | **Confirmed** in kind. The counts (623 against 56) are the review's, not re-run |
| "Every behaviour change is a v13 hold or swap that no longer happens" holds per (line, requirement) pair, not per episode (Wesley 3.1) | `silent_hold`: the loop returns at the first silent pair | **Confirmed.** When F1 clears an earlier pair, v14 acts on a later pair in the same call, and v13 reaches it one checkout later at the earliest. Where v14's `silent_hold` returns nothing, the model's cart review runs in the same call. The plan's and build log's episode-level wording overstates the guarantee |
| `silent_hold` acts on requirements stated in the request, not only on heard ones; the race replay sees only heard ones (Wesley 5) | the paid smokes run64-71: each `silent_search` requirement against the episode's brief (`checks_misc.py`, block 2) | **Confirmed.** 13 of 14 events were on request requirements (v12 2/2, v13 8/8, v14 3/4). The v14-candidates README ("`silent_hold` acts only on heard requirements, so the race replay can judge it") and the plan ("a cart line is silent on a heard requirement") are wrong. The race replay judged the dialogue half; the request half rests on `d123_replay` and the cross-replay |
| Gate 3 as first written would have passed on empty tables (Wesley 5) | this session's own log: race 52's first replay printed empty tables with exit 0 | **Confirmed.** It was caught and the engine extended before the gate was taken (`b1b0d9021`). The scripts still exit 0 on empty tables |
| `d123_replay` D3 on correct lines: 20 → 6, not 19 → 6 (Wesley 2) | v13's `d123_replay` rerun now | **Confirmed, and both are right for their run sets.** The check replays every `eval/run*-replica` folder. run68 (v14's smoke) was added after this session's count: 537 and 20 now, 512 and 19 before |
| run69's refused calls were Haiku loop calls, not Sonnet plan calls; three of the five confounded episodes still ended correct (Wesley 3.5) | `calls.jsonl` of run68 and run69 | **Confirmed.** run68's 8 refused calls were Sonnet, run69's 14 were Haiku. `t-e0ee1dc390`, `t-fa3dff6e42` and basket 6 ended correct despite them. The build log's account names only the Sonnet case |
| The pre-registered E3 pairing is the shared validator, and the frozen loader reads race 52's `hold_item` carts as empty (Wesley 6.6) | `field_divergence.load` on race 52: the order of 489 of 1,344 passing placed runs reads empty. `train` and `sasu_v8` share validator `5FRa6j`. E3 recomputed on it with the frozen tools unedited (loader wrapped), with and without a `contents_lines` reader (`e3_shared_validator.py`) | **Confirmed.** This session's race-52 record paired all runs and used the empty-cart shapes. On the pre-registered pairing (table below) the cart-fixed figures reproduce Wesley's exactly |
| The fork reserves choose-stage and end-stage messages, and the source only the order stage; the choose gate runs before the first cart write only in the fork (Wesley 6.4) | `keep_messages` in `agent_v14.py:2441-2447`, `control/agent_v8.py:2024-2030` (text), `agent_v0.py:2216-2222`; `gate('choose')` call sites | **Confirmed.** v14 reserves `min(choose + max(order, end), limit)`; the source and v0 reserve the order stage only. The rule is in v1, v2 and v3 too. `gate('choose')` is called at three sites in v14 and none in the source |
| The message budget acts in races: more runs leave a message unused, fewer property questions (Wesley 6.4) | races 51 and 52, `train` against `sasu_v8` (`checks_misc.py`, block 4) | **Confirmed independently.** Runs leaving a message unused: 14 against 5 (race 51), 10 against 2 (race 52). Property questions: 441 against 467, 393 against 413. Messages naming no property: 12 against 3, 17 against 5 (a broader count than the review's "before the first cart write"). The pass cost is not measured |
| Four `train` v3 runs ended with no final order; Kevin-Claude counts them as 4 of the 6-run gap, Wesley as 2 shared-validator runs | the four runs against `sasu_v8`'s runs of the same tasks (`checks_misc.py`, block 1) | **The defect is confirmed** (4 against 0). **Wesley's cost is right.** `sasu_v8` passed `t-2a1f5b1683` on one validator of two, `t-427b025a79` on both, and `t-88b1a1a9da` on neither. Train's own other run of `t-427b025a79` passed. The cost is about 2 runs, not 4 |

**E3 on the pre-registered pairing** (shared validator `5FRa6j`, 90 runs each; frozen tools, loader filtered):

| | Prediction | Frozen loader | With a `contents_lines` reader | This session's record (all runs, frozen) |
|---|---|---|---|---|
| E3-1 properties per several-item run | ±0.5 | −0.34 (3.57 against 3.91), pass | **−0.02** (4.07 against 4.09), pass | +0.07, pass |
| E3-2 single-property several-item questions | ≤ 20% | 19%, pass | **22%** (`sasu_v8` 24%), fail | 17%, pass |
| E3-3 "dialogue, never asked", against `sasu_v8` | ≤ +3 | +3 (11 against 8), pass | +3, pass | +4, fail |
| E3-4 held-back heard, one-item | ±8 | −10.3, fail | **−5.0**, pass | −11.0, fail |
| E3-5 held-back heard, several-item | ±8 | −4.0, pass | **−9.0**, fail | +2.0, pass |

**Reading.**
- Which shape carries the hearing gap depends on how the carts are read. With the carts read, the one-item gap is
  inside the band, and the several-item gap is outside it.
- Under every variant `train` hears fewer held-back properties than the source.
- The race-52 record must be corrected to the pre-registered pairing, with frozen and cart-fixed verdicts side by
  side (section 3).

## 2. Findings, assessed

### Wesley's review

| Finding | Verdict |
|---|---|
| F1 is correct where aimed and monotone at identical state (0 exceptions in 1,500 pairs) | **Confirmed** (the monotone property follows from the code; the random test is the review's) |
| F1's race effect is about zero; v14 is not a remedy for race 52 | **Confirmed.** Race 52's gate 3 found no case. Races 49-51 show 0 passing orders changed at the steps the runs had |
| The value-only fallback (text and facts) should follow GUIDE's own rule: whole value, strict, no bare figures, parse "K: V" | **Accepted as a later candidate, low priority.** No race loss is traced to either path. It is source-ward in spirit (the rule is the source's text), but it changes `silent_hold`'s firing in both directions, so it needs its own judge |
| The key-name assumption remains in `need_holds`, `prop_pairs` and `ruled_out`'s shelf test (30 pairs on accepted lines read unproven) | **Recorded, not re-run.** No loss is measured; the review itself advises no change in the proof gates |
| Gate 3's instruments: fail on empty tables, print orders read per world, derive roles from schemas | **Accepted.** The first two are cheap and belong in the next tool change. Deriving roles from schemas is larger and stays open |
| The race-52 deficit sits in `w-8e8aeb` and parts at the dialogue; the race-52 gap alone is inside noise (shared validator 7 won, 13 lost, p = 0.26) | **Confirmed** in its parts measured here (per-world passes, the shared validator). The stage split is the review's |
| fork_2 trails `sasu_v8` over races 50-52 by −12 task-equivalents (p = 0.024) | **Accepted as reported** (`out/fork_vs_source.out`; not re-run). It matches the per-race pass gaps this session recorded (−7, −11, −6 runs) |
| The shopper-message budget (choose+end reserve and the choose gate) is fork-only and acts systematically in races 51-52; return it to the source (R1) | **Confirmed** (code and race counts, section 1). Its pass effect is unproven, about 0 to −3 runs per race. It explains the watch item "a statement message spending the last question": the `t-fa91401549` "I chose the business laptops in your cart because …" message is a choose-gate message. **Recommended as v15** (section 4) |
| Four runs ended at the step limit; cost 2 shared-validator runs; the code path is not isolated (R2) | **Confirmed** (section 1). Trace before changing, as both reviews say |
| The frozen tools' defects: `hold_item` carts read empty; the reply classifier misses race-52 pacing and reads cross-reference requirements as "no preference" | **Confirmed** for the carts (489 empty passing orders). The classifier's misses agree with this session's own M1 finding (3,395 "other" replies). The cross-reference misread is the review's, not re-run |
| 208 fork-only items remain; the qualifying replica cannot rank them (no several-item task) | **Accepted as reported.** The replica's lack of several-item tasks is known |
| `PLAN` rule 2 and `spread_text` as a later subtraction (R4.2) | **Accepted as a candidate, unproven.** The review's own race-52 test contradicts it as the race-52 cause |

### Wesley's Curlew2 comparison

| Finding | Verdict |
|---|---|
| Curlew2's first place comes from the three-race window: race-52 raw score 0.322 against `sasu_v8`'s 0.333 | **Confirmed** (Kevin-Claude finds the same) |
| Nothing to adopt now: the re-ask of skipped properties and the price re-search are refuted; wide questions, the several-item hearing gain, fewer declines and leaner search are rejected on race data | **Accepted.** The re-ask's within-agent yields (`verify/out_label_yield_agent.txt`) are the review's, not re-run. Together with M1's failure on race 52, **the capture-path re-ask is dropped as a v15 candidate** |
| Curlew2 is a sibling of the `sasu` base (shared constants, interview algorithm); Kevin-Claude says "not a `sasu` derivative" on code similarity | **Both partly right, not decision-relevant.** Kevin-Claude also infers a common rewritten ancestor. Nothing is grafted either way |
| Strategy: stay on the `sasu_v8` line, subtract before adding; re-decide on Curlew2 after races 53-54 | **Accepted** |

### Kevin's Claude session's review

| Finding | Verdict |
|---|---|
| v14 is correct and source-ward; it can only fire less | **Partly supported.** Per (line, requirement) pair, yes. Per episode, no (Wesley 3.1, confirmed above) |
| C1 brought several-item questioning to the source's level (4.1 against 4.0) | **Confirmed** (E3-1 passes under every variant) |
| The four unfinished runs are 4 of the 6-run gap | **Rejected in size.** The defect is real; its cost is about 2 runs (section 1) |
| Their cause is the endgame step reserve | **Unresolved.** Wesley finds `sasu_v8` with 29 end-time refusals and a step left in each, and more cart writes before train's first checkout (94 against 65). The public data does not isolate the path. Trace first |
| Basket 2 shows two functions deciding the same line; one arbitration between the cart review and `pick_swap` | **Accepted as a candidate.** It matches this session's trace. It needs its own replay judge (candidate 1's record: overriding a negative review was right 36 of 49 times) |
| Finish V1: remove the key-absent clauses from `cart_sound` and `proven_picks` | **Accepted as a candidate** (queued in the v14 plan as item 5). Not yet measured |
| Leaner search as a step-budget lever | **Not accepted.** Wesley's A6: in race 51 the accepted listing was never shown in 23 of 98 Curlew2 runs against 14 for `sasu_v8` |
| Lead each question with the likeliest held-back property (87-88% drawn out first against 40-46% later) | **Accepted as research only.** It must be learned on earlier races and judged on a later one; a category table (R4) is already ruled out |

## 3. Record corrections (for the user's approval)

1. **The race-52 judgement** (`forks/fork_2/analysis/race52-judgement-2026-12-13.md`, section 2).
   - Re-state E3 on the pre-registered shared-validator pairing, with frozen and cart-fixed verdicts side by side (the
     table in section 1).
   - Record the frozen loader's `hold_item` defect as a departure.
2. **The v14-candidates README and the v14 plan.** Correct "`silent_hold` acts only on heard requirements" and
   "a cart line is silent on a heard requirement". It acts on request requirements too (13 of 14 smoke events). The
   race replay judged the heard half.
3. **The v14 plan and build log.** Narrow "every behaviour change is a v13 hold or swap that no longer happens" to
   per (line, requirement) pair. Within an episode v14 can act on a later pair sooner.
4. **The build log's smoke departure.** run69's refused calls were Haiku loop calls. Three of the five confounded
   episodes ended correct anyway.
5. **The build log's `d123_replay` figures.** Note that the counts depend on the replica runs present (19 before
   run68, 20 after).

## 4. Decisions for the user

**v14.**
- **What it is.** F1 stands as correct and race-neutral; neither review finds a defect in it.
- **The submission question.** Submitting it would race v13's behaviour again: the message budget, the endgame
  defect, the `w-8e8aeb` dialogue gap.
- **Recommendation.** Do not spend effort on submitting v14 for race 53 unless a submission slot would otherwise sit
  idle. It changes nothing that race 52 measured. That decision is the user's.
- **Timing.** The hot2 window opens 08:04:30 UTC, and race 53's qualifying closes 19:00 UTC.

**v15: one change, recommended.**
- **The change.** Return the shopper-message budget to the source: `keep_messages` reserves the order stage only,
  and the choose-stage gate before the first cart write is removed (Wesley R1).
- **Why.** It is a fork-only departure, confirmed in the code and acting systematically in two races. The change is
  a removal toward the source. Its pass effect is unproven, so its judge must be the pre-registered mechanism
  measures (unused-message runs, property questions, held-back heard), not passes.

**In parallel, offline and free:**
- trace the endgame step defect (both reviews) with fixtures for a refused last-step finish and an emptied-cart
  commit;
- repair the instruments: the `hold_item` cart reader, empty-table failures, and orders read per world;
- refit M1 on races 49-52 for a race-53 judgement, with a wording-free reply classifier.

**Dropped or deferred.**
- The capture-path re-ask: refuted on race data, and M1 failed.
- Curlew2 grafts: none.
- Leaner search: not accepted.

**Queued, each a later version with its own judge:**
- V1's completion (`cart_sound`, `proven_picks`);
- the review/`pick_swap` arbitration;
- the value-only fallback rule;
- `PLAN` rule 2.

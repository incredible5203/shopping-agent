# fork_2 v13: review before the submission decision (Claude review, KevinClaude)

**Written.** December 12, 2026, about 14:50 UTC, by Kevin's Claude session at the user's request ("fork_2 was
updated to v13. Review it.", translated). The `_KevinClaude` suffix marks it as a Claude review.

**For.** The user and the session that builds fork_2. It answers the five questions in the
[v13 build log](../../forks/fork_2/build-log-agent-v13.md) ("For the reviews of v13").

**Reviewed.**
- `forks/fork_2/agent_v13.py` (`e40decee…`, 790,036 bytes) against `agent_v12.py` (`4569ca72…`).
- The scripts that made it: [`make_v1.py`](../../forks/fork_2/analysis/e2-judge/make_v1.py) and
  [`make_h.py`](../../forks/fork_2/analysis/e2-judge/make_h.py).
- The [E2 judge](../../forks/fork_2/analysis/e2-judge/README.md).
- The build log, and the smoke runs run64-run67.

**Method.**
- Direct checks of the code, the runs and the public race harvests.
- One measurement delegated to a separate agent: the veto's accuracy under requirements stated in the request, in the
  qualifying replica and in the D44 practice world.
- No paid call. The source was not executed. The practice world was read as data only.

## 0. Verdict

**v13 is what the plan says, and V1 is complete.**
- The diff only removes code: 115 lines, none added.
- Nothing removed is still referenced.
- No purchase is blocked by `ruled_out` any more.

**The judge chose V1 correctly by its pre-registered rule.** One table cell is misstated (section 2).

**The new measurement changes how V1 should be described, not the choice.**
- **The veto is strongly right in the qualifying world** on requirements stated in the request:
  - it wrongly rules out 2 of 2,631 correct real orders;
  - it rules out 329 of 424 orders that missed a requirement;
  - net, about +141 to +325 of 3,290 orders (INFERRED).

  The race replay could not see this.
- **The race world barely contains the failure it catches.** An order of a wrong item ("request not met" on a placed
  order) happened 3-7 times per 180 runs per agent in races 50 and 51. `train` v2, which had the veto, had 7 against
  `sasu_v8`'s 3.
- **The veto's race harm on revealed requirements is measured:** −64 field orders over races 49-51.
- **In the practice world**, made by the same generator as the races, the veto wrongly rules out 9-23% of accepted
  listings. The cause is the store's key names and wording.

**Qualifying.**
- V1 costs about 0-2 qualifying tasks per 30.
- v13's replica smoke is 26/30 (0.867), against a threshold of 0.55. The margin is wide.

**Recommendation: v13 for this window, by a narrow margin.** Two things come first:
- the operational checks: the account balance against a race cycle, and no local paid run during the race;
- E3 and E2's race measure, pre-registered (plan section 4).

**This is a close call, and v12 is a defensible choice** (section 5).
- Codex's v13 review, committed while this one ran, recommends v12. It reproduces a path where v13 buys an explicitly
  contradicted line on a repeated checkout.
- That path is the source's own behaviour, which v12's veto partly covered (section 5a).
- The expected race difference between v12 and v13 is within about ±2 runs per 180 either way (INFERRED). Neither has
  a demonstrated race advantage.

## 1. Scope of V1 (question 1)

**The diff** (`diff agent_v12.py agent_v13.py`) removes exactly the plan's items:
- `RULED_HOLDS`;
- `swap_ruled`, `settled_back`, `ruled_hold` and `ruled_note`;
- the `ruled_held` and `ruled_swapped` state;
- the `settled_back` call in the buy path, and the `ruled_hold` call;
- the `late_ruled_decline` block;
- `finish`'s `swap_ruled` stop;
- `CartFit.unheld_kinds`;
- the `lane_asked` and `lane_misses` writes.

**Bytes and references.**
- `agent_v13.py`, `agent.py` and `dist/agent.py` all have SHA-256 `e40decee…`.
- An AST scan finds no remaining reference to any removed name.

**V1 is complete for purchases.**
- **`finish`** now buys a whole cart after only the approval gate and `refusal_stands` (`agent_v13.py`, `finish`).
- **The model's checkout path** keeps the source's model-judged steps (`rank_unstated`, `near_hold`, `check_cart`) and
  the fork's other holds (`fit_hold`, line faults, `pick_swap`/`silent_hold`). No `ruled_out` hold remains in it.
- **The remaining uses of `ruled_out` do not block a purchase:**
  - **Candidate ranking and filters:** the pools, `ranked_fits`, `unruled`, `proven_picks`, and the audit's
    `code_rules_out`.
  - **Purchases the code starts itself:** `plan_holds` in `carry_plan` and `late_swap`. The code does not buy a ruled
    line on its own initiative; the model's path is unaffected.
  - **The decline-time conversion of P-A:** `cart_sound` in `decline_hold` and `sound_end`. When the model declines with
    a ruled line in the cart, v13 does not turn the decline into a purchase of that cart. Before the fork's
    conversion existed, the source declined here too. So v13 is no worse than the source in this place, only less
    eager.

**`settled_back`.**
- It blocked re-carting a line that `swap_ruled` had swapped out. With `swap_ruled` gone, nothing fills
  `ruled_swapped`, so it could never fire.
- Removing it reopens no loop.
- Other code swaps (`pick_swap`, `late_swap`) are unchanged from v12.

## 2. The judge (question 2)

**The accounting is right, with one misstated cell.**
- `README.md`'s table gives v12's rescues as 0.
- That holds at the inferred steps. With 20 steps of room the replay shows 4 rescues (races 49/50/51: 1/2/1;
  `replay_v12_race5x.out`, "failed, swap → all accepted").
- The net column (−60, then −59 with the decline rescue) already includes them. Correct the cell to "0 at the inferred
  steps; 4 with room".

**The blind spot is larger than the README states.**
- The replay sees only requirements the shopper revealed. Requirements stated in the request are invisible in race
  data, yet the veto's qualifying-world wins (the glasses decline, the cola pack type, `t-a9bf915ffc`) are all of that
  kind.
- So a separate agent measured the veto under request-stated requirements, where requests are known
  ([evidence](evidence_KevinClaude/veto-request-needs/)).

**Qualifying replica.**
- **Setup.**
  - Wording: v12's own recorded request readings.
  - Listings: those that real qualifying orders bought, weighted by order count.
  - Code: v12's own `ruled_out` (MEASURED).

  | | Ruled out | Not ruled out |
  |---|---|---|
  | Correct orders (2,631) | **2** (own-value clause, 1 listing) | 2,629 |
  | Orders that missed a requirement (424) | **329**: key-absent 149, numeric bound 79, own-value 67, near-need 30, negated 4 | 57 (37 where the veto cannot act; 1 with no record) |
- **What the hold path would do (INFERRED):**
  - 127 of the caught orders swap to a correct listing;
  - 125 are held and then declined on decline-correct tasks;
  - 73 (the cola task) have no proven replacement read;
  - net +141 to +325 orders, and 0 correct orders turned wrong.
- **Validity checks.**
  - At the real final states of 15 fork_2 runs (v5-v13; 405 final orders), the veto would rule out 0 of 360 correct
    orders and 3 of 45 wrong ones.
  - In all 32 recorded veto actions in v0-v12 replica runs, the listing acted on was labelled wrong 31 times and right
    0 times.

**Practice world** (D44; the same generator as the races; read as data).
- **No structured requirement set.** The pack has none, so three wordings were used:
  - the agent's own readings (6 tasks);
  - an analyst's reading (30 tasks);
  - the generator's commonest key.
- **The veto wrongly rules out accepted listings** in all three wordings:
  - 173 of 1,895 (analyst): key-absent 106, own-value 67;
  - 147 (generator key);
  - 34 of 146 (agent wording).

  The cause is that values sit under other key spellings, in options or only in titles. Even the best generator key
  is carried by only part of the accepted listings (for example 8 of 14, 2 of 6).
- **It rules out almost every non-accepted listing.**
- **Most false vetoes would swap to another accepted listing**, but only if one has been read. Real runs read 1-15
  listings, so this availability is an upper bound.

**What races contain** ([race_categories.out](evidence_KevinClaude/race-categories/race_categories.out), MEASURED):

| Agent | Race 50: wrong item ordered | Race 50: wrong declines | Race 51: wrong item ordered | Race 51: wrong declines |
|---|---|---|---|---|
| `train` | 4 | 33 | 7 | 57 |
| `sasu_v8` | 6 | 28 | 3 | 56 |
| ORO8 | 6 | 22 | 5 | 54 |
| Star | 6 | 20 | 5 | 44 |

**Reading.**
- The failure the veto catches in the qualifying world, a wrong item ordered, is 2-4% of race runs for every agent.
- `train` v2 had the veto in race 51 and ordered a wrong item more often than `sasu_v8`, not less (7 against 3).
- Races lose mostly to process misses and wrong declines. The veto's harms feed the wrong declines (late declines) and
  swaps away from accepted listings.
- **So the veto's race upside is bounded by a small pool, and its race harm is measured.** INFERRED per agent and
  race from the field replay: about 0.1, 3.5 and 0.6 passing orders lost in races 49, 50 and 51.
- **V1 stays the right choice for the race.** The objective is the race score, with qualifying a gate that v13 clears.
- **The veto is not a world-independent defect fix in either direction.** It wins in the qualifying world, where
  keys match the request's wording, and loses in race-generator worlds, where they do not.

## 3. Qualifying (question 3)

- **Measured cost.** In run66, 2 of v13's 4 replica losses were V1's: the glasses decline task, and the cola listing
  silent on "pack type".
- **Expected cost.** Across 15 recorded runs the veto would change 3 of 405 final orders, and the qualifying
  world's catch rate is high. So V1 costs about 0-2 tasks per 30-task run.
- **The margin.**
  - The replica has scored the line at 24-30, and v13 at 26/30.
  - Earlier real qualifying runs: v8 at 0.8834 with the veto, v0 at 0.9333.
  - The 0.55 threshold needs 17 of 30. v13 is about 9 tasks above it. One smoke's spread is about 2 tasks.
- **The margin is enough.**

## 4. The stop condition's trace (question 4)

I checked the four replica losses in run66 against run64, using the run events:

| Task | Attribution in the log | Finding |
|---|---|---|
| `t-fc0b16b797` (glasses) | V1 | Agreed. In run64 v12's model declined by itself, and no veto action fired. In run66 the model carted the "0.1" lens listing, where v12's `late_ruled_decline` would have declined. |
| `t-3254025544` (cola) | partly V1 | Agreed, and the dialogue part is the capture path: "What capacity or packaging type …?" drew "no real opinion", so the held-back "cans" was never heard. In run64 "packaging type" led a later question and was heard. |
| `t-4c419a2ae3`, `t-6fd2a792df` | run-to-run variance | Not plain variance. It is the capture path under a different plan order. run66 asked "sleeves or style" and "storage type or pack size"; the held-back property was second each time; the reply was no preference; `settle` marked both properties used. run64's plan happened to put the held-back property first. v12 has the same path. |
| Basket 6, declined | not V1 | Agreed. No veto trace kind fired in v12's basket runs except one swap on `t-a9bf915ffc` (basket 4). Basket 6's decline is v8's old failure. |

**The capture path is now seen in more than one world.**
- In races, a held-back property listed after one other was answered 58% of the time (race 51).
- In v8's real qualifying, the losses on `t-20fcb00ff0` ("material or table base") and `t-0040fbe66b` ("max upload
  speed or network") have this shape.
- In the replica it cost v13 two tasks in run66.
- The source has the same `settle`. A fix is therefore a departure from the source and needs race-shaped evidence: it
  is the deferred interviewer candidate "re-ask an unresolved held-back property with its own item". It is the
  natural first use of the rebuilt M1.

## 5. v12 or v13 for this window (question 5)

**Prefer v13, narrowly.**
- It removes a fork-only layer whose race harm is measured in three races (revealed requirements).
- On the evidence above, it gives up an upside the races barely offer.
- Its qualifying cost is affordable.
- The race reading stays clean: C1/C2 act in the interview and V1 at checkout, so E3's interview measures and the E2
  replay on the same harvest read them separately.

**What could argue for v12.**
- Only a race whose stores name keys the way the request does, so that wrong-item orders are common.
- Races 49-51 show neither. The practice world shows the opposite.

**Before submitting:**
1. the operational checks;
2. E3 and E2's race measure pre-registered as in plan section 4;
3. the other reviews of v13, which the user asked for.

### 5a. Codex's v13 review and the repeated-checkout path

**What Codex found.**
- [Codex's review](v13-checkout-and-submission-review_KevinClaude.md) (`30290b779`) recommends keeping v12 for this
  window.
- Its high-priority finding: with the cart unchanged after a negative model review, a repeated checkout or a forced
  `finish` buys the explicitly contradicted line (red for a black request) in v13. v12 swapped to the black listing.

**Checked here.**
- `check_cart` caches the cart key and returns an empty message on a repeated key, whatever the stored verdict was.
- The source's `check_cart` (`winners/…/06b18422…/agent.py`, read as text) has the same cache.
- So the path is the source's behaviour.
- v12's own-value clause covered the case where the contradiction sits under the requirement's own key, and V1
  removed that cover.

**How large it can be in races.**
- It needs a wrong item at the checkout, the model insisting on the same cart, and a verified alternative already
  read.
- Its pool is the wrong-item orders of section 2: 3-7 per 180 runs per agent.
- On the qualifying-world rates (the veto catches about 78% of such orders and about 40% of the catches end correct),
  v12's veto would recover roughly 1-2 of those per 180 runs (INFERRED). That is about the size of the veto's
  measured race harm, about 1.4 per 180 runs averaged over races 49-51.

**Reading.**
- The two effects are of the same small size, so the choice cannot rest on expected race score.
- **For v13:** the source-ward principle, and harm measured in three races.
- **For v12:** a reproducible wrong-purchase path, and the qualifying world's strong record for the veto.

**For the next version, whichever races.**
- Keep a negative review in force while the cart it judged is unchanged. Require a changed cart, or a re-read that
  disproves the problem, before dispatch on every route.
- This is the cause of Codex's path, not the veto.
- It is a departure from the source. Judge it on the qualifying-world states, with Codex's fixtures as checks, and on
  the race replay for false holds.

## 6. Record notes

1. **E2 judge `README.md`:** v12's rescues are 0 at the inferred steps and 4 with room (1/2/1).
2. **E2 judge `README.md`, "What the replay cannot see":** add "requirements stated in the request". The qualifying
   world's veto wins are of this kind (section 2).
3. **Build log, the stop condition's trace:** `t-4c419a2ae3` and `t-6fd2a792df` are the capture path, not plain
   variance.
4. **The plan's register of v12's non-source inputs:**
   - Record that `ruled_out` still gates P-A's decline-to-purchase conversion (`cart_sound`), so v13 converts fewer
     declines than v12 would on a ruled line. It is no worse than the source there.
   - Add the capture path (`settle` marking every property of an unpaced question used) as the next interviewer
     candidate, with its evidence in two worlds.

## 7. Evidence

[evidence_KevinClaude/](evidence_KevinClaude/):
- **`veto-request-needs/`:** the request-requirement measurement.
  - Scripts, run offline with every model call refused: `veto_replica.py`, `run_state.py`, `firings.py`, and the
    engine copies `harness.py` and `clause.py`.
  - Their summaries (`summary_*.out`, `firings.out`).
  - `practice/`: `practice_veto.py`, `summarize_practice.py` and the three summaries.
  - Left out: practice-world request texts, the analyst's readings and row-level data. They stay outside the
    repository, as D44 requires for the pack's content.
- **`race-categories/`:** `race_categories.py` and its output. It reads the public harvests for races 50 and 51.

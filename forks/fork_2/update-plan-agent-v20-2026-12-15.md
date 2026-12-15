# fork_2 update plan: agent v20 (approved December 15, 2026)

Anthony's builder session. **Status: approved by the user (December 15). P1 is done: the repaired cells' baselines
are measured, and F passed its trial, so v20 = v19 + A + B + C + D + F. Nothing is built.**

**History.**
1. **The first draft:** `890f4d152`.
2. **The user's question** (translated): "Shouldn't the instruments be updated before v20 starts? Shouldn't E, F and
   G be analysed or trial-judged first, to see whether they can go in together?"
3. **The instruction:** "Start with the free items, and revise the v20 plan."
4. **This revision** records what the free items settled (section 0) and changes the plan accordingly:
   - E is out (it failed its pre-registered trial);
   - F becomes a candidate with a measured form, for the user's decision and a paid trial;
   - G waits for the repaired cells' baselines;
   - the paid steps now come in two phases.

**The instruction** (translated): "Write the v20 update plan draft." Before it, the user approved the v19 record
corrections and asked (translated): "Even if the defects Codex found were in the fork already, now that their causes
are known, shouldn't the problems whose fixes do not harm each other be fixed together?" This plan answers that
question:
- **it groups the defects** by cause and by the decision point each fix touches;
- **it fixes together** the groups that do not interfere;
- **it keeps behind a judge** the one fix that reverses a decision a race judge made.

**Where it comes from.**
- [The v19 review assessment](../../notes/review-fork2-v19-wesley-2026-12-15/assessment-anthony.md) (`1480aa03a`):
  Codex's four offline defects on v19, v18 and back to v8.
- [Kevin's Codex analysis](../../notes/fork-diagnostics-2026-12-15/fork_2-v19-analysis-Codex.md) and its probe.
- [Wesley's v19 review](../../notes/review-fork2-v19-wesley-2026-12-15/review_AnthonyClaude.md) (R2, R4).
- [The v17 review](../../notes/review-fork2-v17-2026-12-13/review_Anthony.md), section 2.1: `rebuild_cart` keeps P-A's
  fill rule.

**The starting point.** v19 (`agent_v19.py`, `23d81f9c…`, 789,004 bytes): frozen and reviewed, not submitted. v18 is
the submitted version, and it was not eliminated in race 54 (raw 0.2000, rank 31, against `sasu_v8`'s 0.1889, rank 52).

**The principle.**
- **Unchanged.**
  - A change removes a defect at its cause.
  - Subtract before adding; reuse the agent's own machinery before writing new.
  - A change whose effect is below one race's noise is judged on pre-registered mechanism measures.
- **Several changes in one version,** as in v17. It stays judgeable because:
  - each change has its own fixture and its own measure;
  - changes that act at the same decision point are **one design**, not stacked changes (A and B);
  - a change that reverses a race-judged decision, or touches the run-cost guarantee, enters only through its own
    pre-registered judge. That covered E (it failed) and covers F.

## 0. What the free preparation settled ([analysis/v20-prep/](analysis/v20-prep/README.md))

**Instruments.**

| | What | State |
|---|---|---|
| I1 | One suite runner: the 46 checks, v19's two, the v19 builder's 11 cases, and `checks/end_path_cases.py` (Codex's probe with this plan's outcomes, both cart states) | done. v19 gives 50 outputs; `end_path_cases` 7 of 12, its BAD lines being A, B, C (both states) and D |
| I2 | The end-path and decline-path replays for any arm, on races 49-53; race 53's roles checked (3,565 of 3,565 finishing calls) | done. Race 54 waits for its harvest |
| I3 | The repaired basket cells of Wesley's F2 and F4 as opt-in replica variants; cells `KLn` (lists answered) and `KPn` (a pair refused half the time) in `run_cell_v20.sh` | done offline: 6 of 6 variant cases; nine default digests equal before and after, so no existing cell, check or run changes. **Their baselines are paid** |
| I4 | Wesley's corrected bar 8 | done |

**E failed its pre-registered trial** ([e-trial/](analysis/v20-prep/e-trial/README.md), bars committed in
`80cdf1c90` before any replay).
- **Where.** On race 50 the end-path replay's harms rose from 25 to 45, and net fell from +103 to +87, in both modes.
  Races 49, 51, 52 and 53 gained one to three rescues each. Over the five races the end path nets +622 against v19's
  +630.
- **Why.** The harms sit on two tasks. `ruled_out(…, absent=False)` reads an accepted listing (`p-a79a24e34dbb`) as
  contradicted, and the proven basket replaces it. This is the misfire E2 found in the veto.
- **So E stays out, and is not refitted on these races.** The held brown line of Codex's probe stays as v19 has it.

**F, the loop's estimate, measured** ([f-analysis/](analysis/v20-prep/f-analysis/loop_estimate.out); 8,609 loop calls
in 94 run folders).
- **The guard's estimate today** is 4.1 times the call's cost at the median, and 7.7 times at p90.
- **A cache-aware estimate** (the previous loop prompt at the cache-read price, the new part at the cache-write price,
  plus the highest completion seen, × 1.25) is 1.34 times at the median. **But 22% of calls cost more than it.**
- **Twice the cache-aware estimate covers 8,609 of 8,609 calls** (×1.5 leaves 2.8% above).
- **At v19's four starved moments,** it would let at least one or two more loop calls through, where today none
  fits.

**G cannot be judged on the current K cells** ([g-analysis.md](analysis/v20-prep/g-analysis.md)). They favour single
questions by construction. It can be judged on `KLn` and `KPn` after their baselines.

**P1, done** ([analysis/v20-prep/p1/](analysis/v20-prep/p1/README.md); 40 runs, $4.1054, every bar passing).
- **F passed every pre-registered bar** ([f-trial/](analysis/v20-prep/f-trial/README.md)):
  - safety: 0 of 201 loop calls above F's estimate, and every run bar passes;
  - effect, on `K6` + `KP6`: goals met 128 against v19's 120; loop calls in v19's starved baskets 111 against 105.
  - It let through 11 loop calls that v19 would have refused, and starved episodes fell from 7 to 2.
  - **It joins v20.**
  - AGENTS.md's run-cost rule 3 holds as worded: every F estimate was at least its call's cost.
- **The repaired cells' baselines** (v19 against the source): v19 leads on `KL6`, `KP4` and `KP6` by 11 to 16 goals,
  and is level on `KL4`. Points are rarely asked by either arm (G's subject).

## 1. The defects and their causes (all present before v19)

Measured by Codex's probe, re-run on six versions
([out](../../notes/review-fork2-v19-wesley-2026-12-15/out-anthony/codex_probe_by_version.out)). Every case is a
**code checkout**: the loop ended without the model's own checkout (the spend guard, the loop cap or the clock), and
`end_episode` → `finish` ordered.

| Defect (probe) | v19 | Since | Cause in the code (v19 lines) |
|---|---|---|---|
| One unit held, two requested: one bought | bought one | v8 or earlier | `finish` (12788-12833) orders the cart it holds. The buy path's code checks are in `Loom.buy_holds` (13566): `line_faults` (11463) and `fix_counts` (10817). They answer the model's checkout call, and the code's own checkout never runs them |
| Held line over the price cap: bought | bought | v8 or earlier | the same: `price_faults` (11508) is part of `line_faults` |
| Dearer cardigan held, cheaper fitting one read, joint budget: declined | declined | v8 or earlier | `fill_short_cart` (11996) and `affordable_pick` (12012) fill missing items around the held lines. `proven_basket` (12969) takes a held candidate first (`held or pool`) and gives up when that basket breaks the budget. It never tries the basket without the held preference |
| Approval required; the procedure verdict says "not done" twice and gives no call: checked out without asking (two messages left) | checked out | v8 or earlier | `CartGate.gate` (10534) nudges once, then reads "no call" as "nothing left to do" (`gate_ok`, `break`, returns go). The code's own approval question, `code_gate` (10624), runs only when the model gave no verdict at all |
| Heavy cart verdict `{}`: the light verdict gets the heavy rights | rights given | v18 (change B) | `judged_check` (11819) falls back to the light verdict (`or got`) without saying so; `check_cart` infers the producer from `model_rows`. This is the route the v19 brief left open |
| Held brown line, blue required, blue on hand: brown bought | bought brown | **v13** | v13's V1 removed `finish`'s `swap_ruled`, chosen by a pre-registered race judge (veto −64, narrow fix −23, V1 0 on races 49-51). **E, its proven-basket form, failed its own trial (section 0): it stays** |

**The assumption that does not hold** (the first four): "the cart at the end has passed the buy path's checks". It
has not when the loop ended without the model's checkout.

**What it costs is not measured for races.** In v19's paid six-goal runs, two of the four starved episodes ordered
straight after `starved`, with no check. None of the four was whole. The race replay of section 3 measures it.

## 2. v20 = v19 + A + B + C + D + F (F passed its trial in P1)

### A: the code's own checkout runs the buy path's code checks

**Where.** `Ending.finish`, before the order gate and the checkout.

**The change.** For the cart `finish` is about to order:
1. **Quantities:** `fix_counts(count_fixes())`, the buy path's own code repair.
2. **The remaining faults:** `line_faults(False)`, the buy path's test.
3. **If a fault remains** (a line sold out, over a price cap or the budget, or stating a value the shopper rules out),
   `finish` tries `order_proven` **first**: B's proven basket, fault-free by construction.
4. **If that builds nothing,** `finish` orders as v19 does.

**A repairs; it never declines.** It never turns an order into a decline: a cart it cannot repair is ordered as v19
orders it.
- **Why.** The budget reading can be wrong on baskets (F2 of the v18 review). Declining a cart that the agent wrongly
  believes over budget would be a new harm.

**Its reach.** `finish` is also reached:
- by `sound_end` (12716), the conversion of a decline into a purchase;
- by `agent_main`'s crash fallback.

So A is judged on the decline path as well (section 3).

### B: a held line that makes the whole basket impossible is reconsidered (one design with A)

**Where.** `Ending.proven_basket`.

**The change.**
1. When the basket that prefers held candidates breaks the budget, `proven_basket` tries once more with the cheapest
   proven candidate of each item. `proven_candidates` already applies the needs, the price cap, the budget, stock and
   the refused set.
2. If that basket fits, `order_proven` carts it: its existing `cart_basket`, then the gate, then the checkout.
3. **The held preference stays for every basket that fits.** B adds no new selection rule.

**`rebuild_cart` takes the same rule.**
- **Why.** It is fork-only since v0. It rebuilds the cart from `ranked_fits`, which lets in unproven listings, after a
  refused code checkout: P-A's widened rule, which DF removed from every other fill (v17).
- **What it has done.** It has never run: there is no `cart_rebuilt` event in any of the 91 run folders under
  `forks/fork_2/eval/`, nor in v19's six-goal runs.
- **The change.** It takes B's candidates, proven only. If B's path covers its case, it is removed instead; the build
  decides, by the first-pass rule that no unreachable branch is left.

### C: at the approval step, "not done" with no call is not a pass

**Where.** `CartGate.gate`.

**The change.** After the one nudge, a verdict that still lists unproven steps and gives no call goes to
`code_gate(stage, steps, said)`, the code's own approval question. `code_gate`:
- asks only steps that need a message;
- asks only while messages and steps remain;
- honours forbidden messages;
- reads a hold reply as a hold.

**Its reach.** `gate('order')` is called by:
- `carry_plan` (12378);
- `finish` (12802);
- `order_proven` (13028);
- `swap_checkout` (13385).

So C also acts on the model's own checkout. It is judged on the suite's approval checks (`approval_proof`,
`authority_r1_r2`, `process_steps`, `order_gate`), which must not change except where this case is reached.

**Why it matters in races.** `process_requirement_missed` is the largest failure category in every harvested race,
34-47% of every agent's runs in races 50-53 (section 3). C covers one narrow route into it. Its share is not known, and no replay can
show it: the gate needs model replies.

### D: the cart verdict carries its producer

**Where.** `Runtime.ask_models`, `CartCheck.judged_check` and `CartCheck.check_cart`.

**The change.**
- `ask_models` records which model's reply it returned. A cached reply has no producer and counts as not heavy, as in
  v18.
- `judged_check` returns the verdict with its producer, and `check_cart` reads `by_heavy` from it.
- **Removed:** the `model_rows` filter (v18's `answered` and v19's E). One rule replaces two.

**Fixtures:**
- `review_unread` stays 8 of 8;
- the empty-object case of Codex's probe gives no heavy rights.

### F (the user's decision, then a paid trial): the loop's call estimated with the cache in mind

**The cause** (f3-root-cause.md, section 7; section 0 here). `Runtime.call_guess` prices every loop call at the highest
prompt cost per character the model has shown, which is a call that wrote the cache or found none. Most of a loop
call's prompt is read from the cache at about a tenth of that price. So the guard refuses the loop's call with a
fifth of the line unspent.

**The change.** For a loop call of the light model with an earlier loop call in the episode, the estimate becomes
twice the cache-aware estimate, but never more than v19's:
- **The cache-aware estimate:** the previous loop call's prompt at the cache-read price, the new part at the
  cache-write price, plus the highest completion cost seen for loop calls, × 1.25.
- **The prices** come from the provider's usage records of the episode's own loop calls, not from constants.
- **Every other call is estimated as in v19.**

**What it touches.** AGENTS.md says an episode ends above its line by no more than its last call's estimate. At twice
the cache-aware estimate, no recorded loop call cost more than its estimate (0 of 8,609), so the statement held on the
record. It is still a new estimate on a guarantee, so **it is the user's to decide, and its wording in AGENTS.md
follows that decision.**

**Its judge,** pre-registered before any run:
- **Offline.** A fixture in which v19 refuses a loop call and F lets it through, and one in which twice the
  cache-aware estimate does not fit and F refuses. `loop_estimate.py` re-run: 0 recorded calls above F's estimate.
- **Paid.** A trial arm v19+F against v19 on `K6` and `KP6`, seeds 0-3: the cells where baskets starve.
- **The bars:**
  - v19's eight bars;
  - bar 5 (no episode above $0.0489) read with the guarantee as the user words it;
  - every loop call's cost at or under its estimate.
- **Reported:** among starved episodes, goals met and whole baskets against v19.

## 3. The judge (pre-registered; scripts committed before the build)

**Offline:**
1. **The standard gates:**
   - the build gate;
   - binding check 2;
   - originality: substantive reachable changes, none unreached.
2. **One suite runner** (`analysis/v20-prep/suite_all.sh`, done) against v19, line by line: the 50 outputs. Every
   changed output must be an end-path or gate decision, and each is listed.
3. **The fixtures** (`checks/end_path_cases.py`, done): Codex's cases and the empty verdict, from both cart states.

   | Case | v20 must |
   |---|---|
   | short | buy 2 units |
   | joint, dearer held | buy the cheaper cardigan and the hoodie |
   | approval | send the code's approval question before the checkout |
   | empty verdict | give no heavy rights |
   | over budget with no fitting alternative | stay as v19 (ordered) and be recorded as such |
   | correct, empty cart, joint (none held or cheaper held) | stay unchanged |
   | wrong colour | stay unchanged (E failed its trial) |
4. **The cross-replay of v19's smoke** (run80, run81): every divergence starts at an end-path or gate event.
5. **The end-path race replay** (`analysis/v17-build/finish_replay.py`, which takes any arm; inputs rebuilt for
   races 49-53, done).
   - **Races:** 49-53, and 54 when its harvest is in.
   - **The accounting:** E2's, at the runs' steps and with 20 steps left.
   - **The bars, for A and B:**
     - net at least v19's in every race at both step counts;
     - **no ending turns from an order into a decline;**
     - declines not above v19's.
6. **The decline-path replay** (`analysis/v17-build/decline_replay.py`), because `sound_end` reaches A: net at least
   v19's in every race.

**Paid, in two phases** (each only on the user's word):

**P1, before the build: the baselines and F's trial.**
- **Baselines.** v19 and the source arm on `KL4`, `KL6`, `KP4` and `KP6`, seeds 0-3: 32 runs. They are the repaired
  cells' reference for v20 and for G. About $3.20, with limits of $9.60.
- **F's trial,** if the user decides F: v19+F on `K6` and `KP6`, seeds 0-3, against v19's (`K6`: v19's runs exist;
  `KP6`: from the baselines). About $0.80, with limits of $2.40.

**P2, on v20's bytes.**
- **What runs:**
  - the smoke: the 30 replica tasks and the four-goal baskets;
  - `K6`, seeds 0-3, for continuity with v19's runs;
  - `KL6` and `KP6`, seeds 0-3.
- **The bars:** v19's eight, with bar 8 as Wesley corrected it.
- **Reported:** every code checkout with its repair events; any order holding a fault that A's test knows; on the
  repaired cells, goals met and whole baskets against v19's baselines.
- **Cost:** about $1.70, with limits of $4.42.

**In races** (a dated addendum before any submission). Baselines from races 50-53
([`analysis/v20-plan/end_path_baselines.py`](analysis/v20-plan/end_path_baselines.py),
[out](analysis/v20-plan/end_path_baselines.out)), as `train` / `sasu_v8` / field median:

| Measure | 50 | 51 | 52 | 53 |
|---|---|---|---|---|
| `process_requirement_missed` | 69 / 65 / 71 | 70 / 62 / 69 | 67 / 65 / 69 | 76 / 85 / 84 |
| Declines that failed | 33 / 28 / 26 | 57 / 56 / 45 | 33 / 30 / 31 | 66 / 48 / 45 |
| Orders failed `request_not_met` | 4 / 6 / 6 | 7 / 3 / 5 | 9 / 11 / 8.5 | 3 / 3 / 5 |
| `did_not_finish` | 0 / 0 / 0 | 0 / 0 / 0 | 4 / 0 / 0 | 0 / 0 / 0 |

- **A and B predict** failed declines no higher against `sasu_v8` than v18's in race 54.
- **C's effect** cannot be told apart in `process_requirement_missed`. It is reported, not judged.

## 4. Not in v20

| Item | Why not | When |
|---|---|---|
| **E. A positive contradiction at the code checkout** | It failed its pre-registered trial: race 50's end-path harms 25 → 45, on an accepted listing that `ruled_out` misreads (section 0) | Not refitted on these races. It returns only with a fixed `ruled_out` value test, judged on races it was not fitted to |
| **G. Question allocation on baskets** (Codex's section 2) | The current K cells favour single questions by construction (F4) | After P1's baselines on `KLn` and `KPn`: the trial arms g1 (an item named without its "or") and g3 (Codex's ranking) against v19, with bars registered first. g2 (one name a message at a budget of two) is the user's decision ([g-analysis.md](analysis/v20-prep/g-analysis.md)) |
| **H. `process_requirement_missed`** | The largest failure category in every race (34-47% of every agent's runs), and `train` is level with `sasu_v8`. No root-cause analysis exists | An analysis first, from race bodies. It may outweigh everything above |
| **Race 54's readout** for v18 (Wesley's D1-D5) | No harvest of race 54 is in the workspace | When it is harvested; it adds a sixth race to the replays of section 3 |

## 5. Order and spend

1. **The user approves this revision** and decides F.
2. **P1** (the user's word): the baselines on the repaired cells, and F's trial if F is decided.
3. **The build:** A+B, C and D, each applied by its own script in that order, each checked by the suite. Then F as a
   separate step, if decided and its trial passed.
4. **The offline judge:** the gates, the 50 outputs against v19, the fixtures, and the two race replays.
5. **P2** (the user's word), then the freeze and the reviews.

**Spend.**
- **The ledger.** D-F2-1 is at $26.4053 of $27.
- **P1:** about $3.20, or $4.00 with F's trial; limits $9.60 or $12.00.
- **P2:** about $1.70; limits $4.42.
- **Together** about $5.70, with limits up to $16.42. A raise of D-F2-1 to about $43 covers the limits.
- **The key and its account** are the user's to name. The last paid step used the account behind the team's hotkeys,
  on the user's decision after race 54.

## 6. Decisions

| Item | Decision |
|---|---|
| This revision (A+B, C, D; F behind the user's decision and its trial; E out; G after P1) | **approved** (the user, December 15: "I approve the revised plan") |
| F, the loop's estimate | **introduced if it passes its trial** (the user: "F is introduced if it passes its trial"). **It passed** ([f-trial/README.md](analysis/v20-prep/f-trial/README.md)), so it joins v20. AGENTS.md's rule 3 needs no new wording |
| P1 and P2, the raise of D-F2-1, and the key | **paid runs allowed** (the user: "Paid runs are allowed"). D-F2-1 is raised to $43, as proposed. The key is the one the user registered for the v19 paid step. **P1 done: $4.1054; the ledger stands at $30.5107 of $43** |
| Who builds v20 | **Anthony's builder session** (the user, December 15; AGENTS.md `2446c6271`) |
| The race replays' stop (two lost rescues on lines that went out of stock) | **The user approved a correction, then the refined rule:** an order of a line the run saw go out of stock or unorderable cannot rescue, and still harms a passing run ([build log](build-log-agent-v20.md)) |
| Freeze | **The user: "Freeze v20."** |
| The submission of any version | Kevin as the fork's author, and the user |

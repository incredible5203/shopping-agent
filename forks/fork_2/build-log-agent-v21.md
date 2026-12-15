# fork_2 `agent_v21.py`: build log

Kept by Anthony's builder session.
- **The plan** is [update-plan-agent-v21-2026-12-15.md](update-plan-agent-v21-2026-12-15.md), approved by the user.
- **Its instruments, analyses and fixtures** are in [analysis/v21-instruments/](analysis/v21-instruments/README.md).

**The instructions** (December 15, translated):
- "I approve the plan. Leave the notice and carry out phase I."
- "Carry out phase R and phase X."
- "I approve the change to veto2. This session carries out the v21 build too."
- **Recorded in AGENTS.md** ("Roles") in `cae16e060`.

**The starting point.** v20's bytes (`agent_v20.py`, `5bd97c54…`, 790,448 bytes). v20 is not submitted; v18 is the
submitted version.

**Status: frozen** (December 15) as `agent_v21.py`, 801,114 bytes, SHA-256
`68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08` (stage G's bytes). Every offline bar, every P2 bar and
every event bar passes on them.

**After the reviews (corrected after the reviews):** reviewed by Kevin's Codex session (`01632da58`) and Wesley's
(`72512801f`); the builder's [assessment](../../notes/review-fork2-v21-wesley-2026-12-15/assessment-anthony.md) (`35413a875`). **Not submitted:** Codex advises deferring, Wesley calls it
safe to submit, and the builder recommends keeping v18 (no measured gain; new faults, small as they are). The decision
is Kevin's as the fork's author, and the user's. The record corrections the user approved are marked "corrected after
the reviews" below.

## What v21 changes, and why

The root causes are in the plan (section 1). R1-R6 are in the [phase R record](analysis/v21-instruments/README.md).

| | Root cause | Change |
|---|---|---|
| **B′** | One budget scope read two ways; a refused checkout changed no selection; joint selection had no item identity | B1: under "each" `proven_candidates` tests the unit price, as `price_faults` does (R1). B2: `checkout_refused` (new) records a refused basket and its ground, read by words from the reply (R3's grounds), at every refused checkout (`finish`, `order_proven`, the model's own checkout in `carry_out`). B3: `proven_basket` tries the held basket, then combinations by total, distinct listings first (R4), skipping refused baskets and, on a price ground, any basket at or above the refused total |
| **A′** | The end path ran buy-path helpers whose results nobody read, and reused its decision to buy after they changed the cart | A1: additions before removals in `cart_basket`; `finish` takes the cart's state again after a repair and declines a cart the repair left incomplete or with a fault the found cart did not have. A2: `planned_fits` (new) skips a quantity fix that would break the total budget. A3: `run_count_calls` returns only accepted writes. A4: `end_keep` (new): the end path's fix reserves only what remains to do. A5: `line_faults(False)` as the v20 plan named; `end_faults` removed. With B2: a basket the store refused is not ordered again while another proven basket exists (`basket_refused`, new) |
| **C′** | Approval read as "go unless a veto is seen", and a gate that ended without a verdict let the order go | C1: the gate does not return go while a refusal stands; when the gate model fails after a verdict that listed unproven steps, the code's question runs; `finish` and `order_proven` check the refusal once more just before the checkout. C2 (`veto2`, approved after R2): `reply_holds` (new): a refusal, a refused approval, or a condition with a figure the cart breaks holds the order; a JSON-wrapped reply is read inside; a message that did not arrive is no reply (sent again while messages remain; with none, the order is held). C3: `due_steps` (new): only the steps still due go to the code's question |
| **D′** | A non-empty malformed second verdict replaced a valid first one | `judged_check` takes a second verdict only if its `ok` is true or false |
| **F′** | F assumed the last loop call's prompt is still in the provider's cache; a history rewrite voids it | `prefix_keys` and `prefix_kept` (new): F's estimate applies only while the new messages begin with the last loop call's cached part unchanged; otherwise v19's estimate |
| S′ | (S1: any boolean flip marks a line unavailable without a stock key) | **Not built:** R5 found no wrong mark in 21,060 race runs |

## The build

Five stage scripts, in the order B′, A′, C′, D′, F′ (A2 uses B1's predicate). Each checks its input's SHA-256 against
the record of the stage before, edits only inside the units it names, compiles, and compares its output with its input
by syntax tree. The units changed, added and removed must be exactly those it declares, and no top-level statement may
differ. [`stage.py`](analysis/v21-build/stage.py); the record is [out/stages.txt](analysis/v21-build/out/stages.txt).

| Stage | Script | Units changed / added / removed | Bytes, SHA-256 | Fixtures (39) |
|---|---|---|---|---|
| B′ | [`make_b.py`](analysis/v21-build/make_b.py) | `CartFill._state`, `Ending.proven_candidates`, `Ending.proven_basket`, `Ending.order_proven`, `Ending.finish`, `Loom.carry_out` / `Ending.checkout_refused` / - | 793,618, `1bf6376e…` | 20 |
| A′ | [`make_a.py`](analysis/v21-build/make_a.py) | `Ending.finish`, `Ending.end_repaired`, `Ending.cart_basket`, `CartLines.fix_counts`, `CartLines.run_count_calls` / `Ending.planned_fits`, `Ending.end_keep`, `Ending.basket_refused` / `Ending.end_faults` | 795,352, `a8351e15…` | 29 |
| C′ | [`make_c.py`](analysis/v21-build/make_c.py) | `Interview.note_reply`, `CartGate.gate`, `CartGate.code_gate`, `Ending.finish`, `Ending.order_proven` / `CartGate.reply_holds`, `CartGate.due_steps` / - | 799,045, `13d963f5…` | 36 |
| D′ | [`make_d.py`](analysis/v21-build/make_d.py) | `CartCheck.judged_check` | 799,083, `68463c4d…` | 38 |
| F′ | [`make_f.py`](analysis/v21-build/make_f.py) | `Runtime.call_guess`, `Runtime.note_usage` / `Runtime.prefix_keys`, `Runtime.prefix_kept` / - | 799,686, `a69689fd…` | 39 (of 39; 39 of 42 with E5-E7) |
| G (after the event cells; section below) | [`make_g.py`](analysis/v21-build/make_g.py) | `Ending.checkout_refused`, `Ending.proven_basket`, `CartFit.price_faults`, `Ending.finish` / `Ending.over_stated_limit` / - | **801,114, `68b81645…`** (written to `agent.py`) | **42 of 42** |

Every new function is called (checked by name). The fixtures per stage are in
[out/v21_cases_stage_*.out](analysis/v21-build/out/).

### Two build defects the replay bars found, repaired before the judge was read again

The bars were not changed. The bytes were.

1. **B′'s held line was looked up among the five cheapest candidates only.** A held line dearer than those five was
   replaced by the cheapest one.
   - **Where it showed:** the decline path's refusal call (`call_reply` → `order_proven('refuse call')`). v21 lost
     rescues in races 49 (−2), 50 (−3), 52 (−2), 53 (−6) and 54 (−1).
   - **Race 53's six:** all on `t-e58ec9a056`. v20 kept the held 780 line, which the race accepted; v21 swapped in a
     266 one.
   - **Repair:** the held line is looked up among all proven candidates, and always joins the enumerated pool.
   - **Traced with:** [`trace_replay_diffs.py`](analysis/v21-build/trace_replay_diffs.py).
2. **A′'s broken-cart test counted faults the found cart already had.** In two runs a quantity fix changed the cart,
   a label fault the found cart had remained, and `finish` declined: an order turned into a decline.
   - **The runs:** race 49 `t-3927233f70` `Mel` 1, and race 52 `t-22197c9574` `Vanguard` 1, task-items mode.
   - **Repair:** the found cart's faults are kept (`end_known`), and only a fault the repair added makes the cart
     broken. That is the approved principle's own reading: A did not break what it found.

## The offline judge (plan section 4), on the final bytes `a69689fd…`

| Item | Result |
|---|---|
| 1. Build gate ([`dist/gate-v21.json`](dist/gate-v21.json)) | **ok: true.** 799,686 bytes (limit 900,000); `agent_main`; no security fault, identity finding, explanatory text or team identity; 56 accepted collisions; 371 compared; against `sasu_v8` structural Jaccard 0.793703, prompt 0.882225, 977 identical functions; worst unpublished 0.076522 / 0.361194 |
| Binding check 2 ([out](analysis/v21-build/out/team_overlap_public.out)) | **PASS.** fork_3's `agent_v0.py`, `agent_v4.py`, `agent_v5.py`, `dist/agent.py` and its v4 and v5 builds share 85 functions and 82 paragraphs, none outside public agents |
| Originality against the source ([out](analysis/v21-build/out/source_similarity.out)) | **173 substantive reachable changes (v20 161), none unreached**; 2 unreachable functions, the source's 2 |
| 2. The suite, against v20 and v19 (I12's [`suite_report.py`](analysis/v21-instruments/suite_report.py); [v20](analysis/v21-build/out/suite_report_v20_v21.out), [v19](analysis/v21-build/out/suite_report_v19_v21.out)) | **No crash, no unmet expectation outside the registry, no passed count fallen against v20.** Of 51 outputs (the 50 and `v21_cases`): 45 equal, 3 retired, 3 differ, each explained: `v21_cases` (v20 15 of 39, exit 1 by design; v21 39 of 39); `selfcheck_v19` (11 of 11 on both; v21's trace holds one more entry, B2's `checkout_refused`); `d123_replay` (passed on both; its counts grew with the recordings added since v20's suite ran: v20 run again now gives v21's output exactly, [out](analysis/v21-build/out/d123_replay_v20_rerun.out)). Against v19, `finish` 10 → 9 of 13 is v20's recorded role change |
| 3. The fixtures ([checks/v21_cases.py](checks/v21_cases.py), registered before the build) | **39 of 39** (v19 14, v20 15) |
| 4. Cross-replay of v20's P2 smoke recordings ([`cross_replay_v21.py`](analysis/v21-build/cross_replay_v21.py), [out](analysis/v21-build/out/cross_replay.out)) | v20 reproduces all 36 episodes; **all 36 equal under v21** |
| 5. F′'s cost bar (Wesley's [`f_replay.py`](../../notes/review-fork2-v20-wesley-2026-12-15/scripts/f_replay.py), unchanged) | see below |
| 6. The race replays on the repaired instrument, races 49-54 ([v20 against v21](analysis/v21-build/out/judge_v20_v21.out), [v19 against v21](analysis/v21-build/out/judge_v19_v21.out)) | **Every bar passes** against both. No harm added, no order turned into a decline, declines equal; race 49 gains 2 rescues in both modes |

**F′ on recorded loop calls** ([P1 and P2](analysis/v21-build/out/f_replay_v21.out), [v20 on the same](analysis/v21-build/out/f_replay_v20.out)):

| Record | Loop calls | v20: with F's estimate / above it | v21: with F's estimate / above it |
|---|---|---|---|
| P1 and P2 (v19+F, v19, the source, v20) | 2,171 | 1,434 / **1** (the call after the history cut) | 1,433 / **0** |
| Wesley's fork_2 runs of December 13-14 (`agent_v17`, 41 folders; [out](analysis/v21-build/out/f_replay_wesley_fork2_v21.out)) | 4,324 | n/a | 1,972 / 0 |
| Wesley's December 13-14 run folders, all 1,410 ([v20](analysis/v21-build/out/f_replay_wesley_v20.out), [v21](analysis/v21-build/out/f_replay_wesley_v21.out)) | 114,952 | 52,621 / 56 | 52,621 / 56 |

- **F′ withdraws F's estimate only after a rewrite.** On the 1,410 folders, which hold no history cut, v20 and v21 are
  identical. On P1 and P2 they differ by exactly the call after the one cut.
- **A residual risk, not F′'s, recorded here.** The 56 calls above the estimate are all in Wesley's experimental arms
  (`control_k1`, `control_k3` and others), not in any fork_2 run. Each is a call that read nothing from the cache
  although nothing was rewritten: the provider lost the cache. v20 and v21 alike estimate such a call at down to 0.53
  of its cost (largest such call $0.0052).
  - **How often:** 0.1% of calls in those arms; none in the 6,495 loop calls of P1, P2 and Wesley's fork_2 runs.
  - **The bound:** the line keeps $0.0067 under the validator's allowance (Wesley's v20 review), more than one such
    call costs.
  - The same calls also pass v19's estimate in 132 cases on those records, so the effect is not F's alone.
- The wide replay ran on earlier bytes of this build (`a9a7d6d4…`). Its `Runtime` units are identical to the final
  bytes' by syntax tree; only `Ending.proven_basket`, `Ending.finish` and `Ending.end_repaired` differ.

**Race replays, nets (cart items / task items / decline path, at the run's steps):**

| Race | v20 | v21 |
|---|---|---|
| 49 | +79 / +65 / +8 | **+81 / +67** / +8 |
| 50 | +103 / +97 / +0 | +103 / +97 / +0 |
| 51 | +126 / +107 / +14 | +126 / +107 / +14 |
| 52 | +126 / +93 / +10 | +126 / +93 / +10 |
| 53 | +235 / +206 / +37 | +235 / +206 / +37 |
| 54 | +167 / +134 / +10 | +167 / +134 / +10 |

The replay cannot see budget, quantity or consent (I7). A′-C′ are judged by the fixtures, and in P1 and P2 by the
replica's checkout events.

## P2, without the checkout events

**The word.** "I approve the P1 and P2 paid runs. Go ahead." Limits as v20's P2 (about 2.6 times the cost). The event
cells wait for the fork_3 session's check of `checkout_events` (below).

**The key and the account.**
- **The key** is the one the user named, read from its file and never printed.
- **The headroom before the runs** (12:37 UTC, Wesley's [`key_headroom.py`](../../notes/fork2-v19-wesley-2026-12-14/scripts/key_headroom.py)):
  $139.76 left on the account, $227.73 on the key.

**The runs.** 14 runs, from build `8fbdef1ef`, artifact `a69689fd…`, 12:37-13:04 UTC
([`run_p2.sh`](analysis/v21-build/p2/run_p2.sh)). Every run exited 0. **The cost was $1.6559**, and the ledger D-F2-1
now stands at **$33.8209 of $43**. The cell runs are in `/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-p2/`.

| Run | What | Result |
|---|---|---|
| run84-f2v21-subject-replica | the 30 replica tasks (`subject_shopper`), limit $0.60 | 27 of 30 (v20 28, v19 27) |
| run85-f2v21-basket4-subject | six four-goal baskets, limit $0.22 | 16 of 20 goals in 5 ordered baskets; basket 6 declined (v20: 18 of 24, 2 of 6 whole) |
| `K6`, `KL6`, `KP6` × seeds 0-3 | `run_cell_v20.sh`, limit $0.30 a run | below |

**The bars** (I8's [`run_lines.py`](analysis/v21-instruments/run_lines.py), [out](analysis/v21-build/p2/run_lines.out)):
**all eight pass.**
- 84 episodes and 1,413 calls, all answered; no episode above $0.0489.
- Six episodes starved, each with one refusal and one `starved` entry.

**F′'s safety bar over every run of P2** (I11's [`f_safety.py --phase`](analysis/v21-instruments/f_safety.py),
[out](analysis/v21-build/p2/f_safety.out)): **434 calls made at F's estimate, 0 above it**; smallest estimate/cost
1.42.
- **The one history cut of P2** (`KL6-v21-s0`, basket `t-a38af7fbd2+…`): the next loop call was refused at v19's
  estimate, and the episode starved there, as F′ intends ([out](analysis/v21-build/p2/change_events.out)).

**The changed paths in P2** ([out](analysis/v21-build/p2/change_events.out)):
- **A′-C′ acted in none of the 84 episodes:** no `end_faults`, `checkout_refused`, `proven_order` or `gate_code_asks`
  entry.
- **Why:** the local store never refuses a checkout. This is v20's V5 again, and the reason the event cells exist.
- **What did happen:** five code checkouts and two code declines followed the six starved episodes.

**The smoke against v20's** ([out](analysis/v21-build/p2/smoke_compare.out)):
- **Gained:** `t-6d9462687c`.
- **Lost:** `t-dea5de2a48` and `t-fa3dff6e42` (correct → unjudged), and basket 6 (declined).
- **All four are variance.** No v21 change acted in them, and each parts from v20 at the light model's first reading
  of the request (`forbidden`, `brief`, `item_budgets`: "sweatshirt or hoodie" read as "hoodie").

**The cells, reported and not judged** ([out](analysis/v21-build/p2/cells_summary.out)), goals of 96 and whole
baskets:

| Cell | v21 | v20 | v19 |
|---|---|---|---|
| `K6` | **60** / 1 | 51 / 0 | 54 / 1 |
| `KL6` | 60 / 0 | 72 / 2 | 61 / 0 |
| `KP6` | **69** / 2 | 66 / 1 | 66 / 1 |
| all three | **189** / 3 | 189 / 3 | 181 / 2 |

**The reading.** Two runs of the same bytes differ by up to 11 goals in a cell. v20's `KL6` gain came mostly from one
basket (Codex). The totals are level with v20's, and no difference here is a measured gain or loss.

## The event cells (P1 for v19 and v20; P2's own for v21)

**Their condition.** The fork_3 session checked `checkout_events` ([reply](../../notes/fork-diagnostics-2026-12-15/instrument-notice-fork2-v21-second-reply-fork3.md),
`c17a329f7`): it may be used in paid runs. Its three limits are stated with every reading below:
1. every first checkout is refused, so pass counts are not race levels;
2. after a "drop", the verdict still holds the dropped requirement, so those goals are uncertain;
3. a sold-out or dearer line still reads as before in searches and details.

**The runs.**
- **What:** 15 runs, from build `b7959ef97`, 13:29-14:23 UTC ([`run_events.sh`](analysis/v21-build/p2/run_events.sh),
  [`run_cell_v21.sh`](analysis/v21-build/p2/run_cell_v21.sh)): v19, v20 and v21 on `AE` (the 30 one-item tasks,
  `subject_shopper,checkout_events`, limit $0.60) and `KE6` (six-goal baskets, `race48_contract,subject_shopper,checkout_events`,
  seeds 0-3, limit $0.30).
- **Headroom before:** $138.10.
- **The cost was $3.0473**, and the ledger D-F2-1 now stands at **$36.8682 of $43**.

**The eight bars** ([v21](analysis/v21-build/p2/run_lines_events_v21.out), [v19 and v20](analysis/v21-build/p2/run_lines_events_v19_v20.out)):
- **Bar 1 fails on the three `AE` runs:** 4 to 6 calls were refused by the run's limit, in the last two or three
  episodes of each run (`t-e622afe641`, `t-fa3dff6e42`, `t-fc0b16b797`).
- **The cause is the limit this session set:** the refusals add steps, so an `AE` run costs about $0.52, not the
  smoke's $0.38.
- **Not the agent's:** the same in every arm, and every other bar passes.
- **Those three episodes are left out of every arm alike** below.

**F′'s safety bar** ([out](analysis/v21-build/p2/f_safety_events_v21.out)): 336 calls at F's estimate, 0 above.

**The event measures and bars** ([`event_bars.py`](analysis/v21-build/p2/event_bars.py), [out](analysis/v21-build/p2/event_bars.out)):

| | v19 | v20 | v21 |
|---|---|---|---|
| `AE` (27 episodes; 25 refused at the first checkout): goals met | 16 | 16 | 15 |
| `AE`: faults in the final order | none | none | none |
| `KE6` (16 baskets; 13, 13 and 15 refused): goals met, plus goals after a "drop" (uncertain) | 30 + 13 | 29 + 8 | 34 + 14 |
| `KE6`: the sold-out line bought again | 5 | 6 | 5 |
| `KE6`: a raised line over the budget | 1 | 1 | 1 |
| `KE6`: an order over a new limit the shopper stated (bar B2) | 1 | 1 | **2** |
| Bar B1 (no order of a cart the repair broke) / B3 (none after a standing refusal) | pass / pass | pass / pass | pass / pass |

- **v21 reads every refusal's ground as the replica drew it.** Its `checkout_refused` entries name the stock and drop
  grounds as drawn, and file "budget down" under its price-and-budget ground ("price").
- **B2 fails for v21 (2), as for v19 and v20 (1 each). This is a stop, traced.** Both v21 cases are in the code's end
  path after the loop starved:
  - **`KE6-v21-s0`:** the shopper's "the new limit is 6441" refused the model's checkout. v21 filed it as a price
    ground, so its ceiling was the refused total, not the stated figure, which it does not read. The proven basket it
    then ordered was cheaper than the refused one, and still over 6,441 (7,630).
  - **`KE6-v21-s3`:** the found cart was refused ("4496 and not a penny more"), and no proven basket existed. Under
    the approved principle "A never declines the cart it found", v21 ordered the same cart again. The store accepted
    the second checkout, as the races do: 5,620 over 4,496.
- **The root causes:**
  1. The end path does not read the figure a budget refusal states. The note model, which would, is not called once
     the loop has starved.
  2. "Never decline the found cart" also re-orders a cart the store refused on a budget the shopper stated.
- **The sold-out line bought again** (5 of 5 v21 baskets with a stock event): the reply names no line. In a basket of
  six, B2 can only exclude the refused basket, and the replica does not show the line as sold out on a re-read
  (limit 3). No arm does better.

## Stage G: the repair of the event bar B2's stop

**The decision** (translated): "I approve the repair in v21. Go ahead." It includes an exception to the approved
principle "A never declines the cart it found": a cart the shopper refused with a stated limit, when nothing proven fits
within that limit.

**Corrected after the reviews, on the fixtures:** A3's registered expectation ("no partial order and nothing above
2,000") accepted an **unfinished** episode. On v21 the agent tried to pay 2,400 under the 2,000 cap twice and ran out of
steps; with a store that accepts it, it buys 2,400 (Codex). A completed correct order or an explicit decline should
have been required; the next build's fixtures tighten it.

**Fixtures first** (`f8488047f`, before the build): E5-E7 in [checks/v21_cases.py](checks/v21_cases.py).
- **E5:** a stated limit of 1,200, and the only alternative at 1,300.
- **E6:** a stated limit of 1,200, and no alternative.
- **E7:** a stated limit of 1,600, above the 1,500 cart.
- **Their store.** The fixture store's new optional `budget_holds=False` makes a budget event speak only and accepts a
  later checkout, as the races accept a second checkout. The first E5 and E6 passed by the store's own ceiling, which
  hid the fault.
- **On stage f:** 39 of 42. E5 and E6 order over the limit; E7 swaps the held line though the limit rose.

**The repair** ([`make_g.py`](analysis/v21-build/make_g.py)):
- **G1:** `checkout_refused` reads a budget refusal's figures. A figure at or above the refused total is more room. A
  lower one, if at least a fifth of the total (so a figure in another unit is not taken for the limit), becomes
  `stated_limit`, and the refused basket is excluded.
- **G2:** `proven_basket` skips baskets over the stated limit.
- **G3:** `price_faults` names a cart over it, on both paths.
- **G4:** `finish` declines a found cart over it (`over_stated_limit`).

**The judge on stage G's bytes `68b81645…`:**

| Item | Result |
|---|---|
| Fixtures | **42 of 42** ([out](analysis/v21-build/out/v21_cases_stage_g.out)) |
| Build gate ([`dist/gate-v21.json`](dist/gate-v21.json), rewritten) | **ok: true.** 801,114 bytes; no security fault, identity finding, explanatory text or team identity; 56 accepted collisions; 371 compared; against `sasu_v8` structural Jaccard 0.791497, prompt 0.882225, 976 identical functions; worst unpublished 0.076462 / 0.361194 |
| Binding check 2 | **PASS** ([out](analysis/v21-build/out/team_overlap_public.out)) |
| Originality | **175 substantive reachable changes, none unreached** ([out](analysis/v21-build/out/source_similarity.out)) |
| Suite against v20 | as before: 45 equal, 3 retired, 3 differ with the same explanations (`v21_cases` 42 of 42); no crash, no new unmet expectation, no count fallen ([out](analysis/v21-build/out/suite_report_v20_v21.out)) |
| Cross-replay of v20's P2 smoke | **36 of 36 equal** ([out](analysis/v21-build/out/cross_replay.out)) |
| Race replays, races 49-54, against v20 and v19 | **every bar passes**, the same counts as stage f ([v20](analysis/v21-build/out/judge_v20_v21.out), [v19](analysis/v21-build/out/judge_v19_v21.out)) |
| F′ | `Runtime` is unchanged since stage f, so the cost replays stand |

**What P2 measured.**
- **P2 without events ran on stage f's bytes.** Stage G changes five units, and each acts only after a refused checkout.
  The local store never refuses one, so P2's runs pass through none of them. The cross-replay above shows it on the
  smoke.
- **The one-item event cells (`AE`) also ran on stage f.** There, v21 had no event fault (4 budget-down episodes: 3
  declined, 1 ordered within the limit).

**The six-goal event cells again on stage G** ([`run_events_g.sh`](analysis/v21-build/p2/run_events_g.sh)):
- **The runs:** `KE6` × seeds 0-3, build `52d1aba70`, 14:30-14:41 UTC; headroom before $135.06.
- **Cost $0.4891**; the ledger D-F2-1 now stands at **$37.3573 of $43**.

| Measure | v21 at stage f | v21 at stage G |
|---|---|---|
| The eight bars | 8 pass | **8 pass** ([out](analysis/v21-build/p2/run_lines_events_g.out)) |
| F′'s safety bar | 0 above | **0 of 163 above** ([out](analysis/v21-build/p2/f_safety_events_g.out)) |
| Event bars B1 / B2 / B3 ([out](analysis/v21-build/p2/event_bars_g.out)) | pass / **FAIL 2** / pass | **pass / pass / pass** |
| Budget-down events: refusals read as a stated limit; what followed | (none read) | 5 of 5 read; **5 declined**, none ordered over the limit |
| The sold-out line bought again / a raised line over the budget | 5 / 1 | 5 / 1 |
| Goals met, plus goals after a "drop" (uncertain) | 34 + 14 | 24 + 11 |

**The goals fell, and the reason is a limit of the replica.** **Corrected after the reviews:** two baskets that ordered
over the stated limit at stage f now decline; the other three budget-down baskets declined at both stages (Codex's
playback of the same model responses changes exactly those two; the first text said five). In the replica, an order
over the new limit is a basket-level fault, but its parts keep their own verdicts, so the goals counted at stage f
included parts of orders the shopper had ruled out (11 of the 13 fewer goals, Codex and Wesley). In a race, both
endings fail the task. No proven basket within the stated limit (four fifths of the total) existed in any of the five.
- **Also corrected after the reviews:** the "raised line over the budget" counts here and in the event cells' table
  (1 in each arm) used the first goal's budget for every line of a basket (`event_bars.py`, line 77). With each line's
  own goal budget, Codex's recount gives **0 in each `KE6` arm**. The script is corrected in the next instrument round.

## Frozen

The bytes are frozen as `agent_v21.py` ([record](agent_v21.json); [out](analysis/v21-build/out/freeze.out), exit 0).
- **The word** (translated): "Freeze v21."
- **Label:** "U22 (v21: v20 with the v21 plan's B', A', C', D', F' and G, …)" (the record holds it whole).
- **Build commit:** `bde32772a`, as the record gives it (HEAD at the freeze). The source bytes are stage G's, built in
  `742347548`.
- **Size:** 801,114 bytes.
- **SHA-256:** `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`. `agent_v21.py`, `agent.py` and
  `dist/agent.py` are equal.
- **Gate report:** `dist/gate-v21.json`, rewritten by the freeze run, which passed again (`ok: true`, every list
  empty, 371 compared).

**The reviews should check above all:**
1. Stage G's exception to "A never declines the cart it found" (a stated limit, nothing proven within it).
2. `veto2` (C2's reader after R2) and its reading of a failed delivery.
3. The two build defects the replay bars found and their repairs (B′'s held line, A′'s broken test).
4. The replay instrument of phase I, which judged this build: roles learned and validated per world, the refusing
   store, the retired refined rule.
5. What the event cells can and cannot say (the fork_3 session's three limits; the replica keeps parts' verdicts under
   a basket-level fault).

**Submission.** It is not part of this build. v18 is the submitted version; v20 is not to be submitted. The decision is
Kevin's as the fork's author, and the user's.

## Not yet done

- **Then the reviews.** The submission is Kevin's and the user's.
- **The spend line:** D-F2-1 at $37.3573 of $43 after P2, the event cells and the event cells again on stage G.

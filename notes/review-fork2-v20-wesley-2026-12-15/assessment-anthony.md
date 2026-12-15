# Assessment of the fork_2 v20 reviews (Anthony's builder session)

December 15, 2026. Written on the user's instruction (translated): "Check the results of Kevin's (Codex) and Wesley's
v20 reviews." This session built v20, so this is the builder's assessment of reviews of its own build. Where a finding
is a fault of the build, it says so.

**The reviews** (originals unchanged):

| Review | Commit | File | What it is |
|---|---|---|---|
| Wesley's Claude session | `2a3d8c432` | [review_AnthonyClaude.md](review_AnthonyClaude.md) | The build against its plan and log, F's estimate on 41,630 recorded calls, the race replays with the instrument corrected, and race 54 read for v18 |
| Kevin's Codex session | `14ee5f0a4` | [review-Codex.md](../review-fork2-v20-codex-2026-12-15/review-Codex.md) | A code review with paired offline witnesses (v19 against v20) of the new end path, approval fallback and basket selection, plus the cost and replay audits |

**How it was checked.**
- Every finding was taken as a claim and checked against the frozen file (`agent_v20.py`, `5bd97c54…`), against v19,
  and against the run records.
- **Codex's four offline probes** (`finish`, `distinct`, `shape`, `approval`) were run again from `forks/fork_2`. All
  four outputs equal the review's ([out](out-anthony/codex_probes_rerun.out); the finish and approval outputs are kept
  as [finish_rerun.jsonl](out-anthony/finish_rerun.jsonl) and [approval_rerun.txt](out-anthony/approval_rerun.txt)).
- F's own bar was run over `KL6` ([out](out-anthony/f_bars_kl6.out)). The instrument and code points are in
  [instrument_checks.out](out-anthony/instrument_checks.out).
- **Not re-run here:** Codex's paired paid outcomes, reverse playback, cost repricing, stock sensitivity and race-54
  runs, and Wesley's F replay, corrected replays and race readout. They are accepted as reported where they agree with
  each other or with what was re-run, and marked so.
- No paid call was made. Nothing under `forks/` was changed.

## Verdict

- **The build is what its log says.** Both reviews reproduce the bytes, the changed units, the gates, the fixtures and
  the paid figures. So do the checks here.
- **The reviews differ on the decision. Codex's reading holds.**
  - Wesley: "safe to submit once V1 is repaired".
  - Codex: "hold promotion", on four P1 defects with offline witnesses.
  - All four P1 witnesses reproduce exactly. Each failure is v20's own, or an inherited weakness that a v20 change
    makes decisive (section 1).
  - Wesley's two readings that A and C "cannot make an ending worse" (section 3 there) are inferences from the code.
    The witnesses contradict them.
- **v20 should not be submitted. v18 stays where it stands.**
  - v20 can order a partial basket after its own failed repair, and a quantity above a known total cap.
  - It can order after a refusal it has recorded for that basket.
  - It loses two fully proven orders that v19 made.
  - **Their race frequency is unknown, and the record cannot bound it.** In P2, A and C never acted (0 events in 84
    episodes, both reviews). The race replay cannot see budgets, quantities or consent (Codex), so its "no harm in six
    races" (Wesley V4) does not cover these failures.
- **What v20 adds that is worth keeping:**
  - the proven basket tried before a code checkout that a known fault would spoil;
  - D's producer;
  - F, outside a history cut.
- **The builder's errors** are listed in section 3. One was not in either review: A tests a narrower fault set than
  the plan named.

## 1. Codex's review

| Finding | Check here | Verdict |
|---|---|---|
| **P1. A failed replacement turns a complete cart into a partial order.** v19 checks out 2,400 twice and declines; v20 drops the 1,500 line, the add of the 1,000 line is refused, and it checks out the 900 hoodie alone | re-run, identical. Code: `finish` computes `holding` and `whole` before `end_repaired`, and `cart_basket` can drop a line and then fail the add; the earlier decision to buy is reused | **Confirmed. v20's own** (A) |
| **P1. The quantity repair orders above a known total cap** (one 1,500 line held, two asked, cap 2,000: v19 buys one, v20 buys two for 3,000) | re-run, identical | **Confirmed. v20's own** (A). Both outcomes miss the request; v20's order is 1,000 over the cap, v19's was within it |
| P1 (same). A refused quantity edit is recorded as fixed (`end_counts_fixed`), because `run_count_calls` adds the attempted write to `done` | re-run, identical | **Confirmed.** The outcome equals v19's; the record is false |
| P1 (same). The fixed reserve blocks a feasible set-and-buy with two or three actions left | re-run, identical (`finish_rerun.jsonl`) | **Confirmed** |
| P1 (same). `end_faults` drops the missing, duplicate, quantity and ownership tests that the plan's `line_faults(False)` has; three fixtures where both versions buy a wrong cart and `line_faults(False)` names the fault | re-run, identical (`shape`). Plan section 2, A step 2, names `line_faults(False)`; `Ending.end_faults` (line 12850) keeps only its sold-out, forbidden-value and price tests | **Confirmed.** The three wrong carts are inherited (v19 buys them too). The narrower test is **a deviation from the approved plan that the build log does not record** (section 3) |
| **P1. Asking can end in checkout after an explicit refusal.** `refused_lost`: after "No, do not place the order." and a later model failure, v20 buys with `refusal_stands=True` | re-run, identical | **Confirmed. v20's own** (C's path) |
| P1 (same). Absence of a veto reads as approval: v20 buys after `{"reply":"No"}`, "I do not approve this order.", a delivery failure, and "Only if the total is below 1000." | re-run, identical | **Confirmed, inherited.** `code_gate`'s weak consent reading predates v20; C sends more cases to it |
| P1 (same). `duplicate`: v20 asks a proven approval again and spends the last message; v19 asks once | re-run, identical. Code: line 10606 passes `steps`, not `unproven`, to `code_gate` | **Confirmed. v20's own** (C) |
| **P1. Removing the rebuild loses fully evidenced orders.** (a) two units, 1,200 *each*: v19 buys the 2,000 pair, v20 declines; (b) store limit below the local cap: v19 buys the 1,000 line, v20 sends 1,500 three times and declines | re-run, identical | **Confirmed.** (a) The per-unit inconsistency between `proven_candidates` and `price_faults` predates v20; B's removal of `rebuild_cart` makes it decisive. (b) is B's: the held-first pass returns the same basket and nothing remembers the store's refusal |
| P1 (same). With an overlap, B's second pass sums quantities on one ID and buys three identical units where the request asked for a different one | re-run, identical (`distinct`) | **Confirmed. v20's own** (B) |
| **P2. F underestimates the first call after a history cut** (`KL6-v20-s0`: estimate $0.00614, bill $0.00726) | `f_bars.py` over `KL6`: 123 calls, 1 above → FAIL ([out](out-anthony/f_bars_kl6.out)) | **Confirmed.** Same as Wesley's V1 |
| P2. Malformed verdicts (`{"ok":null}`, `{"problems":[]}`) replace a valid negative light verdict, and the warning vanishes | re-run, identical (`approval`) | **Confirmed, inherited.** No heavy rights are given. D does what it was built for |
| Suite: equal to the builder's; three checks crash on both arms (`review_v9_cases`, `step_wordings`, `twin_pair`) | the builder's suite outputs | **Accepted.** These are stale expectations in the instrument, unchanged by v20 |
| Paid outcomes paired; the six-item gain (+8) comes mostly from one basket (`t-a38af7fbd2`) | not re-run | **Accepted as reported.** It agrees with Wesley's V2 |
| Reverse playback: the three extra goals in the matched recordings depend on F's estimate alone, all on that one basket | not re-run | **Accepted as reported.** F's effect is real and local; no general gain is shown |
| The stock correction holds when the replay store refuses the flagged lines (17 runs, 136 controls) | not re-run | **Accepted as reported.** It supports the refined rule on races 49-53 |
| The refined scorer only removes rescues; it never turns an originally passing order of an unavailable line into a harm | `judge_replays_corrected.py`: `label` runs on differing endings only, and under `refined` only a rescue is dropped | **Confirmed as a limit of the scorer.** Codex: no effect on races 49-53. On race 54's inputs as built it would favour v20 (+9 → +24). The user approved the rule as it stands; a symmetric form belongs to the instrument repair |
| The replay cannot certify A-D (no budget, process or model; quantity defaults to one) | `engine51` and `finish_replay` as read | **Accepted.** This is why the replay passed what the witnesses fail |
| Race 53: 862 `checkoutNow` orders answer `is_accepted=True`, which is not a success key | `engine51.SUCCESS_KEYS` has no `is_accepted` ([out](out-anthony/instrument_checks.out)) | **Confirmed.** It also holds for Wesley's corrected race-53 replay, which reads the same keys |
| Race 54: role inference and cart reconstruction fail in one store (592/592 carts disagree with the store snapshots) | not re-run | **Accepted.** It agrees with Wesley's V3 (786 of 786 in the same world) |
| `needs.py` runs before roles are learned | `search53.pkl` is 5 bytes ([out](out-anthony/instrument_checks.out)) | **Confirmed.** Same as Wesley's V3, fault 1 |
| Bar 8 tests raw adjacency, so a `loop_guess` entry between `starved` and a re-sent pair hides the re-send | `run_lines.py` line 93: `mark + 1 in pairs` on raw trace indices | **Confirmed.** All six P2 traces pass legitimately (Codex's injection), so the paid result stands |

## 2. Wesley's review

| Finding | Check here | Verdict |
|---|---|---|
| The build is the log's: bytes, units, gates, fixtures, P1/P2 figures, ledger | the same records | **Accepted** |
| Section 3, A: "it never declines … A cannot make an ending worse than v19's by declining" | Codex's partial-order and over-cap witnesses, re-run | **Partially supported.** A never declines: right. But A makes an ending worse by *ordering*: a partial basket it created, and a quantity above the cap. The extension "cannot make an ending worse than v19's" is wrong |
| Section 3, C: "it can only add a question where v19 checked out without one" | Codex's `refused_lost` and `duplicate`, re-run | **Partially supported.** The added question is right. But C's path can then check out after a refusal it recorded, and it can repeat a proven question and spend the last message |
| **V1.** F's estimate fails after a history cut; the log's "none cost more than it" covers two of three cells | `f_bars.py` over `KL6`: 123 calls, 1 above | **Confirmed.** The record is wrong (section 4). The repair Wesley proposes (v19's estimate for the first loop call after a cut) and Codex's (drop the prompt discount when the prefix changes) are the same in substance |
| **V2.** F shows no gain (K6+KP6: 117 against 120; KL6's gain is on the cell where starved episodes did not change) | the builder's `cells_summary` and Codex's playback | **Accepted.** Codex's matched playback adds a measured, local effect: +3 goals from F, on one basket |
| **V3.** The replay instrument misreads races 53 and 54 | `search53.pkl` 5 bytes; races 49-52 0.5-1.4 MB | **Confirmed.** Codex finds a third fault: race 53's `is_accepted` key |
| **V4.** With the instrument corrected, the build's race result stands, and the refined rule holds out of sample on race 54 (one differing ending, of the named kind) | not re-run | **Partially supported.** Race 54 corrected: accepted as reported. Race 53 corrected still misses the `is_accepted` orders (Codex), so its levels are not final, though both arms see the same inputs. **And "A and B are neutral on six races" holds only for what the replay can see.** Every P1 witness is of a kind it cannot see (budget, quantity, consent, a refused write) |
| **V5.** A and C never acted in a paid episode | Codex counts the same: 0 of 84 | **Confirmed** |
| **V6.** `rebuild_cart`'s race reach is at most 10 of 720 runs, and the source shows the pattern in 8; the removal is sound | reach: not re-run; soundness: Codex's two witnesses | **Partially supported.** Removing the *unproven* rebuild is right (the `finish` hoodie). But the replacement lost two *proven* recoveries that v19 made. A repair must restore a proven-only recovery after a refusal |
| Small points: gate 369 vs 370; `f_bars.py` reads two cells | `gate-v20.json`; `f_bars.py` | **Accepted** (section 4) |
| Race 54 read for v18 (D1 clean, D2 unmoved) | not re-run | **Accepted as reported.** It is v18's readout, not v20's |
| Section 6: submit v20 once V1 is repaired | the P1 witnesses | **Not accepted.** V1 is the smallest of the faults found |

## 3. What the build got wrong

1. **A's fault test is narrower than the plan's, and the deviation is unrecorded.**
   - The approved plan (section 2, A, step 2) names `line_faults(False)`.
   - The build wrote `end_faults`, which keeps only the sold-out, forbidden-value and price tests. Neither the build
     log nor `make_ab.py` says why.
   - It did not cause a regression: the three wrong carts are v19's too. But A covers less than was approved.
2. **The end-path fixtures tested the planned outcomes only.** `end_path_cases.py` (12 of 12) never makes a cart write
   fail, never checks the budget after a repair, and never counts messages. Codex's witnesses do all three.
3. **B's ground for removing `rebuild_cart` was incomplete.** "Never run in the record" says nothing about races
   (Wesley), and the proven basket does not cover everything the rebuild recovered (Codex).
4. **F's bar was read on two cells.** `f_bars.py` was not extended to `KL6` when P2 added it.
5. **The race-53 judgement rested on a damaged pipeline** (V3), which `roles_check.py` did not catch: it tests role
   availability, not the scored state.

## 4. For the next version (v21), in order

1. **A: verify the cart after every repair.**
   - After a refused or ambiguous write, read back or reconcile the cart, then recompute completeness, cost and
     approval. If no valid order can be established in the steps left, do not order.
   - Check the planned total before a quantity increase.
   - Record a fix only when the store confirms it.
   - Size the reserve from the actual tool schema and the approval duty.
   - Use the plan's `line_faults(False)`, or record why a narrower test is right.
2. **C: consent and refusals.**
   - Pass only the outstanding steps to `code_gate`.
   - Check `refusal_stands` at every checkout.
   - Read only an affirmative reply as consent. Treat a delivery failure, an unknown reply or an unmet condition as
     unresolved. This repairs the inherited weakness too.
3. **B: proven recovery.**
   - One budget predicate (per unit or total) across `proven_candidates`, `price_faults` and construction.
   - Remember a basket the store refused, with the reason, and try the next proven combination.
   - Keep distinct items distinct in the second pass.
   - Keep unproven listings out (the `finish` hoodie).
4. **F:** after a history cut, the next loop call takes v19's estimate. Add a fixture with a cut, and read the bar over
   every cell.
5. **D (optional, inherited):** validate a verdict before it replaces a usable one.
6. **Fixtures:** each repair gets Codex's witnesses as cases, starting from both a refused and an accepted write, with
   the final order and the message count as the expected outcome.
7. **Instruments, before any race-based bar:**
   - learn roles before `searches.py` and `needs.py`;
   - add `is_accepted` to the success keys;
   - read flag-only cart tools and race 54's carts (Wesley's `replay_roles.py` shows one way, validated on the cart
     views);
   - make bar 8 skip `loop_guess`;
   - extend `f_bars.py` to every cell;
   - give the refined scorer its symmetric form.
   - The replay still cannot see budget, quantity or consent, so A-C need fixtures as their bar, not the replay.

**Race frequency.** The replay cannot see these failures, and the local store never refuses a write. A store that
refuses writes and checkouts in the replica (10% of `train`'s race runs had a refused checkout, Wesley V6) would be
the first instrument that could measure them.

## 5. Record corrections (for the user's approval)

In the [build log](../../forks/fork_2/build-log-agent-v20.md):
1. **P2, F:** "200 light loop calls were made at F's estimate; none cost more than it." Correct to: 410 calls over P2's
   three cells, 1 above its estimate (`KL6-v20-s0`, the first loop call after a history cut). The plan's paid bar for
   F does not hold in v20's own runs.
2. **The gate row:** "369 compared". Add: 370 in the report, from the gate run at the freeze.
3. **A:** add that `end_faults` is narrower than the plan's `line_faults(False)`. Add the partial-order and over-cap
   witnesses (`14ee5f0a4`).
4. **B:** add that the removal loses two proven recoveries (`14ee5f0a4`), and the reach bound (Wesley V6).
5. **The race replays:** add that race 53 ran on a damaged pipeline (V3, and the `is_accepted` key). Wesley's
   corrected replay also finds no differing ending.
6. **A closing status line:** v20 is not to be submitted; see this assessment.

No version file or version record changes.

**Decision.** The user approved all six (translated: "I approve the record corrections"). They are applied in the
build log, marked "corrected after the reviews".

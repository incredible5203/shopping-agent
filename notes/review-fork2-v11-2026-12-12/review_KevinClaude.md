# fork_2 after race 51: the root cause of the race gap, and v11 (Claude review)

**Written.** December 12, 2026, about 03:50-04:30 UTC, by Wesley's Claude session (marked `_KevinClaude` at the
user's request).

**For.** The user and Kevin's builder session.

**The question.**
- `train` v2 (fork_2 v8, `1dab23ef`) was eliminated in race 51, and the source `sasu_v8` won the race again.
- Why does our line score below its own source in races?
- What does v11 (`731d6dfa`) change about that?

**What is known about race 51.** The user's screenshot (the episode logs are not public):

| | Score |
|---|---|
| `train` v2, race 51 | 21.7% (−5.2 pp against the field, so the field is about 26.9%) |
| Crucible Labs (100% inference) | 24.4% |
| tao.bot (41% inference: API credit ran short during the run) | 18.9% |
| 3-race weighted | 23.8% |
| `sasu_v8` | first |

- **The clean validator alone** is still about 2.5 pp below the field.
- **Race 50, for comparison:** `train` v1 (fork_2 v0) scored 0.3389, rank 108 of 171; `sasu_v8` scored 0.3778,
  rank 32.
- **Our forks scored below the source in both races.**

## 1. Summary: the root cause

**The root cause is in how the line was built and judged, not in one function.**
1. Every change was judged against our own earlier versions.
2. It was judged on an instrument that measures the qualifying world.
3. The source was never in the measurement after December 10, 07:51 UTC.

So deviations from the source were kept without evidence that they beat it in the race's dominant task shape. The
race shows they do not.

| # | Root cause | Evidence | In v11? |
|---|---|---|---|
| **RC1** | **The baseline was wrong.** After run11 (December 10, 07:51 UTC, build `e9a87e638`), `sasu_v8` never ran again. Runs 12-63 compare fork versions with each other. v8 was submitted on readings against v0, v6 and v7. | The control slot `forks/fork_2/control/agent_v8.py` (`5f958d10`) appears only in runs 01-11 (section 2.1) | **Yes.** v11's smoke reads against v0, v6, v8 and v10 |
| **RC2** | **The instrument measures the wrong world.** The replica is the qualifying snapshot: 27 of its 30 tasks are single-item, and 3 are decline tasks. The race is mostly several-item tasks: race 49 had 62 of 90, and `sasu_v8` passed 58% of single-item episodes against 12.9% of several-item ones. The only several-item measurement is six four-goal "baskets" built from qualifying tasks. | Section 2.2 | **Yes** |
| **RC3** | **Our deviations sit in exactly that shape.** P-D asks one property per question in several-item tasks when messages are tight; the source always stacks. Race 50's paired comparison loses at the dialogue stage. The deviation was kept when race 50 contradicted it, because the evidence was "world-dependent". | Section 3.1 | **Yes.** `coverage_short` → 1 is in v0, v8 and v11 |
| **RC4** | **The interview layout was replaced.** v2-v8 replaced the source's consecutive blocks with A'. | On the subject-rule measurement, A' draws 19 and 20 of 32 held-back properties against 23 and 23 (practice world, qualifying); the race-calibrated position model says the opposite (section 3.2) | **No.** v9-v11 restored the source's layout |
| **RC5** | **The decision surface kept growing.** Kinds the source does not have, and those among them that stop, hold, swap or end a purchase: v0 14 (8), v8 36 (25), v11 52 (37). They fire in 10-17% of single-item replica episodes and in **every** several-item basket episode. Their net effect against the source was never measured. | Section 3.3 | **Larger** |
| **Context** | **tao.bot's credit outage** (41% inference) lowered one validator's score. It is not ours to fix. The clean validator alone is still below the field. | The screenshot | — |

**What follows.**
- Two of the race-50 diagnoses, the stage losses and the several-item asking, were measured before v2. They were
  not acted on as deviations from the source to remove. Instead they were treated as new defects to fix by adding
  rules.
- The line grew from 713 kB (source) to 799 kB (v8) and 836 kB (v11). Its structural similarity to the source fell
  to 0.798 (v8) and 0.756 (v11). The team's gate allows up to 0.98, so this distance was chosen, not forced.

**On v11.**
- It is a careful fix of the v10 review findings: all 39 checks pass, including `review_v10_cases` 25/25.
- It restores the source's question layout.
- **It keeps RC1-RC3 and enlarges RC5.**
- **Recommendation:** do not submit it before it is compared with `sasu_v8` on race-shaped tasks (section 5).

## 2. The development loop

### 2.1 The baseline (RC1)

| Runs | When (UTC) | Slots | What it showed |
|---|---|---|---|
| run03, run10 | Dec 10, 03:06-07:51 | `sasu_v8` against early fork_2 builds, replica | 27/30 against 8/10; 26/30 against 27/30 |
| run04, run05, run07, run08, run11 | Dec 10 | the same, baskets | 13/15 against 11/15; 8/10 against 8/10; 1/6 against 1/6; 0/6 against 0/6; 0/6 against 2/6 |
| run12-run63 | Dec 10-12 | fork_2 versions only | v0, v6, v8, v9, v10 and v11 against each other |

- **The record ends before the line was built.** The last head-to-head is on builds older than v0. Every version
  since was gated by "no regression against the baseline", meaning v0, v6 and v8.
- **The subject-shopper replica (I1)** was calibrated with v0 and v8 (run53). `sasu_v8` was never put on it.
- **What follows.** No instrument we have can say whether any version from v2 to v11 beats the source, even on our
  own replica.

### 2.2 The instrument (RC2)

| | Qualifying replica (our instrument) | Race 49 (the race's shape) |
|---|---|---|
| Tasks | 30 | 90 |
| Several-item tasks | 0 (27 single-item, 3 decline tasks) | **62** (14 two-item, 28 three-item, 17 four-item, 3 five-item) |
| `sasu_v8` pass rate | 26-29 of 30 on the replica | 58% single-item, **12.9% several-item**, 25% overall |
| Failure class that decides | — | process requirement missed: 72% of `sasu_v8`'s failures, 83 of its 108 several-item failures |

- **What the 26-29 of 30 measures.** The part of the race where every agent does well.
- **The only several-item reading** is six baskets of four qualifying goals, answered by the qualifying shopper.
  - Their size cannot separate two agents (the README's own note, "Six baskets per slot cannot separate the two
    agents").
  - The early P-D reading came from these six baskets: the replica's pacing shopper answered the source's
    two-property questions with pacing complaints.
  - The README records two limits of that reading: its pacing rule is unverified against races (it even counts "or"
    inside an item's name), and six baskets cannot separate the agents.

## 3. Where our line differs from the source in the race's shape

### 3.1 RC3: one property per question in several-item tasks (P-D, since v0)

**The code.**
- v0, v8 and v11 all have `list_now`:
  `if len(self.items) > 1 and self.coverage_short(): return 1`.
- The source has no such branch. It always asks a pair or a wider list, and it narrows only after a pacing reply
  (`lists_off`).

**Race 50, paired** (`forks/fork_2/analysis/race50_paired_train_sasu.out`, `phase0-race-process` section 7f):
- **Questions in several-item tasks.** `train` v1 asked 256 single-property questions and 32 stacked ones;
  `sasu_v8` asked 31 single and 257 stacked.
- **Passed episodes:** 61 against 68.
- **Tasks with different outcomes, by the first stage that differs:**
  - dialogue: 3 better, 5 worse;
  - ending: 1 better, 4 worse;
  - choice: 4 better, 2 worse.
- **Conversion.** Where both heard every held-back requirement (17 of 76 episodes), `train` v1 passed 9 and
  `sasu_v8` 14.
- **Example.** In `t-12f3979bfb`, the single question "What closure would you like for the knee boots?" drew a
  confused reply. The source's "What closure or material …?" drew out the held-back material.

**Why it was kept.** The direction note lists "stacking questions in several-item tasks (+4.8 points in race 50,
−3.1 in race 49)" under "not built (world-dependent)".
- Race 49's shoppers answered stacks with pacing replies; race 50's did not.
- That is the user's principle in reverse. A rule that wins only in one race's environment is a fit to that
  environment.
- When the evidence on a deviation is mixed, the burden is on keeping the deviation. The source's behaviour, stacking
  with `lists_off` after a pacing reply, already adapts to both races. P-D pre-empts one race's shopper.

### 3.2 RC4: the question layout (A', v2 to v8)

**The change.** v2 replaced the source's consecutive blocks (`left[:width]`, `control/agent_v8.py` `next_ask`) with
A': ranks 1-3 lead, and the rest follow. That rested on a per-message association from race 50 ("the position
matters, not the width").

**The measurement** (the builder's `checks/lead_allocation.py`, rerun here on v11, [out](out/alloc_v11.out)):

| Arm | Practice world (race generator) | Qualifying |
|---|---|---|
| A' (v8, submitted to race 51) | **19/32** | **20/32** |
| Consecutive blocks (the source, v0, v9-v11) | **23/32** | **23/32** |

**The race-calibrated position model disagrees** (`checks/race_shopper.py`, v9 review): on long plans it rates A'
5-6 points higher, because it has no decoys.

**The verdict.** RC4 is a likely contributor to race 51, not a proven one. It is the one deviation v9-v11 already
removed.

### 3.3 RC5: the decision surface

[decision_surface.py](scripts/decision_surface.py) ([out](out/decision_surface.out)) reads every trace kind each
agent can record. It reads the source as text and never runs it.

| | Kinds | Not in the source | Of those, on stopping, holding, swapping or ending a purchase |
|---|---|---|---|
| `sasu_v8` | 176 | — | — |
| v0 (`train` v1, race 50) | 190 | 14 | 8 |
| v8 (`train` v2, race 51) | 212 | 36 | 25 |
| v11 | 228 | 52 | 37 |

**Where they fire, on recorded runs:**
- **v8 on single-item replica tasks:** in 3-4 of 30 episodes (run48, run53), mostly correct.
- **v11 on single-item replica tasks:** in 5 of 30 (run62).
- **v11 on several-item baskets: in 6 of 6 episodes** (run63). The commonest were `check_overruled` 4, `pick_swap` 3
  and `ruled_swap` 2. 3 of 6 baskets were complete.

**What this shows.**
- Each added kind was built to remove a defect seen in one case, and judged by a replay of that case.
- In several-item tasks they act in every episode. Their net effect there has never been measured against the
  source.
- The race-50 conversion gap (9 against 14 with every requirement heard) is consistent with this. But it cannot be
  attributed to one kind from the public record.

## 4. v11 as built

**Checks this review reran** on `731d6dfa` ([checks_on_v11.out](out/checks_on_v11.out),
[gate_team_v11.out](out/gate_team_v11.out)):
- **fork_2's checks:** all 39 agent checks pass, among them `review_v10_cases` 25/25, `review_v9_cases` 23/23,
  `authority_r1_r2` 13/13, `purchase_validation` 7/7 and `d123_replay`.
- **Gate** `ok`: 835,888 bytes, `sasu_v8` structural Jaccard 0.756.
- **Team check** `ok`: at most 0.0126.
- **The interview:** consecutive blocks, 23/32 and 23/32, the source's layout.

**The builder's smoke** (run62-63): 28/30 with held-back reveals 5/8, and baskets 19/24 goals. As with every smoke
since run12, `sasu_v8` was not in it.

**What v11 does and does not do about the root causes:**
- **Fixes:** RC4. It also fixes the v10 review's W1-W9 and Codex's findings.
- **Keeps:**
  - RC1: no `sasu_v8` baseline;
  - RC2: no race-shaped instrument;
  - RC3: P-D.
- **Enlarges:** RC5, with 37 acting kinds against v8's 25.

## 5. Countermeasures, in order

1. **Put the source back as the baseline (RC1).**
   - Run `sasu_v8` on the subject replica and the baskets, paired with v11 on the same tasks and seeds: about $0.50,
     the same commands as run62-63.
   - From now on, every smoke carries the source.
   - A version that does not beat the source on the race-shaped instrument (item 2) is not submitted.
2. **Build the instrument for the race's shape (RC2).**
   - **The material.** A practice-world replica from the D44 data: the race generator's own tasks, read as data,
     never as world code.
   - **What it holds:** several-item tasks, 2-4 messages, held-back points per item with the task's own subject
     list, and the process requirements.
   - **The shopper:** the measured one-subject rule, in two variants, with pacing replies to stacks (race 49) and
     without (race 50).
   - **The reading.** Race 49 and race 50 disagreed, so a change must not lose in either variant.
3. **Revert deviations whose evidence is mixed or missing.** The burden is on the deviation.
   - **P-D first (RC3).** Race 50 measured against it. Race 49's gain is what the source's `lists_off` already
     recovers after a pacing reply.
   - **Then the purchase layers that fire in every basket** (`check_overruled`, `pick_swap`, `ruled_swap`, the D2
     paths, the P1 holds). Measure each by ablation against the source on item 2's instrument, and keep it only if it
     does not lose in either variant.
4. **Change by subtraction before addition (RC5).**
   - The next version should be v11 minus the packages without race-shaped evidence, not v11 plus new rules.
   - The gate's 0.98 ceiling leaves wide room to stay much closer to the source and still pass originality.
5. **Keep the evidence rules that held.**
   - Decision replays judge whether code does what it means.
   - The race-shaped paired comparison against the source judges whether it should be there.

**For the next submission window** (from 09:38 UTC), if a version must be chosen before items 1-2 exist:
- **v11 is not shown to beat the source anywhere.**
- **The smallest evidence-backed step** is v11 with P-D removed, plus the paired source run of item 1.
- **If the user wants a submission sooner,** that version, measured against `sasu_v8` on the subject replica and
  the baskets, is the defensible one.

## Files

| Script | What it shows |
|---|---|
| [scripts/decision_surface.py](scripts/decision_surface.py) | Trace kinds per agent against the source (read as text), and how often the added ones fire in recorded runs |

- Rerun here:
  - the v9 review's `alloc_robustness.py` on v11 ([out/alloc_v11.out](out/alloc_v11.out));
  - every fork_2 check, the gate and the team check.
- The race-50 figures are the builder's own analysis files in `forks/fork_2/analysis/`.
- Nothing here ran `sasu_v8`, and nothing made a paid call.

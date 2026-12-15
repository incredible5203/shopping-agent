# fork_3 `agent_v4.py`: build log

Kept by Anthony's builder session.

**The instruction** (December 15, 2026, translated): "Make the fork_3 update plan and tell me its contents. You take
charge of the build and carry it out." Recorded in AGENTS.md, "Roles" (fork_3 update build). The plan is
[update-plan-agent-v4-2026-12-15.md](update-plan-agent-v4-2026-12-15.md) (`a32bdd385`).

**Status.** Built; offline gates and fixtures pass; **J3 + J4 pass every binding bar; JC keeps C out; not frozen**. The first build (`ab189881a`) was
reviewed by the builder before any paid call and rebuilt with one correction to B (below, "The builder's review"). The paid judges below are registered
before any paid call and wait for the user's instruction (fork rule 8).

## The build

[`make_v4.py`](analysis/v4-build/make_v4.py) ([out](analysis/v4-build/out/make_v4.out)) reads v3's bytes (`58bf45d2…`,
built in `9b48e488a`) and writes `forks/fork_3/agent.py`.

| | Change | Where |
|---|---|---|
| **A1** | The wrap-up reads the answers of the order and end gates. On "not yet" (the shopper's reply changes the task, or a hold) with `again`, the gate's text goes back to the loop, as the model's own checkout does. Without `again` the order gate places no order and the episode ends without a purchase: the decline review's and the strict rescue's code orders are skipped too. The end gate without `again` ends as before | `Cairn.finish` |
| **A2** | A code cart write counts only when the store took it (`Cairn.cart_took`): not when the answer carries a failure key with a value or is a lone false, looked for through single-key wrappers; not when the answer names known listings but not the listing an adding write named. On a refused write `fill_short_cart` returns False before any note, `place_lines` observes the answer and returns '' before the checkout, and `cheaper_set` stops and returns a "Not run yet" text that `run_calls` gives to the loop instead of going on to the checkout | `Cairn.cart_took` (new), `Cairn.fill_short_cart`, `Cairn.place_lines`, `Cairn.cheaper_set`, `Cairn.run_calls` |
| **B** | One exclusion test (`_shuns_ok`): for a must whose value starts with "not", "no", "without", "anything but", "anything except", "other than", "except" or "excluding", a listing meets it when a field named for the property states a value and no field named for the property contains every word of the excluded value. A value whose excluded part starts with a limit word ("no more than 200 cm") is a limit and gets None, and so does any must whose numeric test reads `broken`. `states_needs` and `_v16_fit` accept an exclusion must when it holds; every other must keeps v3's test, and an exclusion must v3's test accepted is still accepted | `_shuns_ok` (new), `Cairn.states_needs`, `_v16_fit` |

**The result.** **898,325 bytes, SHA-256 `cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed`.**
- Seven units changed, two added (`Cairn.cart_took`, `_shuns_ok`), none removed; the module level is unchanged.
- 1,675 bytes under the 900,000 limit.

**The C arm** ([`make_v4c.py`](analysis/v4-build/make_v4c.py), [out](analysis/v4-build/out/make_v4c.out)): v4 with
the first condition of the one-partner guard in `KmAsk.scarce_partner` removed (`self.msg_limit > KM_SCARCE_MESSAGES`),
so a hinted property gets one partner at a budget of three or more (one item, lists on, two or more messages left).
It is kept as [`analysis/v4-build/agent_v4c.py`](analysis/v4-build/agent_v4c.py), **898,286 bytes, SHA-256
`0ccd55bfe8d822150b517dfbb09b8da3214e0eb8eaf16310145d3d110eef6b3e`**, and enters v4 only through judge JC.

### Where the build departs from the plan, and why

1. **"non" is not an exclusion prefix.** The plan listed "non-X". "non-stick" and "non-slip" are values a shopper
   wants, and treating them as exclusions would let a listing that states any other coating or sole meet them.
2. **A1 without `again` also skips the decline review's and the strict rescue's code orders.** The plan said "the
   episode ends by the end path". The first build left those two paths on, since their orders pass the gate again in
   `place_lines`. The fixture showed the order going through: on a second run the gate reads a verdict with no call as
   "nothing left to do" (`Cairn.gate`), so the order the shopper refused was placed by the rescue. Skipping both paths
   when the order gate said "not yet" without `again` is the plan's own rule ("a shopper's refusal never becomes an
   order").
3. **A2's failure test does not use `_failed`'s lone-string rule.** `_failed` also reads a one-key answer with a short
   string value as a failure, which would refuse `{"status": "added"}`. Race 53's cart answers (1,500 bodies read)
   come in four shapes: the whole cart (`selection_items` or `current_selection`), `{"worked": true}`, and both wrapped
   beside a list of store notes (for example "no pieces are left on the shelf"). The test reads failure keys
   (`FAIL_KEY`) and a lone false, and the cart's listing ids.

## Offline gates

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v4-build.json`](dist/gate-v4-build.json), [out](analysis/v4-build/out/gate_v4_build.out), all public agents) | **pass** (`ok`): size, `agent_main`, no security fault, no identity finding, no explanatory text, no team identity. The four inherited names as before. Worst unpublished similarity 0.080 structural and 0.381 prompt, as v3 |
| Originality ([source_similarity.out](analysis/v4-build/out/source_similarity.out)) | v4: **38** substantive reachable changes (29 changed logic, 9 added), none unreached; structural Jaccard 0.925 against XING v2, prompt 0.987. The arm: 39, none unreached |
| Binding check 2 ([team_overlap_public.out](analysis/v4-build/out/team_overlap_public.out), [team_overlap_extra.out](analysis/v4-build/out/team_overlap_extra.out)) | **pass.** Every function and paragraph shared with fork_2 (v0-v19, its dist, its working source, which is v19's bytes, and the other session's untracked v20 trial file `analysis/v20-prep/e-trial/v19e.py`) also occurs in a public agent; nothing shared with the six. The new units `cart_took` and `_shuns_ok` are fork_3's own. The arm differs from v4 by one removed condition and was not run separately |
| v3's fixtures on v4 ([out](analysis/v4-build/out/guard_fixtures_v3_on_v4.out)) and on the arm ([out](analysis/v4-build/out/guard_fixtures_v3_on_v4c.out)) | **42 of 42** each |
| v4's fixtures ([guard_fixtures_v4.py](analysis/v4-build/guard_fixtures_v4.py), [out](analysis/v4-build/out/guard_fixtures_v4.out)) | **24 of 24** |
| v4's fixtures on v3 ([out](analysis/v4-build/out/guard_fixtures_v4_on_v3.out)) | 9 of 24: exactly the 15 checks of A1, A2 and B that require v4's behaviour fail; the accepted branches and the unchanged cases (the numeric limit's v3 verdicts among them) pass |
| The arm's fixtures ([out](analysis/v4-build/out/guard_fixtures_v4_arm.out)) | **29 of 29**. On v4 ([out](analysis/v4-build/out/guard_fixtures_v4_arm_on_v4.out)) exactly the one check of C fails |

**What the fixtures cover** (each runs the fork's code with a scripted client):
- **A1** (Codex's approval probe): approval given, with and without `again`: ordered as in v3. Approval refused with
  `again`: no order, the gate's text returned. Refused without `again`: no order; the episode declines.
- **A2** (Codex's refused-write probe and the other two writes): `fill_short_cart`, `place_lines` and `cheaper_set`,
  each accepted (orders or swaps as in v3) and refused (no order, nothing recorded). `cart_took` on race-style answers:
  `{"worked": true}` taken, `{"worked": false}` not; a cart with a sold-out note that lacks the written line not
  taken; a removal taken; an answer naming no listing taken; a wrapped error not taken.
- **B**: "material: not leather" met by a listing stating knits, not by one whose `material_filter` says "pu leather",
  not by one that does not state the material, in `states_needs` and in `_v16_fit`; "color: brown" unchanged; "not 2
  pin" met by 3 pin and not by 2 pin; "non-stick" not read as an exclusion; "length: no more than 200 cm" never met
  by 250 cm in either path, and 150 cm keeping v3's verdicts; "not longer than" and "no less than" read as limits.
- **C** (arm): at a budget of three, a hinted property's first message carries one partner ("What material or colour
  …"); budget two as v4; two items, lists off, and the last message: the hint alone, as v4.

### The builder's review of the first build (before any paid call)

- **What was wrong.** In the first build (`ab189881a`, `d0d250dd…`) `_shuns_ok` read every value that starts with
  "no" or "not" as an exclusion. A limit worded that way ("length: no more than 200 cm") then counted as met by any
  listing that states the property: a 250 cm listing met it in `states_needs`, and in `_v16_fit` a `broken` numeric
  verdict was overruled. Shown by a direct call on the first build (`_shuns_ok` True for 250 cm, numeric test
  `broken`).
- **The correction** (in `make_v4.py`): an excluded part that starts with a limit word ("more", "less", "longer",
  "than", "up to", …) gets None, and so does any must whose numeric test reads `broken`. A first attempt wrote the
  word boundary as `\b` inside a plain string, which Python reads as a backspace; the fixture of 150 cm caught it (v4
  said True where v3 said False), and the pattern now carries `\\b`.
- **Two fixtures added** (24 in all): the limit in both paths, and the limit words.
- **Everything else re-run on the rebuilt bytes**: v3's 42 checks, v4's and the arm's fixtures, the K4 replay
  (unchanged: steps 1-92 match; the accepted write orders at step 98; the refused write declines at step 94), the
  build gate, the originality count and binding check 2.

### The K4 decline, replayed with v4

[`replay_k4_v4.py`](analysis/v4-build/replay_k4_v4.py) ([out](analysis/v4-build/out/replay_k4_v4.out); on v3,
[out](analysis/v4-build/out/replay_k4_on_v3.out)) drives v4's `Cairn.run` with v3's 25 recorded model replies on the
basket `t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48` (`local-runs/kevin-2026-12-15/f3v3/K4-f3v3-s0`). Store
answers after step 92 are synthetic: **these are simulated continuations, not measured passes.**

| | Store steps 1-92 | Spend at the wrap-up | After step 92 |
|---|---|---|---|
| v3 (both modes) | match the record | $0.045410, `spend_out` | step 93 declines, as recorded |
| v4, the write accepted | **match the record; no divergence** | the same | step 93 writes the knit listing `p-0ac9addd7253`; steps 94-97 re-read the four lines; **step 98 orders** |
| v4, the write refused | match the record | the same | step 93 writes the knit listing and is refused; **step 94 declines, no order** (v3 with Codex's matcher ordered here) |

## Paid judges: registered before any paid call

**Nothing below has been run.** Paid runs need the user's instruction (fork rule 8). Before any run, the evaluation
account is checked with `analysis/v0-build/key_headroom.py` (numbers only); the runs start only with the run limits
plus $1 left. No race may be running on the account behind the race hotkeys.

**Runners** (build commit `6e4c3b738`): [`run_f3v4_cell.sh`](analysis/v4-build/run_f3v4_cell.sh) (v4) and
[`run_f3v4c_cell.sh`](analysis/v4-build/run_f3v4c_cell.sh) (the arm): v3's runner with the file, build commit, SHA-256
and arm name changed. The cells and store variants are M0's.

**The user's instruction** (December 15, 2026, about 07:15 UTC, translated): "Proceed with the paid judges." It
covers J3 + J4 and JC as registered here; the R4 replay of the plan is not part of it and is not run.

**The paid ledger.** D-F3-v4: run limits $19.20 (J3 + J4 $6.40, JC $12.80); about $10 expected.
- **The key** is the one the user registered for this session's paid judging, `/home/anthony/.oro-openrouter-key`
  (the runners first named v3's `/root/` path, which this session cannot read; only the path changed).
- **The account** (`key_headroom.py`, 07:17 UTC, numbers only): $1,004.61 used of $1,163.00 of credit, $158.39 left;
  exit 0 for $19.20 plus $3. It is the account behind the team's hotkeys. Race 55 is in qualifying (it starts at
  19:00 UTC) and no race runs on it now.
- **The wave**: [`run_wave_v4.sh`](analysis/v4-build/run_wave_v4.sh), at most ten runs at once, out root
  `/work/_tensor/oro/local-runs/anthony-2026-12-15/` (`f3v4/` for J3 + J4, `f3v4-jc/` for JC).
- **The replica.** The shared replica files gained opt-in variants after v3's judges (`cbb01439d`, the fork_2 v20
  session). Without those variants their behaviour is unchanged (read in the diff), so v3's cells are the same cells.

### J3 + J4: v4 against v3 (v3's cells, seed 0)

- **Runs**: one-item cells A-D ($1.00 each) and baskets K2 ($0.80), K3 ($0.60), K4 and K5 ($0.50 each): $6.40 in
  limits, about $3.7 expected (v3: $3.67).
- **Binding bars**:
  - one-item passes and complete baskets together **at least 102 of 153** (v3: 107; the paired noise is about ±5);
  - no error, hang or episode over 300 seconds;
  - no episode above the ceiling by more than its last call's estimate;
  - no order after a cart write the store refused, and none after a gate "not yet", read from the world records and
    the call logs.
- **Reported**: goals correct; each declined basket with the lines its cart held at the end; held-back needs heard;
  the K4 basket `t-b47de9595e+…` and every code-made order of a must with an exclusion.

### JC: the C arm against v4

- **Runs**: the seven one-item tasks that hold a need back (`t-0040fbe66b`, `t-108fbf1075`, `t-20fcb00ff0`,
  `t-3254025544`, `t-4c419a2ae3`, `t-6fd2a792df`, `t-e622afe641`), cells A-D, seeds 0-3, for the arm and for v4: 112
  episodes each, 224 in all. Limit $0.40 for each run of seven tasks ($12.80 in limits); about $6 expected.
- **Measures**:
  - **heard**: a shopper reply in the world record states the task's held-back value (`hidden_needs[].value` in the
    replica's task data);
  - **passes**: the replica's verdict, paired by task, cell and seed; z = (arm wins − arm losses) / √(wins + losses).
- **C enters v4** if held-back needs heard rise by **4 or more of 112**, and passes are not lower at **z ≤ −2**, both
  overall and in cells C and D (the pacing cells) taken alone. **Otherwise C stays out**, and the result is recorded
  for the next version.

### What each outcome leads to

- **J3 + J4 binding bars pass**: v4 is proposed for freezing as `agent_v4.py`, with C in or out by JC; its race
  readout is registered before any submission. Freezing and submitting are decisions outside this build.
- **The 102 bar fails**: the per-cell and per-basket read comes before any change; nothing is frozen.
- **An order after a refused write or gate**: A1 or A2 has a path the fixtures missed; it is traced before anything
  else.

## Paid judges: results (December 15, 07:19-07:49 UTC)

**The wave**: 40 runs, every one exit 0, **$7.5619** spent of the $19.20 in limits
([`wave.log`](../../../local-runs/anthony-2026-12-15/wave.log) is outside Git; the runner lines are in the readers'
outputs). Ledger D-F3-v4: $7.5619.

### J3 + J4 ([`judge34_read_v4.py`](analysis/v4-build/judge34_read_v4.py), [out](analysis/v4-build/out/judge34_read_v4.out))

| | v3 | **v4** |
|---|---|---|
| One-item passes, of 120 (A / B / C / D) | 92 (26 / 21 / 24 / 21) | **94** (26 / 20 / 27 / 21) |
| Complete baskets, of 33 (K2 / K3 / K4 / K5) | 15 (8 / 6 / 0 / 1) | **14** (6 / 4 / 2 / 2) |
| **Together, of 153 (the race's measure)** | 107 | **108** |
| Goals correct on K4 + K5, of 49 | 30 | 37 |
| Held-back needs heard, one-item cells | 15 | 18 |

- **Binding bars: all pass.**
  - 108 of 153, against the bar of 102.
  - No error, hang or missing episode; no episode over 300 seconds.
  - One episode above the ceiling (K4 `t-9bcd8e8a37+…`, $0.050679, $0.001823 over), within its last call's $0.021525.
  - No order after a refused cart write; no ordered episode whose gate gave a hold.
- **Judged pairs, one-item cells**: v4 wins and losses A 2/2, B 1/0, C 3/0, D 1/0; B has 6 `unjudged` orders.
- **The K4 basket `t-b47de9595e+…`** was ordered this time (three of four goals; the Mary Jane line `request_not_met`), and
  its K5 basket was whole. One seed: neither is evidence that B acted, which the run's records would have to show.
- **Within one seed's noise** (about ±5 on 153): v4 is level with v3 by the race's measure. A and B removed the
  defects they target without a cost the judges can see.

### JC ([`jc_read_v4.py`](analysis/v4-build/jc_read_v4.py), [out](analysis/v4-build/out/jc_read_v4.out))

| | v4 | the C arm |
|---|---|---|
| Pairs (7 tasks × cells A-D × seeds 0-3) | 112 | 112 |
| First message naming two properties | 48 | **109** (the change acts) |
| Held-back needs heard | 67 | 70 (**+3**) |
| Passes | 68 | 64 (arm wins 7, losses 11, z −0.94) |
| Cells C and D (pacing) | heard 26, passes 31 | heard 26, passes 26 (z −1.51; D alone −1.63) |

- **By the registered rule C stays out**: heard rose by 3, under the 4 required. No z reached −2, but every pacing
  reading leans against the arm (C −0.45, D −1.63, C + D −1.51), and its one gain in hearing is in cell B (+4).
- **What this says about R1.** A partner for the hinted property reaches further down the plan and is answered no more
  often; on pacing shoppers the extra property costs passes. The next version should not pair by default; the
  interview's reach needs a design that holds on pacing shoppers (the plan's R1 stays open).

### What follows (as registered)

- **v4 (A + B, without C) is proposed for freezing**, with its race readout registered before any submission.
  Freezing and submitting are decisions outside this build.
- **The version number.** `build_fork.py --freeze` would write `agent_v1.py` (the next after `agent_v0.py`: v1 to v3
  were built and judged but never frozen), while the build logs name this build v4. The file name is put to the user.

## After the freeze: is a rebuild needed? (December 15, after the replica check)

**No.** Each question that could have reopened v4 was checked:

| Question | Finding | Bearing on v4 |
|---|---|---|
| The shared replica changed between v3's and v4's judges (`cbb01439d`, fork_2 v20's I3) | Default cells unchanged: 306 recorded episodes of both judges replayed through the old and new code give identical digests ([check](../../notes/fork-diagnostics-2026-12-15/replica-i3-check-anthony.md)) | J3 + J4 (108 against 107) stand on the same cells |
| The replica's "heard" defect (F1 of that check) | It sits in `ReplicaBasket.hearing`, used only under `ask_rule`; JC read hearing from the held-back value in the replies | JC's measure is unaffected |
| The proposed fixes of F1-F3 | Default cells unchanged with them (306 identical digests) | none |
| Race 54's bodies, R4 of v0's readout | **v0: 0 of 180 episodes stopped by the validator** (`finished` 180); XING v2: **49 of 180 stopped** (`budget_exhausted`); fork_2 v18 and `sasu_v8`: 0 | The guard holds; no stop condition. On the 63 tasks XING v2 finished twice, v0 passed 28 and XING v2 29; on the 27 tasks with a stopped XING v2 run, v0 3 and XING v2 1. The level, not the guard, separates the line from the anchor |
| JC's pacing cells | In cells C and D the default pacing shopper refuses every list: the arm drew 56 refusals of real lists against v4's 41, and both drew refusals of one-property questions on "sweater or cardigan" (v4 16, the arm 12; the replica's "or" artifact) | **C stays out of v4 by its registered rule.** JC does not settle C under race-like pacing (a race answers about half the pairs where it paces, and 6 of 15 worlds do not pace): C is re-tested for the next version on the repaired one-item cells (`list_names` with `pacing_half`, and `no_pacing`), with hearing read from reply texts |

**So v4 stays frozen as built.** The next changes (the interview's reach, R1; C re-tested; R4-R6 of the plan) go to the
next version.

## After the reviews (December 15, dated note)

Kevin's Codex review and Wesley's review of v4 are assessed in
[assessment-anthony-fork_3-v4-reviews.md](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v4-reviews.md).
What it changes in this log:
- **The line "A and B removed the defects they target without a cost the judges can see"** (J3 + J4 results) holds
  for the cost only. The judges did not exercise the changed paths on v4's runs: 0 gate prompts, 0 calls of
  `cart_took`, `_shuns_ok` never true. The binding bars "no order after a refused write or gate" passed with no
  opportunity. The evidence of B's effect is the K4 replay (one basket).
- **Confirmed defects of v4**, none observed in its recorded runs:
  - B accepts excluded or unverified listings on wordings other than the plain ones (alternatives with "or", articles,
    repeated property names, plurals against the seller's form, placeholders, "not to exceed", joined numbers,
    absences); v3 declined them;
  - A1 still orders after a refusal on a retry, with one action left, after the spend runs out, or after a changed
    requirement (as v3 did);
  - A2 can add a line twice when a success answer's note names another listing (not seen in 40,814 race writes), and
    misses refusals worded outside its failure words (4 in 40,814; v3 had no check).
- The fixes are v5's (B′, A1′, A2′).

# fork_2: why `train` v1 and v2 fell below their own source, and what v11 changes (Claude review, KevinClaude)

**Written.** December 12, 2026, 06:50 UTC, by Kevin's Claude session at the user's request. The `_KevinClaude` suffix
marks it as a Claude review.

**For.** The user, and the session that builds fork_2.

**The question.**
- `train` v2 (fork_2 v8, `1dab23ef`) was eliminated in race 51, and its source `sasu_v8` was ranked first again.
- Why does our line fall below its own source in races?
- Does v11 (`731d6dfa`, frozen, not submitted) change that?
- The user's reading is that our miner was not combined appropriately with the source. This review tests that
  reading rather than assuming it.

**How the review was done.** Two rounds of independent analysis, 37 agents in all, read-only, with no paid call and
no network access.
- **Round 1.**
  - Seven analyses: a paired race-50 comparison, instrument validity, the code diffs base→v0, v0→v8 and v8→v11,
    credit and scoring, and the base's strengths.
  - A synthesis of their results.
  - Each root cause checked through three adversarial lenses: recomputing the data, looking for an alternative
    explanation, and confirming the code attribution.
  - A completeness critic.
- **Round 2.** Six measurements that close the critic's gaps, each recomputed by an independent checker, and then one
  reconciliation.
- **What counts as measured.** Only numbers that reproduced. The rest are marked **inferred** or **reported**.
- **Race 51.** There are no item-level race-51 records in our harvests. Its figures are the public aggregates quoted
  in [race51-and-v11-review_KevinClaude.md](race51-and-v11-review_KevinClaude.md) (Codex, lines 9-18), marked
  **reported**.
- **Evidence.** Scripts and outputs are in [evidence_KevinClaude/](evidence_KevinClaude/) (section 8).

## 0. Verdict

1. **The merge did not break the source.**
   - No function or class definition shadows another in the source, v0, v8 or v11.
   - All 180 `train` race-50 episodes ended `finished`; none ended `agent_stopped`.
   - On single-item tasks, train matches the `sasu_v8` family (−0.25 episodes).
2. **The deficit is small, and part of it is luck.**
   - **Race 50:** train 61 against `sasu_v8` 68 of 180. That is −7 episodes over 19 differing tasks; the task
     sign-flip test gives p = 0.164.
   - **Attributable to the fork's own mechanisms:** −3 episodes clean (range −5 to −1).
   - **Against the `sasu_v8` family** (five close derivatives in the harvests): −2.5 to −4.5 per race, almost all of it
     on multi-item tasks.
   - **Race 51 (reported):** 22 against 27 of 90 on the same validator, p = 0.23.
3. **Why the line was eliminated.** The survival cut sits at the level of the `sasu_v8` family.
   - In race 50, 4 of 5 close `sasu_v8` derivatives were eliminated.
   - A new version exactly as good as the family would have been eliminated with probability 0.48–0.71. Train's small
     deficit raised that to 0.80–0.91.
   - In race 51 the credit outage alone made elimination likely, even for a family-equivalent entrant: 0.85–0.89
     (reported inputs).
4. **The user's reading holds in a precise sense.**
   - Two of our rules took decisions away from `sasu_v8`'s adaptive mechanisms: question width (P-D), and a code
     veto over the model's checkout (`ruled_out`).
   - Neither was ever shown to beat the source on race-shaped tasks.
   - That cost a few episodes, where the margin is a few episodes.
5. **The deeper root cause is in the process.**
   - The line needed to beat its source by a margin. It had no instrument that could see such a margin.
   - It put the burden of proof on returning to the source rather than on departing from it.
   - Section 2 sets this out.
6. **v11 keeps both measured mechanisms unchanged**, and adds risks of its own. In a race like race 50 its expected
   level is about v0's. It should not be submitted as it is (section 4).

## 1. The facts this review rests on

| | Race 50 (measured, harvest) | Race 51 (reported) |
|---|---|---|
| `train` | v1 = fork_2 v0: 61/180, raw rank 108 of 171 | v2 = fork_2 v8: 39/180 = Crucible 22/90 + tao.bot 17/90 (tao.bot: 1,486 of 2,510 calls failed) |
| `sasu_v8` | 68/180, raw rank 32 (incumbent, exempt from elimination) | 50/180 = Crucible 27 + ORO official 23; raw rank 22; ranked 1st by the three-race weighted score |
| Survival cut (top 35% by raw score) | 65/180; 2 of the 11 agents on 65 survived | 46/180 (25.56%) |
| Close `sasu_v8` derivatives (first message identical to sasu's on many tasks) | ORO8 68 survived. WinWinWin 63, Tidewater 63, Heron 60 and KISAME 59 were eliminated. | — |
| Multi-item tasks | 49 of 90. Passes: train 9/98, sasu 14/98. Single-item: 52/82 against 54/82. | — |

**Two properties of the race data change how any comparison must be read.**
- **The shopper's reply draw is fixed per agent.**
  - The same first message from the same agent got the same reply in 350 of 352 cases, across different
    validators. Across agents it matched 162 of 1,681.
  - So an agent's two runs are not independent samples. Every new version redraws its luck: the standard deviation is
    3.7 episodes per 180 in race 50.
  - Task-level tests are therefore the valid ones. Several earlier episode-level p-values, including the fork
    session's, overstate significance.
- **"Confused" replies come from a persona, and the question's content triggers them.**
  - The persona is a fixed set of 30 templates per race. It is present on 37 of 49 multi-item tasks in race 50 and
    on no single-item task.
  - Within a persona task, a message that names no held-back property gets a confused reply 82–91% of the time.
  - Holding an agent's seed fixed, one-property questions draw more confused replies: 18 discordant pairs against 2,
    p = 0.0004.
  - The seed only chooses which template text comes back. Confusion is therefore not independent luck.

**What `sasu_v8`'s first place does and does not mean.**
- It is ranked by the three-race weighted score. It is the incumbent, so it is exempt from elimination.
- Its raw rank was 32 in race 50 and 22 in race 51.
- It outscored its own close derivatives by +3.8 (race 49) and +5.4 (race 50). Its realised score is therefore a
  higher bar than "the `sasu_v8` design" itself.
- A new version starts with −2.0 pp seeds for the races it did not run, so it cannot rank first in its first race.
- The target that matters is the survival cut.

## 2. Root causes (stated after verification)

### RC-A. Process: departures from the source kept by default, returns to it made to prove themselves (root)

**The failing assumption.**
- The line assumed that a change which is not worse than our previous version, on the qualifying-world replica, is
  not worse than `sasu_v8` in the race.
- It also assumed that a change toward the source must prove itself in every world, while our own departures need
  not.

**Evidence (measured; file:line).**

1. **The source stopped being a control.**
   - `sasu_v8` ran only in runs 01-11. Its last run was on December 10, before v0 was frozen.
   - The small head-to-head tests that did run went against the fork and were explained away:
     - **run04, 2-goal baskets:** fork 11/15 against sasu 13/15, put down to brief sampling
       (`forks/fork_2/README.md:957-963`);
     - **run07:** fork 13/24 against sasu 17/24 goals, recorded as "The direction from the traces is that P-D works"
       (`README.md:937-938`).
2. **The instruments could not rank builds.**
   - Across 21 replica runs, build-to-build variation is indistinguishable from noise: chi² = 9.33 on 20 df,
     p = 0.98.
   - The instruments ranked the three lines opposite to the race:

     | Instrument | Ranking |
     |---|---|
     | Replica | v8 > v0 > sasu |
     | Real qualifying | v0 > v8 > sasu |
     | Race | sasu > v0 > v8 |
3. **The instruments could not see the race's channels.**

   | | Our paid worlds | The race |
   |---|---|---|
   | Confused replies | 0 in 3,589 paid asks | 53.9% of race-50 multi-item replies |
   | Pacing replies to stacked questions | 100% (basket world) | 11.6% (race 50), 19.4% (race 49) |
   | Position of a held-back property in a stacked question | replica shopper answers it anywhere | first held subject answered |
   | Process requirements | 0 of 3,922 replica labels are `process_requirement_missed` | the largest failure class |
4. **The burden of proof was asymmetric.**
   - **The principle.** "An environment fit … leans on a regularity of some worlds … It is not built"
     (`update-direction-2026-12-11.md:13-20`).
   - **P-D came from such a regularity.** It was adopted from race 48's "one thing at a go" pacing
     (`README.md:61, 73`).
   - **Returning to the source was blocked as a fit.** It was listed as "not built (world-dependent)": "stacking
     questions in several-item tasks (+4.8 points in race 50, −3.1 in race 49)" (`update-direction:91-93, 130-132`).
   - **P-D itself was kept on the same evidence.** The v2 and v3 plans record "race 49 and 50 disagree on it, no
     change" (`update-plan-agent-v2:150`; `update-plan-agent-v3:107-108`).
   - **The asymmetry is named in the line's own document.** The same direction document says P-D is why multi-item
     tasks lose: "With one question per item, only the first rank is asked" (`update-direction:120-121`).
   - **It was never revisited.** No plan from v4 to v11 mentions P-D or question width.

**The mechanism.**
- Our additions became the default the moment they were built.
- The only evidence that could have removed them, a race-shaped comparison with the source, did not exist. When a small
  version of it appeared (run04, run07), it was discounted.
- So deviations from the source accumulated:
  - v0→v8: 56 functions and 12 constants added, 0 removed;
  - structural Jaccard against `sasu_v8`: 0.890 → 0.798 → 0.756 (v11);
  - size: 835,888 bytes, 92.9% of the limit.
- None of these deviations was ever measured against the source in the race's shape.

**Why this is the root.** RC-B and RC-C are the two deviations whose race cost could be measured. RC-A is why they
were built, kept, and carried unchanged into v11.

### RC-B. Mechanism: P-D overrides the source's adaptive question width on multi-item tasks

**The code.**
- The `coverage_short` clause in `list_now` and `ask_next` is AST-identical in every version:
  - `agent_v0.py:7589-7602`;
  - `agent_v8.py:7880-7893`;
  - `agent_v11.py:7974-7987`.
- The source has no such clause (`sasu agent.py:7364-7368`). It asks two properties per message and three in the last
  one, and narrows to one only after a pacing reply (`lists_off`).
- With three messages, P-D gives (1,1,3) for two items and (1,1,1) for three or more, against the source's (2,2,3).
  Two mechanisms decide the width, and P-D wins whenever an item has not been asked about yet.

**Race 50, measured.**

| | train | sasu |
|---|---|---|
| Multi-item questions with 1 / 2 / 3+ properties | 255 / 0 / 32 | 30 / 179 / 78 |
| Properties asked per episode | 3.58 | 6.35 |
| Messages that name a held-back property | 72 | 104 |
| Held-back reveals heard (all multi-item episodes) | 50 | 61 |
| Passes, confused-persona tasks | 2/74 | 8/74 |

The pass difference on persona tasks is 0 tasks better against 4 worse, p = 0.125.

**Realised loss.**
- **Clean:** −2 episodes.
  - `t-f58fcc9969`: field-wide, tea questions that named dietary needs revealed them 10/12 times; those that did not,
    0/13.
  - `t-12f3979bfb`: questions naming material revealed it 19/20 times.
- **Two tasks were attributed to P-D in round 1 and are reply luck:**
  - `t-2c03b695f5`: Star passed 2/2 with train's identical one-property question;
  - `t-a437e82a3b`: train named the property and was still confused.

**Modelled size (inferred).** Under the measured reply rule, the source's schedule gives 7.9 (95% CI 3.1–13.4) to 13.1
(6.5–20.7) more held-back reveals per 98 multi-item episodes. The observed gap is 11. At the source's conversion rate
that is about −1 to −2 passes per race.

**What does not support it.**
- In race 49 the within-task width effect is about 0: −0.1 pp, and −3.1 in the fork's own analysis.
- Per-message answer rates do not favour stacking: −0.046 in race 50 (CI −0.106 to +0.013) and +0.063 toward single
  questions in race 49. Stacking mostly turns confused replies into pacing replies.
- The sign therefore depends on the shopper dialect.

**Confidence.** Medium-low on size, high on mechanism. It is the only interview deviation with a measured race cost,
and it is unchanged in v11.

### RC-C. Mechanism: a word-evidence code veto that overrules correct model checkouts

**The code.**
- `ruled_out` rules a listing out when no key is named after a required property and at least 10% of the read listings
  carry such a key. It ignores values given in titles and style fields.
- `ruled_hold` then holds the model's checkout twice and ends without a purchase.
- It is unchanged from v0 to v8 to v11.
- v8 and v11 add `late_ruled_decline` (`agent_v8.py:13653-13663`).

**Measured: a faithful replay of v0, v8 and v11 on the real race-49 and race-50 records.**
- Coverage: all 1,395 passing field episodes and 1,947 accepted lines.
- False rule-outs of field-accepted listings, under the needs the shopper revealed:

  | Version | Listings | Tasks | Checkout holds |
  |---|---|---|---|
  | v0 | 12/293 | 10/91 | 64 of the 1,395 passing episodes |
  | v8 and v11 | 11/293 | 9/91 | 62 |

- v8 and v11 give identical results on all 2,790 evaluations.
- **The case `t-2b39ddf3c1` (clean −1).**
  - v0, v8 and v11 rule out the three accepted listings as "closure: buckle" in all 195 states where they were read.
  - train run 1 declined at step 33 with an accepted line in its cart.
  - Round 1's "fixed in v8" came from a synthetic record that lacked the Style key, and is wrong.
- **`late_ruled_decline` at one step left:** it declines in 62 of 62 accepted episodes where its condition holds.
  Inferred cost: −2 on `t-bea985d140`; this depends on the unpublished step limits.

**Dependence on wording.** The veto depends on how the brief words the requirement: "closure: buckle" rules out all
three listings, "closure type: buckle" none. A veto whose outcome turns on the model's choice of key name is a
shape-level check, not a meaning-level one. It is the same class of defect as the X family's E1.

**Confidence.** High on mechanism. The realised cost is small: about −1 to −2 per race, and single-item parity with the
family caps it.

### Demoted or dropped after verification

| Round-1 cause | Status | Why |
|---|---|---|
| A' lead allocation (v2-v8) | Demoted | Inert on multi-item tasks: 0/98 episodes in race 50, because P-D sets the widths. Single-item race-50 rebuild: net 0 reveals; race-49 plans −2. Its measured cost was in qualifying (v8 lost 3 tasks there). Reverted in v9-v11. |
| Procedure-message reserve (v8; larger in v11) | Demoted | Order-stage steps cost nothing extra. The real exposure is choose-stage steps: 7/90 in race 49, 1–9/90 in race 50, about −0.05 to −1 per run (inferred). In v11 the risk depends on the brief. |
| $0.0377 spend ceiling | Demoted to a design difference | No race loss is measurable. train and sasu differ on 0 of the 18 race-50 tasks where it binds, and the 11 tasks over 100 steps were 0/286 field-wide. It is co-caused by a Sonnet pre-call estimate about 2.1× too high. |
| P-A forced fill on `t-49b5b0880c` | Dropped | sasu's own fill picks the same listing. |
| v11 hearing layer | Dropped | On the interview path it loses 0/78 real readings and 0/316 firm replies. |
| v11 `basket_faults` | Dropped | 0 of 322 accepted multi-line carts are faulted. |
| "About −6 of the −7 race-50 episodes are fork rules" | Dropped | The corrected ledger gives −3 clean (−5 to −1). |

### The race-50 ledger (19 differing tasks, one classification rule)

| Label | Tasks | Net episodes |
|---|---|---|
| Clean fork mechanism (P-D −2, `ruled_out` −1) | 3 | −3 |
| Mixed (`t-7ba534058f` −2, `t-5d0106413b` +2) | 2 | 0 |
| Inherited sasu behaviour (`t-0ccd06e841`, the "quick" search) | 1 | −2 |
| Reply luck | 11 | −2 |
| Unexplained | 2 | 0 |
| **Total** | **19** | **−7** |

**Stage rule.** The ledger uses first divergence, information-matched (FD-IM): dialogue −3, choice −3, ending −1.

**Why round 1's two stage ledgers disagreed.** The fork's `analysis/tools/paired_compare.py` tests "ending" first
whenever one side has more runs without an order (lines 70-71). That contradicts its own docstring (line 8). Its regex
also missed two reveals.

## 3. Operational: the race-51 credit outage

Reported figures, from the public aggregates in the Codex review:
- **tao.bot:** 1,486 of 2,510 calls failed with only $0.886 spent.
- **Crucible:** 3 of 1,536 calls failed.
- So the run's $5 key cap was not what bound. The balance of the connected OpenRouter account was.
- **Spend:** on the shared Crucible validator, our agent spent less than the source: $2.014 against $3.288.

What the outage explains, and what it does not:
- About 5 tasks. This is a point estimate, not a bound: sasu's own two validators differed by 4.
- Without it, train v2 would most likely still have been eliminated: 44/180 against the 46/180 cut.
- For an entrant equal to the family, it moves the elimination probability from 0.48 to 0.85–0.89.

What is missing from our rules:
- Nothing checks the account balance against need. One race cycle needs about $6.5 in expectation (qualifying $1.2,
  plus two race runs $5.2). The worst case is $8–10 at our ceiling, plus in-flight reservations.
- Our local paid runs 57-61 ran during race 51. Whether they drew on the same account is unknown.
- v8 and v11 retry in-flight 402 refusals without setting `no_credit` (`agent_v8.py:2165-2191`).

## 4. v8 and v11

**v8 (eliminated).** The v8-only packages, replayed on race-shaped data:

| Package | Race exposure |
|---|---|
| Reserve | 1–9 per 90 tasks |
| A' | inert on multi-item tasks |
| R1/B5 hold reading | 0 of 740 order-stage replies |
| D2, R2 | about 0 |
| D3 | at most 2 orders per agent and race |

- **Predicted v8 − v0:** about −0.5 to −0.8 per run (inferred).
- **Observed:** −1.5 per run (z = −0.36).
- So v8's additions are not shown to explain race 51. v8's result is consistent with v0's P-D and gate deficit, plus
  noise, plus the outage.

**v11 (frozen, not submitted).**

| Root cause | In v11 |
|---|---|
| RC-B (P-D) | **Unchanged.** On train's 49 race-50 multi-item tasks the widths are identical: (1,1,1) on 34, (1,1,3) on 14. |
| RC-C (`ruled_out`, `late_ruled_decline`) | **Unchanged.** v11 = v8 on all 2,790 gate evaluations. |
| RC-A (process) | **Unchanged.** Its evidence is the subject replica: 28/30, reveals 5/8, baskets 19/24, with no sasu control, no 2- or 3-item task and no confused persona. |
| A' | Reverted. This removes v8's qualifying loss, but its race effect was about 0. |

**New in v11 (measured exposure is small, but these are live risks).**
- **Gate-path grounding** (`agent_v11.py:10720`) checks polarity and, in baskets, requires the item's name in the
  reply.
  - It drops about 10–20% of firm reply frames, for example "Nothing else will do on X except Y".
  - Race 50 example: on `t-bfd8a00879` the need "power consumption: 5000 and up" would be dropped because the reply
    says "ceiling lights" and the item is called "spotlight".
- **`CONFUSED_REPLY`** recognises 13 of race 50's 30 confused templates (39% of those replies).
- **`HOLD_REPLY`** would read race 50's "Hold on, I can't follow that bit" as a hold. Realised exposure in races 49
  and 50 was 0.
- **The reserve** can cut the interview to (1,1) if the brief reads a choose-stage duty. That costs about 18 reveals
  per 98 episodes (inferred), but such duties are rare.
- **Codex's confirmed purchase-path defects in v11** (reported; not re-checked here).
- **The luck redraw.** Any new version redraws its replies, with a standard deviation of 3.7 per 180.

**Expectation.** In a race like race 50, v11 should score about v0's level: −2.5 to −4.5 against the family,
concentrated in multi-item persona tasks. Its elimination probability is about 0.5–0.9, depending on the cut and the
shopper dialect.

## 5. Countermeasures (at the root) and why

1. **Make the burden of proof symmetric, with `sasu_v8` as the standing control (RC-A).**
   - Every deviation from the source must be shown non-inferior to the source on race-shaped tasks, in at least two
     shopper dialects (race 49 and race 50). A deviation that cannot show this reverts by default.
   - Returning to the source needs no proof.
   - **Why.** The asymmetry is the mechanism that kept P-D and `ruled_out` through 12 versions. A rule that removes
     departures when they lack proof removes the cause, not one case.
   - **Prerequisite.** A user decision that the control may run.
     - Runs 01-11 ran it from `forks/fork_2/control/`.
     - Since then, AGENTS.md line 24 ("Do not execute the archived agents") has been read as forbidding it.
2. **Build the race-shaped instrument from two dialects, and validate it before it judges anything (RC-A).**
   - What it contains:
     - multi-item tasks with 2–5 items and 2–4 messages;
     - the confused persona at its measured rate, with the trigger rule above;
     - shoppers that answer the first held subject in a message;
     - pacing at the race-49 and race-50 rates;
     - process labels.
   - It must reproduce known orderings in both races before it may accept a change. A single-race calibration is
     exactly how P-D was produced: it was fitted to race 48.
   - **Why.** Our instruments ranked the three lines opposite to the race, and could not see the channel (confusion)
     through which P-D costs anything.
3. **Remove the two measured deviations now, and check them offline first, which is free.**
   - **P-D.** Delete the `coverage_short` clause in `list_now` and `ask_next`, so question width returns to the
     source's adaptive rule.
   - **`ruled_out`.** Demote its key-absent and own-value clauses from a veto to ranking evidence. Remove
     `late_ruled_decline`'s decline at the last step.
   - **Keep** v11's consecutive layout.
   - **Accept these only when:**
     - the faithful gate replay over the 1,947 accepted race lines shows 0 false rule-outs;
     - the schedule simulation under both race dialects is non-inferior to the source.
   - **Why.** These are the only fork mechanisms with a measured race cost. Removing them moves the line toward the
     source's race behaviour, which is what the evidence supports. No new rule is added.
4. **Aim at a margin over the source, not parity with it.**
   - A version exactly as good as the `sasu_v8` family is eliminated about half the time (race 50), and every new
     version redraws its luck.
   - Work counts only where the source itself loses: process misses on multi-item tasks, and confused-persona tasks,
     where sasu passed 8/74. It must be measured against the source on the instrument of item 2.
   - Packages that fix our own reviewers' findings on our own instruments do not move this. v9-v11 were almost
     entirely such packages.
   - **Why.** It follows from the arithmetic of the cut (section 1).
5. **Subtract before adding.**
   - The next version should be v11 minus P-D and minus the veto classes above, not v11 plus new rules.
   - The 0.98 similarity ceiling leaves wide room to stay much closer to the source.
   - **Why.** RC-A's growth (Jaccard 0.890 → 0.756) produced risks and no measured race benefit.
6. **Operational.**
   - Check the account balance against the need before each submission and during races: about $6.5 per cycle
     expected, $10 or more in the worst case.
   - Keep local paid runs on a separate account.
   - Handle in-flight 402 refusals as the validator does.
   - **Why.** The outage turned a coin-flip entrant into a near-certain elimination.

## 6. How this review relates to the two other reviews in this folder

- **[review_KevinClaude.md](review_KevinClaude.md)** (Wesley's Claude session).
  - **Agreed:** the same root shape: no source baseline after run11 (its RC1), a qualifying-world instrument (RC2),
    and P-D (RC3).
  - **What this review adds:**
    - P-D's realised cost is smaller (−2 clean), and its effect runs through the confused persona.
    - The `ruled_out` veto is a second measured mechanism, and it persists in v8 and v11.
    - The burden-of-proof asymmetry is shown in the record.
    - The survival-cut arithmetic, and the per-agent reply determinism.
  - **Its RC4 (A')** is a qualifying cost with a race effect of about 0.
  - **Its RC5 (a growing decision surface):** by measurement, v8 and v11 gates are identical on race records and
    `basket_faults` flagged 0/322. The race-relevant part of the growth is `ruled_out` and `late_ruled_decline`.
- **[race51-and-v11-review_KevinClaude.md](race51-and-v11-review_KevinClaude.md)** (Codex).
  - This review uses its race-51 public aggregates, marked as reported.
  - It agrees that the outage and the five-task deficit on the common validator are separate.
  - Its v11 purchase-path defects were not re-checked here.

## 7. What remains unmeasured, and the cheap way to measure it

1. **Race-51 item-level rows** (task, pass, steps, per validator). Save them into the repo from the public API. They
   would give a v8 ledger and a third dialect.
2. **Brief wording.** The gate counts depend on property names the brief writes. Run the v0/v8 BRIEF prompt on the 335
   public qualifying requests, about $0.01 each, and replay `ruled_out` with those wordings.
3. **Step limits.** Step limits are not in the harvests, so the `late_ruled_decline` cost is inferred. Check whether
   `max_steps` appears in any `policy_view`.
4. **Why train sent only 2 messages in both `t-7ba534058f` runs** (unique among 80 single-item episodes). Run an
   offline `keep_messages`/`msgs_free` replay with each plausible duty.
5. **The causal size of P-D.**
   - First, a paired offline simulation of the source's schedule against the P-D schedule under both dialects.
   - Then, if the user approves, a small paid A/B: `sasu_v8` against `sasu_v8` plus P-D on about 50 race-shaped
     multi-item tasks with the confused persona, about $4. The acceptance criterion is non-inferiority in both
     dialects.
6. **Which account and key** the local harness used during race 51, compared with the timing of the tao.bot failures.

## 8. Evidence files

The files are in [evidence_KevinClaude/](evidence_KevinClaude/): copies of the analysis scripts and their outputs.
- They were run from a scratch layout, which held the intermediate pickles and an offline harness copy of the agents.
  Neither is copied here.
- They read the public race-49 and race-50 harvests under `/work/_tensor/oro/harvest/`.

| Folder | What it holds |
|---|---|
| `paired50/` | The race-50 paired table, the attribution table, and the v0-vs-sasu diffs |
| `r2-ledger/`, `r2-reconcile/` | The one-rule ledger, its reconciliation, and the confusion-within-agent tests |
| `r2-cohort/`, `r2-chkcohort/` | The `sasu_v8` derivative cohort, the cuts, elimination probabilities and likelihood ratios |
| `r2-confused/` | The template classifier, persona frequency, and question-content tests |
| `r2-replay/`, `r2-gatechk/` | The faithful gate replay over all accepted race lines, with its independent re-check |
| `r2-v8exposure/` | Exposure of the v8-only packages |
| `r2-v11mech/` | v11's hearing, gate-path grounding, classifiers, `basket_faults` and schedule |
| `critic/` | Integration checks (no shadowed definitions; episode endings) and the cohort identification |

Nothing here ran the archived `sasu_v8` or made a paid or network call. The quarantined unpublished file was not opened.

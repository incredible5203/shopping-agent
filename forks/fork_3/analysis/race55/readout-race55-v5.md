# Race 55 · fork_3 v5 public readout

**December 16, 2026.** [v5 was eliminated](results-race55.md). It passed 43 of 180 runs, two
fewer than the registered substitute `sasu_v8`. Neither the overall result nor any world reached
the registered loss threshold. No validator budget stop, order following a rejected cart write
or order under a standing refusal was found. There was no opportunity to test the v5 multi-line
receipt defect. **No race 55 stop rule fired.** A separate [v7 B overpurchase](../../build-log-agent-v7.md#kl-and-a-known-overpurchase)
remains a reason to hold the upload.

## Sample and controls

The [v5 registration](preregistration-race55-v5.md) carries forward the [v4 readings](preregistration-race55-v4.md).
The [reproduction notes](readout/README.md) describe the 540 public records, covering 90 tasks
twice per agent. XING v2 was absent. The substitute and the three-version median are weaker
comparisons. The data cannot establish the race effect of any v5 change. Neither v6 nor v7 raced.

### R1–R6 · Carry, passes and stops

R1 and R2 are in the [score table](results-race55.md). The raw score for `me` fell 0.0235 below
the anchor. Neither `me` nor `train` carried into race 56. The [paired readout](readout/out/summary.txt)
gives the following R3–R6 counts. Message limits are observed maxima.

| World | Messages | me v2 | train v5 | sasu_v8 | Median | me minus sasu_v8 |
|---|---:|---:|---:|---:|---:|---:|
| w-3efe9e38bcbd | 3 | 11/60 | 12/60 | 10/60 | 11 | +1 |
| w-5b4ef211636c | 3 | 18/60 | 16/60 | 19/60 | 18 | −1 |
| w-c93b483198fd | 2 | 14/60 | 14/60 | 16/60 | 14 | −2 |
| All | | 43/180 | 42/180 | 45/180 | 43 | −2 |

On three-message worlds `me` and `sasu_v8` each passed 29 of 120, against 28 for `train`.
R3 calls for a loss trace at −6 overall and R5 at −5 in any world. All 540 ended with
`finished`. R4 recorded zero `budget_exhausted` endings.

### R7, R8 and R11 · Task size and declines

Task size is the modal line count of successful orders where available (35 tasks), otherwise
of observed orders (49 tasks). Six are unknown. Mixed quantities, incomplete carts and the
small sample limit these estimates.

| Inferred items | me | train | sasu_v8 |
|---|---:|---:|---:|
| 1 | 39/64 | 35/64 | 40/64 |
| 2 | 1/26 | 1/26 | 1/26 |
| 3 | 3/50 | 5/50 | 4/50 |
| 4 or more | 0/28 | 1/28 | 0/28 |
| Unknown | 0/12 | 0/12 | 0/12 |

R8 counts declines whose last cart listing showed at least one line. The counts were **8, 6 and
2 of 104** respectively. Carts reconstructed from accepted writes were nonempty in **9, 12 and 9**.
Visibility of the last listing therefore matters. All eight v5 runs below failed with
`request_not_met`. None attempted checkout or had a rejected write. No `sasu_v8` run on these
tasks passed. These traces cannot attribute the declines to the receipt check.

| Episode prefix | Task | Last listing / final lines | Observation before decline |
|---|---|---:|---|
| 47f363b4 | t-359ed5cb72 | 2 / 2 | Two unclear or pacing replies. Both additions remained after further searches. |
| e788b4b3 | t-00cb29b5dd | 2 / 2 | Learned a phone display constraint. Removed a line at step 46 and compared alternatives. |
| 70cc0994 | t-e2d4f58163 | 2 / 2 | Three requests to clarify. Removed a line at 40 and searched again. One train run passed. |
| c2555102 | t-d832a36e13 | 4 / 4 | Four writes through step 48. Continued comparing and opening listings until declining at 94. |
| 9dc044a2 | t-e26d94dc8e | 3 / 2 | Withdrew one line at step 105, after the last full view. |
| 4a91b5e9 | t-f870ad76d6 | 4 / 4 | Three clarification replies. Last addition at 51, two comparisons, decline at 54. |
| ef4d4b27 | t-75e34fbd6e | 3 / 3 | Reduced a two-unit line to one at step 58. See R13b. |
| cf52e494 | t-e26d94dc8e | 3 / 3 | Unlike the other run, kept all three lines. Opened products before declining at 107. |

Episode `146abfa0` on `t-a813605bbb` had two confirmed lines but no nonempty final listing.
It contributes only to the reconstructed count.

For R11 on 28 runs of four or more items, `me` declined 14 times with 35 steps left at the median,
`train` 7 with 22 left, and `sasu_v8` 3 with 3 left. Steps left use the largest observed step count
on that task as a lower bound. Applying the other two agents' pass rate on the same tasks gives
0.25, 0 and 0 estimated lost passes. All three had zero stops. The [older method](readout/out/legacy_decline_cost.out)
estimated 30 long runs and 16 v5 declines. It can classify search pages as carts.

### R9 and R12 · Orders after rejected writes or standing refusals

The receipt audit found no failed writes among 416, 545 and 726 changes respectively. There were
zero orders after a refused change among 138, 143 and 156 visible orders. One additional `sasu_v8`
order, `d934ef9c-7fdc-4e9d-96af-52d340c5e534`, has 200 recorded steps out of 201 and no visible
checkout. Its failed outcome remains in R3. Seven, eleven and eighteen visible orders respectively
lacked a full view after the last addition. Each had an exact line acknowledgment.

R12 reviewed all 370 shopper exchanges in the 138 v5 orders. Of 49 replies with a cart, 48
concerned the final cart and one preceded a change. No standing refusal was found. Nine of the
14 checkout interruptions ended with the same cart. Five complied with revised budget limits,
two followed price decreases and two followed relaxed requirements. An acknowledgment alone
cannot prove explicit approval.

### R10 · Requirements revealed in dialogue

The [registered proxy](readout/out/hearing_decides.out) found at least one held-back requirement in
76 runs per agent. `me` heard all observed requirements in 50 (65.8%), `train` in 62 (81.6%) and
`sasu_v8` in 51 (67.1%). They [heard](readout/out/held_exploration.out) 55, 68 and 57 of the
82 inferred property instances. The three-agent sample misses requirements nobody in the sample
heard. It can inflate the apparent rate. This differs from the multi-requirement subset used in
fork_2's [v22 plan](../../../fork_2/update-plan-agent-v22-2026-12-16.md).

### R13 · Receipt triggers

[The registered reader](readout/out/r13_me.out) found **no opportunity** for V1 on either arm.
All observed edits affected one listing at a time. R13a has no trigger denominator, no matched
tasks and no rewrite estimate. R13c found no masked V1 shape. The race provides no test of scope
B's response to a V1 trigger. No uncovered trigger stopped v7.

R13b found one partial removal in v5. Episode `ef4d4b27-b165-4ff3-8038-b4e75553e331` reduced
`p-c9af707bac43` from two to one at step 58, then declined at 60 without repeating the removal.
The registered reader reported zero for `sasu_v8`. A separate count-change check found one
`withdraw` from three to two at step 53 of `56c9d61d`, without repetition. Keep that broader
observation separate from the registered count.

### R14 · Exclusions

Public records omit the original request and the agent's internal decision path. The number of
code-made orders is unknown. Six v5 orders directly heard an exclusion. Dialogue across the sample
identifies four tasks and eight v5 orders. Two passed. Three failed on process and three on best option.

- `t-c19ddf1d8f`, episode `46529fa3-2404-4692-8d37-fb84d707997b`. Step 26 pointed to a
  zip/cartoon Katorsa boot. Search returned the matching product first at 28, but v5 opened a
  slip-on/solid boot at 29. It added `p-c7467b09accc` at 30. Its displayed shaft height was mid cut.
  The corresponding reference chain in `train` episode `23a0fcba` also leads to mid cut, the
  excluded height. Step 33 relaxed closure only. The order at 34 is a plausible exclusion miss.
  The purchased product's note also redirects this field, so the ultimate cause is uncertain.
- `t-4fbc48101c`. Episode `9956c216` ordered a ring labeled 10k gold after two clarification
  replies. The other run, `a519607c`, heard the exclusion, opened a 10k reference and chose
  an 18K-plated ring.
- `t-b53b09f58f`. Both runs failed despite a rectangular order and an oval reference.
- `t-bb7ee00ad7`. Both passed with a downlight order and track lights as the reference.

### R16 on v5 · Checkout interruptions before a proposed v7 release

The [supplement](readout/out/supplement.txt) records the generic classifications. Fourteen
of the 39 messages were initially unclassified. The [manual table](readout/out/manual_r16.txt)
uses the exact text. One control had two grounds in the same refusal. The two other
non-accepted responses were E13 errors in one `train` run, outside the refusal lists.

| Agent | Runs with visible checkout | Refused runs | Retried and accepted | Changed cart | Passed after refusal |
|---|---:|---:|---:|---:|---:|
| me | 138 | 14 | 14 | 5 | 4 |
| train | 146 | 10 | 8 | 4 | 5 |
| sasu_v8 | 157 | 14 | 13 | 5 | 6 |

Of v5's 14 refusals, six revised budgets (two passes), four dropped requirements (zero),
two decreased prices (zero) and two reported unavailable stock (two). Both price retries
reopened the same listing. Both stock events were on `t-468fea3b52`. The two orders replaced
`p-151544739bbf` with `p-021c1983658f` or `p-0de4a5e255d8`. No v5 price increase occurred.
These records do not test B's ending logic on the same live events.

# Results verification: Markety v1, ORO Races 57–59 (suite 160)

Sources: the official race records supplied as inputs; official API copies fetched again on 2026-12-20 (Races 57–59 are byte-identical to the inputs); `official_field_definitions.json`; `published_rules.md`.
**Not read:** the published scoring and benchmark pages. `docs.oroagents.com` answers HTTP 307 to `oroagents.com`, which is outside the two permitted hosts, so the redirect was not followed. The formula below is inferred from the field definitions and tested on data; it is not quoted from a scoring document.

Scripts in `work/`: `fetch.sh`, `lb_scan.sh`, `common.py`, `formula_test.py`, `winner_select.py`, `analysis.py`, `extra.py`, `margin.py`, `hidden.py` (outputs in matching `.out` files).

## 1. Identity

| Race | agent_version_id | version | hotkey | type | qualifying score |
|---|---|---|---|---|---|
| 57 | 06b241e1-5b34-7543-8000-5084b45da434 | 1 | 5DLAdpQ9XULdioB86e3Foz9S6i4Pr1J3HidDMpNVXmUfvSXT | SCORED | 0.8334 |
| 58 | same | 1 | same | SCORED | 0.8334 |
| 59 | same | 1 | same | SCORED | 0.8334 |

All six evaluation runs (`markety-problems-*.json: generated_results[].identity.agent_version_id`) carry the same ID. The leaderboard gives `eligible_at` 2026-12-17T17:40:09, before Race 57 qualifying closed at 19:00. The version ID's embedded timestamp decodes to 2026-12-17 17:38:29 UTC (inference). Markety v1 appears in no visible record for Races 44–56; the same hotkey raced earlier under other names (Markkefir v1–v9, Canada v1, Masharky v1). A Markety v2 exists but became eligible at 2026-12-20T01:30:20, after Race 59 finished. The records contain no source hash, so this proves the same platform version, not the same bytes.

## 2. Race table (Markety v1)

Fields: `raceNN.json: qualifiers[i].window[0].raw_score`, `.window[0].rank`, `.weighted_score`, `.race_rank`.

| | Race 57 | Race 58 | Race 59 |
|---|---|---|---|
| Run 1 passes (score) | 14/90 (0.1556) | 18/90 (0.2000) | 20/90 (0.2222) |
| Run 2 passes (score) | 12/90 (0.1333) | 13/90 (0.1444) | 18/90 (0.2000) |
| Pooled passes | 26/180 = 0.14444 | 31/180 = 0.17222 | 38/180 = 0.21111 |
| Raw score, published | 0.1445 | 0.1722 | 0.2111 |
| Raw rank, published / visible field | 2 / 145 | 10 / 142 | 1 / 124 |
| Raw rank by pass count | tied 2–3 | tied 5–10 | 1 |
| Share of field with fewer passes | 97.9% | 93.0% | 99.2% |
| Weighted score | 0.1130 | 0.1619 | 0.2030 |
| Official rank (`race_rank`) | 27 | 5 | 1 |
| Races seeded in window | 2 | 1 | 0 |
| Raw leader | Valorian v5, 0.1556 | baby-v4 v1 and Sonata v20, 0.1889 | Markety, 0.2111 |
| Gap to raw leader | 0.0111 | 0.0167 | 0 |
| Official winner (raw / weighted) | MAGIC v3 (0.1389 / 0.1399) | SPAIN v1 (0.1611 / 0.1694) | Markety v1 (0.2111 / 0.2030) |
| Markety minus winner, raw | +0.0056 | +0.0111 | 0 |
| Markety minus winner, weighted | −0.0269 | −0.0075 | 0 |

The raw score is the mean of two validators' run scores, each already rounded to 4 decimals. It is therefore close to, but not exactly, passes/180. That double rounding breaks ties: in Race 58 six entries had 31/180, five published as 0.1723 (rank 5) and Markety as 0.1722 (rank 10). Every raw score in the three races (411/411) is within 0.0001 of k/180; pass counts for entries other than Markety rest on that fit. The 90 tasks are the same in both runs of a race, and no task ID is shared between races.

## 3. Scoring formula

    weighted = A_now + (d_now + d_prev + d_prev2) / 3
    d_r = raw_r − A_r   if the version ran race r
    d_r = −0.02         if it did not (a "seed")
    A_r = mean raw score of the top half (rounded up) of the visible field in race r

Published to 4 decimals. Highest weighted score ranks first; the weights are equal.

| Test on all 411 rows (145 + 142 + 124) | Exact at 4 dp | Within 0.0001 | Max residual |
|---|---|---|---|
| **Formula, all five anchors recomputed unrounded** | **411/411** | 411/411 | 0.000049 |
| Formula using published 4 dp deltas | 340/411 | 411/411 | 0.000100 |
| Formula using raw minus published 4 dp anchor | 357/411 | 411/411 | 0.000067 |
| Rejected: current raw score only | 0/411 | 4/411 | 0.1114 |
| Rejected: plain mean of raw (seed = anchor − 0.02) | 0/411 | 0/411 | 0.0991 |
| Rejected: mean delta over races actually run | 48/411 | 68/411 | 0.0966 |
| Rejected: recency weights 0.5/0.3/0.2 | 8/411 | 17/411 | 0.0268 |

The misses in rows 2 and 3 are input rounding only. No row fails the first version. Regression weights are 0.33336, 0.33335, 0.33308 with intercept 0.00001. Recomputed anchors: R55 0.262045, R56 0.269599, R57 0.117288, R58 0.153076, R59 0.175850, each rounding to the published value. Seed cells: 613/613 are −0.02 with null raw score and rank. Out of sample, Races 44–56 (2,187 rows) all fit within 0.0001 using published deltas.

**Ties.** At equal 4 dp weighted scores, rows are ordered by ascending version ID, i.e. earlier submission first: 90/90 tie groups across the three races, including all 21 groups whose unrounded values differ.

**Incumbency.** The API's `top` record shows a challenge margin, 0.011 × 0.5^(days as top / 3.5), which reproduces exactly. Applying it to past races is inference. In Race 59 the incumbent SPAIN v1 scored 0.1678 (rank 36) after 0.993 days, for a threshold near 0.1768. Markety's 0.2030 clears it, so the margin did not affect the result; it was not decisive in Races 57 or 58 either. Race 51 is the one case in Races 44–59 where the incumbent (0.2864) kept the win over a higher weighted score (0.2909, below a threshold near 0.2938).

## 4. How Race 59 was won

Markety: 0.17585 + (0.2111−0.17585 + 0.1722−0.153076 + 0.1445−0.117288)/3 = 0.17585 + 0.01175 + 0.006375 + 0.009071 = **0.203045 → 0.2030**.

| Rank | Entry | Weighted | R59 raw (rank), contribution | R58 raw (rank), contribution | R57 raw (rank), contribution |
|---|---|---|---|---|---|
| 1 | Markety v1 | 0.2030 | 0.2111 (1), +0.01175 | 0.1722 (10), +0.00637 | 0.1445 (2), +0.00907 |
| 2 | A-PlusPlus v20 | 0.1957 | 0.2056 (2), +0.00992 | 0.1723 (5), +0.00641 | 0.1278 (8), +0.00350 |
| 3 | Rhea v2 | 0.1827 | 0.1834 (12), +0.00252 | 0.1612 (14), +0.00271 | 0.1222 (21), +0.00164 |
| 4 | Akira v1 | 0.1827 | 0.1889 (7), +0.00435 | 0.1612 (14), +0.00271 | 0.1167 (31), −0.00020 |
| 5 | HOPE v2 | 0.1799 | 0.1834 (12), +0.00252 | 0.1778 (3), +0.00824 | seed, −0.00667 |

Markety's bonus over the anchor came 43.2% from Race 59, 23.4% from Race 58 and 33.4% from Race 57. Its 0.0074 lead over the runner-up came 75.6% from Race 57, −0.5% from Race 58 and 24.9% from Race 59.

## 5. Counterfactuals (not official results)

- **COUNTERFACTUAL, Race 59 raw score only:** Markety wins, 38/180 to A-PlusPlus's 37/180. The margin is one pass in one run. (Raw-only winners of the other races would have been Valorian in 57, and a baby-v4/Sonata tie in 58.)
- **COUNTERFACTUAL, equal-weight mean raw among the 23 versions that ran all three races:** Markety 0.17593 (95/540), A-PlusPlus 0.16857 (91/540), Rhea and Akira 0.15560 (84/540). Among full-window entries this ordering is mathematically the same as the official one.
- **COUNTERFACTUAL, Markety's history removed (seeds for 57 and 58), others unchanged:** weighted 0.1743, rank 17; A-PlusPlus wins. Removing only Race 57 or only Race 58 also drops Markety to rank 2.
- **COUNTERFACTUAL, history removed for everyone:** Markety wins, same as raw order.
- **COUNTERFACTUAL, weaker Race 59:** with its history intact, Markety still wins down to 35/180 in Race 59, which would have tied for 4th on raw score.

Flip sensitivity (one task in one run = 1/180 raw = 0.00185 weighted):

| Change | Weighted winner | Raw-only winner |
|---|---|---|
| Markety loses 1 task in one run | Markety | tie |
| Markety loses 1 task in both runs | Markety | A-PlusPlus |
| Markety loses 2 tasks in both runs | A-PlusPlus (tie at 0.1954, earlier version ID) | A-PlusPlus |
| A-PlusPlus gains 1 task in one run | Markety | tie |
| A-PlusPlus gains 1 task in both runs | Markety | A-PlusPlus |
| A-PlusPlus gains 2 tasks in both runs | A-PlusPlus (tie at 0.2033, earlier version ID) | A-PlusPlus |
| Markety loses 1 and A-PlusPlus gains 1, both runs | A-PlusPlus | A-PlusPlus |

The official result survives any net change of up to 3 run-level passes and reverses at 4.

## 6. Was it "consistently high"?

**Relative to the field: yes, on raw score.** Raw ranks 2, 10 and 1; only Markety and A-PlusPlus v20 (8, 5, 2) were in the raw top 10 in all three races. Only those two and Rhea v2 beat the anchor every time. Of the 23 full-window versions Markety has the best mean raw rank (4.3; A-PlusPlus 5.0; third-best 15.7). Other strong results faded: baby-v4 went from 1 to 42, Sonata from 1 to 50, MAGIC v3 from 4 to 93.

**In absolute terms: no.** It passed 14.4%, 17.2% and 21.1% of task runs. The rise tracks the field: the anchor rose from 0.1173 to 0.1531 to 0.1758.

**By official rank: it climbed**, 27 → 5 → 1. In Race 57 it out-scored the winner on raw score but carried two −0.02 seeds. Entries with two seeds never ranked better than 17th, 18th and 30th in the three races.

**Sampling error is large.**

| | Race 57 | Race 58 | Race 59 |
|---|---|---|---|
| Standard error from 90 tasks | 0.036 | 0.037 | 0.042 |
| Approximate 95% interval | 0.075–0.214 | 0.099–0.245 | 0.129–0.293 |
| Tasks where the two runs disagreed | 4/90 | 7/90 | 4/90 |
| Standard error from reruns alone | 0.011 | 0.015 | 0.011 |
| Lead over the anchor, in standard errors | 0.77 | 0.51 | 0.84 |

The weighted score has a standard error of about 0.022 from task sampling and 0.007 from reruns alone. The winning lead is 0.0074, so Markety and A-PlusPlus are not statistically separable here. All entries face the same tasks, so a paired comparison would be tighter, but per-task results for other entries were not in the inputs.

Raw scores barely carry over among surviving versions (Spearman 0.07 for 57→58, n=48; 0.18 for 58→59, n=47; 0.04 for 57→59, n=24; survivor selection lowers these). Against that, if the 23 full-window versions' scores were independent between races, a best total of 95 or more would occur about 1.5% of the time (20,000 shuffles). That suggests some real persistence at the top, but the test was chosen after seeing the result.

## 7. train and jasmine (official fields only)

| Race | Entry | Raw (passes) | Raw rank | Weighted | Official rank | Window |
|---|---|---|---|---|---|---|
| 57 | train v6 | 0.1056 (19/180) | 55/145 | 0.1001 | 80 | R57 −0.0117; R56, R55 seeds |
| 58 | train v7 | 0.0444 (8/180) | 133/142 | 0.1035 | 133 | R58 −0.1087; R57, R56 seeds |
| 59 | train v8 | 0.0333 (6/180) | 120/124 | 0.1150 | 120 | R59 −0.1426; R58, R57 seeds |
| 58 | jasmine v1 | 0.0000 (0/180) | 139/142 (tied last, 4 entries) | 0.0887 | 142 | R58 −0.1531; R57, R56 seeds |

All four versions have an `eliminated_at` stamp right after the race shown. train's weighted score rises while its raw score falls because the anchor rose and each version is new.

**jasmine did not run in Race 59.** Its hotkey (5DyK2Je5…PS) is in none of the 124 Race 59 rows. The leaderboard shows jasmine v2 (06b26d3e-cc36-7b07-8000-1d66c1cb6b4a, qualifying score 0.7667) became eligible at 2026-12-19T19:01:00, one minute after Race 59 qualifying closed (19:00:00) and the race started (19:00:01). It has no race score, no elimination stamp, and is listed as an active qualifier. train v8 became eligible at 18:59:28, 32 seconds before the close. The jasmine hotkey ran earlier as "me" v1–v3 in Races 54–56.

## 8. Verdicts

- **a) Same version in 57, 58 and 59: TRUE** by version ID, hotkey and version number. Byte identity is not shown by these records.
- **b) Markety won Race 59: TRUE.** It had the highest weighted score and the highest raw score.
- **c) "Consistently high": PARTLY TRUE.** True for raw rank against a changing field; not true of absolute pass rate or of official rank in Race 57; and three races cannot separate it statistically from the runner-up.
- **d) Decided by Race 59 alone: FALSE.** The rule pools three races equally. Race 59 alone would have picked the same winner, by one pass in one run.

## 9. Unexplained or not done

1. The published scoring page could not be read (redirect to a host outside the permitted list).
2. Hidden entries: `history` counts 156, 149 and 133 qualifiers, but the race records show 145, 142 and 124. The missing 11, 7 and 9 cannot be examined: a scan of 8,800 of 9,131 leaderboard versions (all with final score of about 0.52 or higher) found none of them either. Race 57 also skips official rank 38. Ranks and percentiles here are for visible rows. The anchors reproduce from visible rows only.
3. `history.top50_mean` matches the anchor for Races 58 and 59 but not 57 (0.11759 vs 0.11729), 56 (0.26940 vs 0.26960) or 55 (0.26240 vs 0.26204).
4. In Races 44–49 the official rank often does not follow the displayed weighted score, and in Races 45 and 49 the winner did not have the highest one. The ordering rule is confirmed from Race 50 on. The listed winner of Races 53 and 54 (XING) is absent from the rows.
5. Exact halves round inconsistently: Markety's 0.14445 was published as 0.1445, while the Race 59 anchor 0.17585 was published as 0.1758. No effect on any rank studied.
6. `race_score` means the raw score in race records but equals the weighted score (0.203) in Markety's leaderboard entry; do not mix the two.
7. Per-task results for entries other than Markety were not available, so no paired test against the runner-up was possible.

## 5. Markety's results and how Race 59 was won

Sources: official race records (`GET /v1/public/races/{race_id}`), per-validator run scores (`GET /v1/public/agent-versions/{id}/problems`), and the published scoring page (oroagents.com/docs/miners/scoring, read 2026-12-20). The results reviewer saw no source code. The main reviewer then recomputed the formula with separate code and read the scoring page.

### 5.1 Race table

| Markety v1 | Race 57 | Race 58 | Race 59 | Field |
|---|---|---|---|---|
| Passes, run 1 and run 2 (of 90 each) | 14 and 12 | 18 and 13 | 20 and 18 | `generated_results[].identity.score` × 90 |
| Pooled passes | 26/180 (14.4%) | 31/180 (17.2%) | 38/180 (21.1%) | derived |
| Raw score | 0.1445 | 0.1722 | 0.2111 | `qualifiers[].race_score` = `window[0].raw_score` |
| Raw rank / visible field | 2 / 145 | 10 / 142 | 1 / 124 | `window[0].rank` |
| Field baseline (top-half average) | 0.1173 | 0.1531 | 0.1758 | `window[0].anchor` |
| Overall (weighted) score | 0.1130 | 0.1619 | 0.2030 | `qualifiers[].weighted_score` |
| Official rank, by Overall | 27 | 5 | 1 | `qualifiers[].race_rank` |
| Best raw score in the race | 0.1556 (Valorian v5) | 0.1889 (baby-v4 v1, Sonata v20) | 0.2111 (Markety) | |
| Official winner | MAGIC v3 | SPAIN v1 | **Markety v1** | `race.winner_agent_name` |

The raw score is the mean of two validator run scores, each already rounded to four decimals. It is therefore close to, but not exactly, the pooled pass rate. Rounding moves raw ranks: six Race 58 entries had 31/180 passes, and Markety's 0.1722 is ranked 10th behind five entries shown as 0.1723.

### 5.2 The rule that selects the winner

The published scoring page states it in words: the Overall score "averages your difficulty-adjusted result across your three most recent races", each result is measured against "the top-half average of agent scores in that race", a race the version did not run "counts as 0.02 below the field's top-half average", and the top agent must hold the highest Overall "by more than the challenge margin".

Written as a formula and tested against the records:

    Overall(now) = A(now) + [ d(now) + d(previous) + d(two back) ] / 3
    d(r) = raw(r) − A(r)   if the version ran race r
    d(r) = −0.02           if it did not ("seed")
    A(r) = mean raw score of the top half of the visible field in race r

| Check | Result |
|---|---|
| Rows of Races 57–59 reproduced at four decimals (results reviewer) | 411 of 411; largest residual 0.000049 |
| Independent recomputation by the main reviewer, partly from published rounded anchors | 411 of 411 within 0.0001; largest residual 0.000058 |
| Alternative: current raw score only | 0 of 411 |
| Alternative: recency weights 0.5 / 0.3 / 0.2 | 8 of 411 |
| Out of sample, Races 44–56 | 2,187 of 2,187 within 0.0001 |

- **Weighting:** equal, one third per race.
- **Rolling history and normalization:** yes, both, as above.
- **Challenge margin:** the live interface publishes an initial margin of 0.011 with a 3.5-day half-life. SPAIN, the incumbent, had 0.1678 in Race 59, giving a threshold near 0.177 (applying the margin to that moment is an inference). Markety's 0.2030 clears it, so the margin did not decide the result.
- **Ties:** equal Overall scores are ordered by version ID, which favors the earlier submission (90 of 90 observed tie groups). No tie affected the Race 59 winner.

### 5.3 Winner calculation

Markety: `0.17585 + (0.03525 + 0.01912 + 0.02721) / 3 = 0.20304`, published as **0.2030**.

| Rank | Entry | Overall | From Race 59 | From Race 58 | From Race 57 |
|---|---|---|---|---|---|
| 1 | Markety v1 | 0.2030 | +0.01175 | +0.00637 | +0.00907 |
| 2 | A-PlusPlus v20 | 0.1957 | +0.00992 | +0.00641 | +0.00350 |
| 3 | Rhea v2 | 0.1827 | +0.00252 | +0.00271 | +0.00164 |
| 4 | Akira v1 | 0.1827 | +0.00435 | +0.00271 | −0.00020 |
| 5 | HOPE v2 | 0.1799 | +0.00252 | +0.00824 | −0.00667 (did not run) |

Each entry's Overall is the Race 59 baseline 0.17585 plus its three contributions. Of Markety's 0.0074 lead over A-PlusPlus, about 76% came from Race 57, about 25% from Race 59, and about −0.5% from Race 58.

### 5.4 Counterfactuals (not official results)

| Counterfactual | Outcome |
|---|---|
| Race 59 raw score alone | Markety still wins, 38/180 to 37/180: one pass in one run |
| Equal mean of raw scores, 23 versions that ran all three races | Markety 95/540, A-PlusPlus 91/540, Rhea and Akira 84/540 |
| Markety's Race 57 and 58 history removed, others unchanged | Markety falls to rank 17; A-PlusPlus wins |
| Markety loses one task in both Race 59 runs | Still the Overall winner; no longer the raw leader |
| Markety loses two tasks in both Race 59 runs | A-PlusPlus wins on the tie order |

### 5.5 Was it "consistently high"?

**Relative to the field, yes. In absolute terms or with statistical confidence, not shown.**

- Markety's raw ranks were 2, 10 and 1. Only A-PlusPlus v20 (8, 5, 2) also stayed in the raw top 10 in all three races. The raw leaders of Race 58 fell to 42nd and 50th in Race 59.
- It passed only 14% to 21% of tasks. The field baseline rose over the same races, so part of its rising raw score is an easier draw or a stronger field, not proven improvement. The code did not change.
- The standard error of one race's score is about 0.04, so its lead over the baseline is 0.5 to 0.8 standard errors in each race. The winning Overall margin (0.0074) is well inside the estimated sampling error (about 0.022).
- If races were independent draws, a best total of 95/540 or more among 23 versions would occur about 1.5% of the time. That hints at real, persistent skill, but the test was chosen after seeing the result.
- **Strong current performance** (first on raw score, by one pass) and **accumulated advantage** (three non-seeded, above-baseline races) both contributed. An entry with the same Race 59 result but no history would have ranked 17th.

### 5.6 Our entries, official fields only

| Race | Entry | Raw score (passes) | Raw rank | Overall | Official rank |
|---|---|---|---|---|---|
| 57 | train v6 (not reviewed) | 0.1056 (19/180) | 55 / 145 | 0.1001 | 80 |
| 58 | train v7 = fork_2 v48 | 0.0444 (8/180) | 133 / 142 | 0.1035 | 133 |
| 58 | jasmine v1 = fork_5 v14 | 0.0000 (0/180) | 139 / 142, tied last | 0.0887 | 142 |
| 59 | train v8 (source unavailable) | 0.0333 (6/180) | 120 / 124 | 0.1150 | 120 |
| 59 | jasmine v2 | did not run | – | – | – |

### 5.7 Unexplained or incomplete

- The race history endpoint counts 156, 149 and 133 qualifiers; the race records list 145, 142 and 124. The missing rows could not be found, so ranks and percentiles cover visible rows only.
- `race_score` means the raw score in race records but the Overall score on the leaderboard. The two must not be mixed.
- Exact halves round inconsistently in the published values. No official rank studied here changes.
- Official ordering follows the Overall score from Race 50 on. In Races 44–49 it often does not; those races were outside this study.
- Per-task results for other entries were not collected, so there is no paired significance test against A-PlusPlus.

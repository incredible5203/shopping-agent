### T1. The nine worlds

| Race | World | Budget | Shopper | Price-cap search | Tasks of one item | Harvested agents | XING | `sasu_v8` | `train` | XING − source | `train` − source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 51 | w-4b2b46 | 2 | pacing (22% of lists) | yes | 9 of 30 | 25 | 19 | 15 | 10 | +4 | -5 |
| 51 | w-6000c8 | 3 | confusion (15% of messages) | no | 9 of 30 | 25 | 13 | 17 | 15 | -4 | -2 |
| 51 | w-796213 | 3 | confusion (5% of messages) | no | 13 of 30 | 25 | 17 | 18 | 14 | -1 | -4 |
| 52 | w-0a1d70 | 2 | pacing (35% of lists) | yes | 16 of 30 | 23 | 26 | 22 | 22 | +4 | +0 |
| 52 | w-8e8aeb | 3 | pacing (40% of lists) | yes | 11 of 30 | 23 | 24 | 24 | 15 | +0 | -9 |
| 52 | w-b8a5cf | 2 | pacing (30% of lists) | yes | 9 of 30 | 23 | 21 | 14 | 17 | +7 | +3 |
| 53 | w-0ce5e4 | 3 | confusion (18% of messages) | no | 9 of 30 | 20 | 21 | 20 | 14 | +1 | -6 |
| 53 | w-3c4469 | 2 | pacing (19% of lists) | no | 4 of 30 | 20 | 3 | 0 | 0 | +3 | +0 |
| 53 | w-ee5000 | 2 | pacing (17% of lists) | yes | 8 of 30 | 20 | 18 | 14 | 11 | +4 | -3 |
| | **budget 2: 5 worlds** | | | | | | | | | **+22** | **-5** |
| | **budget 3: 4 worlds** | | | | | | | | | **-4** | **-21** |

### T2. Passes by budget, shape and step limit

| | XING | `sasu_v8` | `train` | XING − source | `train` − source |
|---|---|---|---|---|---|
| All runs | 162 of 540 | 144 of 540 | 118 of 540 | +18 | -26 |
| Budget of two | 87 of 300 | 65 of 300 | 60 of 300 | +22 | -5 |
| Budget of three | 75 of 240 | 79 of 240 | 58 of 240 | -4 | -21 |
| One item, budget of two | 48 of 92 | 40 of 92 | 36 of 92 | +8 | -4 |
| One item, budget of three | 47 of 84 | 47 of 84 | 38 of 84 | +0 | -9 |
| Several items, budget of two | 39 of 208 | 25 of 208 | 24 of 208 | +14 | -1 |
| Several items, budget of three | 28 of 156 | 32 of 156 | 20 of 156 | -4 | -12 |
| Step limit under 60, budget of two | 73 of 172 | 56 of 172 | 51 of 172 | +17 | -5 |
| Step limit under 60, budget of three | 60 of 160 | 65 of 160 | 52 of 160 | -5 | -13 |
| Step limit 60 or more, budget of two | 14 of 128 | 9 of 128 | 9 of 128 | +5 | +0 |
| Step limit 60 or more, budget of three | 15 of 80 | 14 of 80 | 6 of 80 | +1 | -8 |

### T3. By number of items: passes, and steps left at the end (median; share of endings with 10 or more left)

**all worlds**

| Items | Tasks | XING | `sasu_v8` | `train` |
|---|---|---|---|---|
| 1 | 88 | 95 of 176; 5.0 left, 28% | 87 of 176; 3.0 left, 29% | 74 of 176; 5.0 left, 38% |
| 2 | 46 | 29 of 92; 3.0 left, 23% | 28 of 92; 3.0 left, 23% | 25 of 92; 4.0 left, 28% |
| 3 | 82 | 28 of 164; 9.0 left, 47% | 19 of 164; 3.0 left, 30% | 14 of 164; 6.0 left, 47% |
| 4 or more | 54 | 10 of 108; 33.5 left, 87% | 10 of 108; 3.0 left, 30% | 5 of 108; 29.0 left, 73% |

**budget of two**

| Items | Tasks | XING | `sasu_v8` | `train` |
|---|---|---|---|---|
| 1 | 46 | 48 of 92; 4.0 left, 21% | 40 of 92; 2.0 left, 21% | 36 of 92; 3.0 left, 25% |
| 2 | 21 | 16 of 42; 6.0 left, 36% | 14 of 42; 2.5 left, 29% | 11 of 42; 4.0 left, 33% |
| 3 | 50 | 16 of 100; 8.0 left, 43% | 9 of 100; 3.0 left, 30% | 10 of 100; 4.0 left, 39% |
| 4 or more | 33 | 7 of 66; 27.0 left, 81% | 2 of 66; 2.0 left, 20% | 3 of 66; 23.5 left, 70% |

**budget of three**

| Items | Tasks | XING | `sasu_v8` | `train` |
|---|---|---|---|---|
| 1 | 42 | 47 of 84; 5.0 left, 35% | 47 of 84; 5.0 left, 38% | 38 of 84; 10.0 left, 51% |
| 2 | 25 | 13 of 50; 3.0 left, 12% | 14 of 50; 3.5 left, 18% | 14 of 50; 5.0 left, 24% |
| 3 | 32 | 12 of 64; 11.0 left, 54% | 10 of 64; 4.0 left, 30% | 4 of 64; 15.0 left, 59% |
| 4 or more | 21 | 3 of 42; 49.5 left, 97% | 8 of 42; 5.5 left, 45% | 2 of 42; 46.5 left, 79% |

### T4. Outcomes and endings, per race

| Race | Agent | Passed | Declined | Stopped by the validator | Request not met | Not the best option | Process requirement missed |
|---|---|---|---|---|---|---|---|
| 51 | XING | 49 | 46 | 0 | 48 | 12 | 69 |
| 51 | sasu_v8 | 50 | 60 | 0 | 59 | 9 | 62 |
| 51 | train | 39 | 60 | 0 | 64 | 5 | 70 |
| 52 | XING | 71 | 24 | 0 | 32 | 8 | 69 |
| 52 | sasu_v8 | 60 | 30 | 0 | 41 | 13 | 65 |
| 52 | train | 54 | 33 | 4 | 42 | 11 | 67 |
| 53 | XING | 42 | 27 | 25 | 32 | 11 | 70 |
| 53 | sasu_v8 | 34 | 48 | 0 | 51 | 10 | 85 |
| 53 | train | 25 | 66 | 0 | 69 | 10 | 76 |
| 51 to 53 | XING | 162 | 97 | 25 | 112 | 31 | 208 |
| 51 to 53 | sasu_v8 | 144 | 138 | 0 | 151 | 32 | 212 |
| 51 to 53 | train | 118 | 159 | 4 | 175 | 26 | 213 |

### T5. Declines by what the cart held, and steps left

| Races | Agent | Declines | Cart empty / short / complete | Declines on a task another run passed by ordering | Declines with 10 or more steps left | Steps left at a decline with a short cart (median) |
|---|---|---|---|---|---|---|
| 53 | XING | 27 | 13 / 12 / 2 | 8 | 18 (67%) | 11.5 |
| 53 | sasu_v8 | 48 | 14 / 27 / 7 | 13 | 8 (17%) | 4.0 |
| 53 | train | 66 | 26 / 39 / 1 | 26 | 40 (61%) | 31.0 |
| 51 to 53 | XING | 97 | 47 / 41 / 9 | 30 | 44 (45%) | 9.0 |
| 51 to 53 | sasu_v8 | 138 | 51 / 68 / 19 | 44 | 11 (8%) | 3.0 |
| 51 to 53 | train | 159 | 71 / 68 / 20 | 52 | 83 (52%) | 27.0 |

### T6. The interview

| Budget, shape | Agent | Commonest question sizes of a run | Held-back properties heard | Its first listing: first place of message 1 / later in message 1 / message 2 / message 3 / never | Heard when first listed in message 2 / message 3 |
|---|---|---|---|---|---|
| 2, one item | XING | 2-2 (58), 2-1 (22), 2-3 (6) | 63% of 70 | 44% / 27% / 10% / 0% / 19% | 71% of 7 / - of 0 |
| 2, one item | sasu_v8 | 2-3 (69), 2-1 (21), 3-0 (2) | 56% of 70 | 39% / 31% / 13% / 0% / 17% | 22% of 9 / - of 0 |
| 2, one item | train | 2-3 (53), 2-1 (24), 3-0 (6) | 59% of 70 | 41% / 14% / 24% / 0% / 20% | 29% of 17 / - of 0 |
| 2, several | XING | 2-2 (90), 2-1 (46), 3-1 (36) | 37% of 120 | 32% / 17% / 18% / 0% / 34% | 24% of 21 / - of 0 |
| 2, several | sasu_v8 | 2-3 (127), 2-1 (75), 3-0 (4) | 29% of 120 | 26% / 13% / 19% / 0% / 42% | 22% of 23 / - of 0 |
| 2, several | train | 2-3 (102), 2-1 (48), 1-1 (33) | 36% of 120 | 28% / 11% / 18% / 0% / 42% | 50% of 22 / - of 0 |
| 3, one item | XING | 1-2-2 (23), 1-1-2 (13), 1-1-0 (12) | 59% of 70 | 37% / 3% / 24% / 11% / 24% | 53% of 17 / 50% of 8 |
| 3, one item | sasu_v8 | 2-2-3 (51), 2-3-0 (14), 2-1-1 (7) | 67% of 70 | 36% / 7% / 20% / 19% / 19% | 57% of 14 / 85% of 13 |
| 3, one item | train | 2-2-3 (49), 2-3-0 (14), 2-3 (7) | 61% of 70 | 31% / 14% / 21% / 9% / 24% | 67% of 15 / 50% of 6 |
| 3, several | XING | 1-2-2 (38), 1-2-0 (19), 3-3-3 (16) | 43% of 176 | 25% / 5% / 24% / 9% / 37% | 65% of 43 / 40% of 15 |
| 3, several | sasu_v8 | 2-2-3 (76), 2-3-0 (31), 2-3 (16) | 45% of 176 | 20% / 7% / 24% / 16% / 32% | 69% of 42 / 46% of 28 |
| 3, several | train | 1-1-1 (34), 1-1-3 (30), 2-3-0 (26) | 36% of 176 | 20% / 4% / 16% / 11% / 49% | 71% of 28 / 55% of 20 |

### T7. The same tasks, where XING led with one property in every run (tasks that hold back a property)

| Budget, shopper, shape | Tasks | XING: heard | XING: passed | `sasu_v8`: heard | `sasu_v8`: passed |
|---|---|---|---|---|---|
| 3, all, one item | 22 | 61% of 54 | 25 of 44 | 70% of 54 | 24 of 44 |
| 3, all, several | 38 | 37% of 112 | 9 of 76 | 38% of 112 | 12 of 76 |
| 3, confusion, one item | 15 | 55% of 40 | 14 of 30 | 65% of 40 | 12 of 30 |
| 3, confusion, several | 27 | 35% of 78 | 9 of 54 | 36% of 78 | 8 of 54 |
| 3, pacing, one item | 7 | 79% of 14 | 11 of 14 | 86% of 14 | 12 of 14 |
| 3, pacing, several | 11 | 41% of 34 | 0 of 22 | 44% of 34 | 4 of 22 |

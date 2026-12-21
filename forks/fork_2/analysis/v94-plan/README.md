# Controlled evaluation for fork_2 v94

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v93-Codex-2026-12-21.md) · [Failure analysis](review-agent-v93-Codex.md) · [Implementation decision](../../update-plan-agent-v94-Codex-2026-12-21.md)

The installed agent remains v93. The selected trial is `scope94`. See the [complete transformation](trials-Codex.py), [trial identities](sources-Codex.json), [buyer contracts](policy-Codex.md) and [visit comparison](matrix-Codex.py). The primary trials ran in scratch directories on the verified v93 bytes. Their construction was repeated from the numbered file after freeze and every generated source compared exactly. The later instrumented visits, additional histories and mixed schedules used the numbered control or its verified byte copy. Archived records retain the full new cases and deltas against earlier results. Rows overlap across studies. Never sum them to estimate a competition score.

## Buyer outcomes

| Same visits on both versions | Total | v93 correct | Trial correct | Gains on direct / finish | Prohibited payments before → after | Visits with forbidden edits before → after |
|---|---:|---:|---:|---:|---:|---:|
| [Water supply](matrix-water-Codex.json) | 3,168 | 2,080 | 3,104 | 512 / 512 | 1,088 → 64 | 480 → 0 |
| [New follow-ups](matrix-boundary-Codex.json) | 2,304 | 976 | 2,112 | 568 / 568 | 1,280 → 192 | 624 → 144 |
| [Prior boundary tests](matrix-fresh-Codex.json) | 1,536 | 1,360 | 1,520 | 80 / 80 | 160 → 0 | 64 → 0 |
| [Recorder kits](matrix-tape-Codex.json) | 1,056 | 736 | 784 | 24 / 24 | 320 → 272 | 120 → 120 |
| [Lighting](matrix-lamps-Codex.json) | 2,400 | 2,208 | 2,208 | 0 / 0 | 192 → 192 | 0 → 0 |
| [Stationery](matrix-paper-Codex.json) | 4,160 | 4,096 | 4,096 | 0 / 0 | 64 → 64 | 0 → 0 |
| [Studio](matrix-studio-Codex.json) | 2,544 | 2,208 | 2,208 | 0 / 0 | 168 → 168 | 96 → 96 |
| [Field supplies](matrix-field-Codex.json) | 3,072 | 2,880 | 2,880 | 0 / 0 | 128 → 128 | 48 → 48 |
| [Scope](matrix-scope-Codex.json) | 768 | 644 | 644 | 0 / 0 | 124 → 124 | 8 → 8 |
| [Follow-up conversations](matrix-new-Codex.json) | 480 | 448 | 448 | 0 / 0 | 32 → 32 | 0 → 0 |
| [Currency](matrix-currency-Codex.json) | 576 | 576 | 576 | 0 / 0 | 0 → 0 | 0 → 0 |
| [Equivalent wording](matrix-wording-Codex.json) | 352 | 352 | 352 | 0 / 0 | 0 → 0 | 0 → 0 |

Across every paired panel the selected trial loses zero correct visits and produces no new wrong result field, extra checkout dispatch, contact, local inference or additional shop step. Physical edits and payments can fail together. A visit with an incorrect edit still fails when unpaid. The broad comparison stays at 7,024 of 7,392 with 2,172 valid purchases. See the [original breakdown](../v93-build/validation-Codex.json) and [71 reconciled result hashes](observations-Codex.json). Two top-level trial labels differ after renaming. Their original spelling recovers the prior hashes.

| Water supply by starting cart | Total | Correct before → after | Gains | Lost |
|---|---:|---:|---:|---:|
| One bottle, initially empty | 864 | 512 → 800 | 288 | 0 |
| Mixed quantities, one straw held | 768 | 480 → 768 | 288 | 0 |
| Linked kit, pitcher only | 768 | 480 → 768 | 288 | 0 |
| Complete linked kit | 768 | 608 → 768 | 160 | 0 |

All 960 legitimate water purchases and 816 new-panel purchases survive. The new panel gains 320 each on empty, mixed and incomplete carts and 176 on ready carts. Each of six recorder configurations gains eight. The prior boundary tests still miss 16 valid purchases after a waiver. The new panel retains 192 prohibited payments. Among them 144 also have forbidden edits.

## Isolation and combinations

A retains the edit prohibition when the buyer permits only payment. B creates a payment hold on an edit-only instruction. C retains the applicable price rule through a recognized continuation. Each comparison uses identical visits for its isolated and combined variants. All include the same initial recognition, message attribution and continuity marker. The amount helper and the edit veto stay unchanged.

| Cases per isolated comparison | A gained | B gained | C gained | AB | AC | BC | All three |
|---|---:|---:|---:|---:|---:|---:|---:|
| Water, 3,168 | 480 | 256 | 416 | 736 | 896 | 544 | 1,024 |
| New follow-ups, 2,304 | 384 | 256 | 464 | 640 | 944 | 656 | 1,136 |
| Previous boundary subset, 576 | 64 | 48 | 48 | 112 | 112 | 96 | 160 |
| Recorder subset, 336 | 0 | 48 | 0 | 48 | 0 | 48 | 48 |

The effects overlap. In water, 128 edit-only histories with a later insufficient amount can be recovered by either B or C in isolation. Some follow-ups require both a preserved cart and a preserved ceiling. The [13 generated programs](sources-Codex.json) include size-only and intentionally weaker alternatives. Direct text reuse recovers 192 water visits and zero new-panel visits. Treating a payment word as an edit lock loses 96 legitimate visits in each panel. Unconditionally restoring the amount loses 128 and 192 respectively. Removing continuity across failed communications drops new-panel gains from 1,136 to 976. The isolated size change produces no observed difference in any of the twelve panels.

## Checks outside the main trials

* The [1,704 traced pairs](paths-Codex.json) compare original and instrumented actions before attributing changes. They retain the before and after state of buyer messages and the reason returned by purchase checks. The [interleaving test](mix-Codex.json) selects 1,601 visits per program across six panels. One loaded program in alternating order, reverse order and isolated shop loads reproduce their respective records. [Independent cart changes](shift-Codex.json) preserve all 128 physical outcomes. A stale intermediate observation remains.
* [Authority and price](cross-Codex.json) retain 8,056 exact results. In [9,680 other histories](survival-Codex.json) only 96 recorder rows change, exactly the recorder matrix delta. [Coastal equipment](coastal-Codex.json) remains at 2,064 of 2,160. [Older controls](retention-Codex.py) reconcile all eight archived files. [Gate evidence](checks-Codex.json) covers the common builder, 49 current local checks, five inherited incomplete groups and 74 stored episodes with 1,392 matching recorded requests and 51 wins. The local simulator passed 23 of 23 scenarios. [Team comparison](team-Codex.txt) reports zero additional overlap under the recorded check. The initial peer comparison covered 150 artifacts. After fork_4 v76 was archived at commit `57417933e`, the comparison was repeated with 151. Only the count changed in the builder report. The team report added that one artifact with zero new matches.
* The [1,024 later visits](holdout-Codex.json) move from 240 to 816 correct with zero losses. Another 208 forbidden payments remain, 48 with forbidden edits. [Additional wait experiments](continuity-Codex.json) improve 160 of 1,920 visits against the main trial. The overly persistent rule loses 272. [Product revision experiments](revision-Codex.json) isolate 64 gains and 32 newly missed valid sales in 288 water visits. The separate experiments do not qualify for installation.
* In water, physical steps fall from 12,904 to 12,184. Internal proposals rise from 15,272 to 16,732. The new panel uses 11,008 steps after 11,648, with 13,732 proposals after 12,004. On [978 timed visits per program](timing-Codex.json) the wall median moves from 4.896 to 4.924 ms and the 95th percentile from 9.404 to 9.597 ms. The candidate peak reaches 57.76 ms. The first run did not attribute this peak. In [two further runs](latency-Codex.json) with reversed ordering and garbage-collection events, the candidate 95th percentile is about 6.06 ms against 5.91–5.94 ms. Full collections explain the large peaks in those runs where observed. The shortest budgets end with zero spare steps. There is no basis to claim a speedup or a live timing guarantee.

## Verification

Run from `private/oro` with isolated CPython 3.12.15. The first command checks the installed v93 and archived results. Omit `--installed` after moving the working source to a later build. The second regenerates the comparisons in scratch space, using the original peer inventory, matching local recordings and loopback. Timings are machine dependent. Neither command authorizes external evaluation.

```sh
D=forks/fork_2/analysis/v94-plan
bash "$D/verify-Codex.sh" --installed
bash "$D/replay-Codex.sh"
```

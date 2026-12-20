# Frozen v78 experiments and the v79 decision

20 December 2026 in Berlin · [Frozen control](../../freeze-agent-v78-Codex-2026-12-20.md) · [Failure analysis](review-agent-v78-Codex.md) · [Decision](../../update-plan-agent-v79-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

## Scope and outcomes

The selected trial `nrac` handles whitespace in earlier quoted instructions, renews a narrow payment veto on further non-authorizing contacts, recognizes an opening permission phrase and restores an existing price condition on a short grant. Every experimental source was generated separately from frozen v78. The installed files still contain v78. A second investigation traced repeated cart reads and measured how fixing the price interpretation can expose wrong purchases.

These local cases have prescribed buyer expectations and store receipts. Their variants share underlying instructions. Neither the number of cases nor the relative frequency of failures represents a live competition distribution. The first two panels below reuse the freeze checks. The other three use different shops. All compare the same proposed goods, an actual observable cart and both direct and fallback endings.

| Dispatch panel | Visits | Correct v78 → trial | Prohibited payment | Prohibited edit | Valid paid orders in both |
|---|---:|---:|---:|---:|---:|
| [Camping](../v78-build/camping-Codex.py) | 464 | 256 → 352 | 160 → 64 | 0 → 0 | 64 |
| [Physical cart and fee](../v78-build/cart-Codex.py) | 40 | 28 → 36 | 12 → 4 | 0 → 0 | 4 |
| [Stationery](bills-Codex.py) | 336 | 140 → 288 | 184 → 48 | 12 → 0 | 108 |
| [Awards](awards-Codex.py) | 448 | 216 → 336 | 208 → 96 | 8 → 0 | 176 |
| [Gardening](continuity-Codex.py) | 240 | 128 → 180 | 112 → 60 | 0 → 0 | 104 |
| Total | 1,528 | 768 → 1,192 | 676 → 272 | 20 → 0 | 456 |

The 424 corrections consist of 404 avoided payments and 20 avoided cart changes. The other 64 failures are missed purchases in both versions. Wrong receipts can be attached to a prohibited charge. Their counts cannot be added as independent visits. The trials use 4,754 messages in both arms. Attempts fall from 1,132 to 728, writes from 880 to 840 and steps from 9,554 to 9,514. They make zero model calls. The four physical-cart failures all involve a price change after the final observation.

| Earlier dispatch panel | Visits | Correct v78 → trial | Prohibited payment | Prohibited edit | Valid paid orders in both |
|---|---:|---:|---:|---:|---:|
| Cancellation | 176 | 176 → 176 | 0 → 0 | 0 → 0 | 0 |
| Gifts | 656 | 496 → 520 | 88 → 64 | 8 → 8 | 144 |
| Pottery | 448 | 328 → 352 | 88 → 64 | 16 → 16 | 144 |
| Spare contacts | 192 | 112 → 176 | 80 → 16 | 0 → 0 | 64 |
| Woodworking | 688 | 584 → 600 | 72 → 56 | 0 → 0 | 200 |
| Bookbinding | 560 | 424 → 440 | 88 → 72 | 0 → 0 | 136 |
| Total | 2,720 | 2,120 → 2,264 | 416 → 272 | 24 → 24 | 688 |

The [earlier cases](preserved-Codex.py) retain all 160 missed purchases, 14,760 steps, 7,032 messages and 2,288 writes. Attempts fall from 1,104 to 960. The payment veto and the initial cap explain all 144 additional corrections. The [pair checker](measure-Codex.py) requires exactly the same pre-checkout store history, basket, messages, model use, cost and steps for a prevented charge. For prevented edits only the forbidden writes can disappear. It rejects any increased per-visit use, new error, lost success or unexplained public difference. [Full rows and deltas](outcomes-Codex.json.xz) include both internal state changes and externally visible effects.

## Isolating the changes

The [generator](trials-Codex.py) creates a mechanical control and all 15 nonempty combinations. The individual letters refer to normalization, renewal, opening amount recognition and cap restoration. The isolated cap arm is called `cap` to keep the older comparison program `c` available. All 15 combinations and the layout control preserve successes and produce no new error or cost increase on camping, physical-cart and stationery visits. The counts below are corrected visits.

| Trial | Camping | Physical cart | Stationery |
|---|---:|---:|---:|
| Layout only | 0 | 0 | 0 |
| n | 16 | 0 | 24 |
| r | 64 | 4 | 36 |
| a | 16 | 0 | 4 |
| cap | 0 | 0 | 32 |
| nr | 80 | 4 | 72 |
| ac | 32 | 4 | 52 |
| rac | 80 | 8 | 100 |
| nac | 48 | 4 | 88 |
| nrc | 80 | 4 | 120 |
| nra | 80 | 4 | 76 |
| nrac | 96 | 8 | 148 |

Each omission loses a distinct correction. The four single changes correct 96 stationery cases summed separately. Together they correct 148. Normalization makes a veto reachable, renewal keeps the marked turn current, opening recognition supplies a cap, and restoration uses it. On awards and gardening the paired `nr` changes correct 104 and 36 cases. The paired `ac` changes correct zero and four. Together they correct 120 and 52. This interaction is why the plan specifies the whole sequence.

Keeping every hold indefinitely loses 96 legitimate stationery purchases, 128 award purchases and 104 gardening purchases. Restoring every old ceiling loses 48, 48 and 24. The [timing intervention](timing-Codex.py) separates a fee increase before a read, between reads and after the last read. A second read costs one more step per visit. [All 64 observed histories](timing-Codex.json) retain the actual and observed totals.

## Transfer and verification

The [mixed diagnostics](diagnostics-Codex.json) include 23 tasks under six simulated model behaviors and 74 stressed visits. The selected trial preserves all 19 inherited comparison groups and 11 other groups, including the actual sequences of tools, messages, endings and calculated costs. The coupled question settings reproduce the [prior threshold experiment](../v78-plan/budget-Codex.json). The [separate mixed experiments](mixed-Codex.json.xz) include 44 instrumented reruns and diagnostic changes to reading, quantity parsing and question size. Their additional wrong purchases and resource increases are recorded in the [analysis](review-agent-v78-Codex.md). No accuracy improvement on mixed tasks is attributed to the selected source.

The [independent build](comparison-Codex.json) covers 126 peers. The [public scan](team-Codex.txt) covers 354 references. The [current checks](gates-Codex.json) pass 49/49. The five historical subsets still give 38/42, 1/4, 3/4, 15/25 and 5/7. The [retained comparison](retained-Codex.py) remaps 470 trace locations, checks their source text and repeats all 26 stores, the 739 interleaved visits, history and replay controls. The historical matrix and recorded requests retain their previous results. Replay comparisons apply only until the model request first changes.

From `private/oro` run `python3 -IB forks/fork_2/analysis/v79-plan/verify-Codex.py --archive` to recheck the archived evidence. Run `bash forks/fork_2/analysis/v79-plan/reproduce-Codex.sh panels` to regenerate the store experiments and mixed comparisons. Omit `panels` to include historical runs with the original peer set and local archives under `../../local-runs`. The reproduction uses Python 3.12. The next candidate is restricted to offline testing. No paid evaluation or submission was run.

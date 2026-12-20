# Frozen v79 experiments and the v80 decision

20 December 2026 in Berlin · [Freeze](../../freeze-agent-v79-Codex-2026-12-20.md) · [Failure analysis](review-agent-v79-Codex.md) · [Decision](../../update-plan-agent-v80-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

## Scope and outcomes

The proposed combination `ftnvp` protects cancellation, a payment hold and two simultaneous price limits in a bounded set of conversations. All successor files were generated outside the working tree from frozen v79. They are experimental. The agent installed in the repository remains v79. No provider, wallet or submission service was used.

Every dispatch case starts with known products and grades what the store saw against the buyer's intended outcome. A correct visit can be a justified refusal. Multiple variants share a narrative. Neither the distribution nor a pooled percentage predicts competition performance. The [archive](outcomes-Codex.json.xz) stores the baseline and per-candidate differences for every visit. The [checker](verify-Codex.py) reconstructs the rows, compares the 13 earlier controls to their prior evidence and checks each change of action.

| Dispatch comparisons | Visits | Correct v79 → trial | Prohibited payment | Prohibited edit | Valid paid orders in both |
|---|---:|---:|---:|---:|---:|
| [Café supplier](counter-Codex.py) | 512 | 208 → 424 | 272 → 80 | 32 → 8 | 144 |
| [Spoken price conditions](boundaries-Codex.py) | 432 | 176 → 432 | 256 → 0 | 0 → 0 | 176 |
| [Music shop](../v79-build/music-Codex.py) | 512 | 320 → 416 | 160 → 80 | 16 → 0 | 112 |
| [Two receipt formats](../v79-build/receipts-Codex.py) | 96 | 80 → 88 | 16 → 8 | 0 → 0 | 40 |
| Camping | 464 | 352 → 368 | 64 → 48 | 0 → 0 | 64 |
| Physical cart | 40 | 36 → 36 | 4 → 4 | 0 → 0 | 4 |
| Stationery | 336 | 288 → 288 | 48 → 48 | 0 → 0 | 108 |
| Awards | 448 | 336 → 384 | 96 → 48 | 0 → 0 | 176 |
| Gardening | 240 | 180 → 228 | 60 → 12 | 0 → 0 | 104 |
| Cancellation | 176 | 176 → 176 | 0 → 0 | 0 → 0 | 0 |
| Gifts | 656 | 520 → 528 | 64 → 64 | 8 → 0 | 144 |
| Pottery | 448 | 352 → 368 | 64 → 64 | 16 → 0 | 144 |
| Spare contacts | 192 | 176 → 176 | 16 → 16 | 0 → 0 | 64 |
| Woodworking | 688 | 600 → 600 | 56 → 56 | 0 → 0 | 200 |
| Bookbinding | 560 | 440 → 440 | 72 → 72 | 0 → 0 | 136 |
| All paired dispatch visits | 5,800 | 4,240 → 4,952 | 1,248 → 600 | 72 → 8 | 1,616 |

Of the 712 corrections, 648 suppress prohibited checkouts and 64 suppress unauthorized cart changes. **The number of correct purchases does not increase.** There are still 240 missed orders. Wrong receipt and wrong cart flags overlap other errors. Model attempts and cost are zero throughout the dispatch studies. Messages remain at 16,538, checkout attempts fall from 2,864 to 2,216, writes from 4,120 to 3,992 and steps from 34,186 to 34,058. The [pair checks](../v79-plan/measure-Codex.py) require the same store history up to a prevented charge, or removal of only the prohibited writes for a corrected cart. They check each visit for lost successes, new errors, unexplained actions and higher use of resources.

## What each change contributes

The [generator](trials-Codex.py) constructs a layout control and all 31 nonempty combinations. The café supplier sells a grinder alone or with a scoop and funnel. It crosses 32 narratives with two basket sizes, fresh and prefilled carts, two ending routes and zero or two spare contacts. It repeats 96 visits per arm in alternating order after isolated runs. The layout control is identical in state and behavior. All 31 combinations retain the prior successes and stay within the resource limits on this panel.

| Change | Corrections alone | Corrections with this change omitted from the full proposal | Marginal corrections in the full proposal |
|---|---:|---:|---:|
| f, additional fee questions | 8 | 120 | 96 |
| t, quoted text on the named surface | 24 | 88 | 128 |
| n, two exact reply wrappers | 16 | 152 | 64 |
| v, explicit renewed hold | 32 | 168 | 48 |
| p, simultaneous conditions | 32 | 152 | 64 |

Individual corrections sum to 112. The combined result is 216. An early unrecognized quotation can destroy the state that all later checks consume. Counting individual gains as independent would miss this effect. A permanent veto corrects 264 cases but loses 96 allowed orders. Replacing the first ceiling with the latest corrects only 184 cases and leaves 32 more charges than the selected combination.

The second study crosses four buyer phrases, three opening limits, three new limits and three observed fees within one cent of the original total, two basket sizes and two endings. The buyer supplies the comparison in text. The checker recomputes the permitted amount, strictness on equal ceilings, final stored pair, observed total and actual purchase. Replacement alone leaves 40 prohibited payments here. The selected trial preserves all 176 allowed orders and blocks all 256 forbidden ones. This result is limited to direct grants in the tested sequence and visible fees.

## Independent product and conversation probes

The [mixed archive](mixed-Codex.json.xz) includes each changed result, the [instrumented calls](traces-Codex.py), seven matched shopper disclosures, [field tests](schema-Codex.py) and [requirement transitions](facts-Codex.py). The [reconciler](details-Codex.py) checks the source of each alternative, the actual decision, the action list and individual resource use. The [receipt and question alternatives](basket-Codex.py) are independent diagnostics. The last row combines the permissive reader with the proposed payment changes to detect interactions.

| Mixed visits, 138 per arm | Correct | Wrong orders | Adjacent cart reads | Model attempts | Steps | Simulated cost | Visits costing more |
|---|---:|---:|---:|---:|---:|---:|---:|
| v79 and selected proposal | 20 | 5 | 170 | 2,705 | 2,622 | 4.8629 | 0 |
| Exclude a recognized price from quantity | 42 | 11 | 25 | 2,489 | 2,283 | 4.4815 | 2 |
| Also check all item counts | 42 | 11 | 25 | 2,490 | 2,283 | 4.4837 | 2 |
| Hold for a missing group answer only | 20 | 5 | 175 | 2,710 | 2,622 | 4.8718 | 4 |
| Price exclusion and hold | 42 | 5 | 25 | 2,547 | 2,291 | 4.5812 | 6 |
| Reconciled counts and hold | 42 | 5 | 25 | 2,548 | 2,291 | 4.5834 | 6 |
| Price exclusion and proposed payment changes | 42 | 11 | 25 | 2,489 | 2,283 | 4.4815 | 2 |

All arms use 305 messages. Reconciling quantity aliases adds one simulated call and 0.0022 cost on one redirected-value visit relative to its corresponding price-exclusion arm. This difference is checked explicitly. The hold plus reconciliation preserves the original 20 wins and avoids all six newly wrong purchases on these fixtures. It requires more calls on three visits and higher cost on six. The single stored item can also be overwritten. These changes remain outside the selected source.

## Reproduction and limits

Use Python 3.12 from `private/oro`. Run `python3 -IB forks/fork_2/analysis/v80-plan/verify-Codex.py --archive` for offline reconstruction. Run `bash forks/fork_2/analysis/v80-plan/reproduce-Codex.sh panels` for new dispatch, simulator and diagnostic results. Omitting `panels` also requires the original peer set and historical archives under `../../local-runs`. The [build comparison](comparison-Codex.json), [current and historical checks](gates-Codex.json) and [reference scan](team-Codex.txt) are separate from buyer outcomes. Historical model evidence ends at the first changed request.

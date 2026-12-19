# Evidence for the fork_2 v66 decision

December 19, 2026 in Berlin · [Frozen v65](../../freeze-agent-v65-Codex-2026-12-19.md) · [Failure analysis](review-agent-v65-Codex.md) · [Test design](protocol-Codex.md) · [Final plan](../../update-plan-agent-v66-Codex-2026-12-19.md)

The selected `cny` trial recognizes two more kinds of missing sign-off and preserves a cancelled stop through certain direct preferences and withdrawals. The trial is a reproducible experiment. Frozen v65 remains installed for evaluation. Outstanding unsafe payments and cart changes block submission.

## Coverage by inventory and procedure

The [store runner](stores-Codex.py) reconstructs the keyed v65 control and verifies its digest for every panel. [Audio](audio-Codex.py) introduces a speaker pair, a receiver, a cable, another seller, different operation names and independent approval labels. These public-entry visits use scripted model proposals. A correct visit needs all requested duties, a correct basket and bill or a valid safe ending. A prohibited bill includes violations of price, disclosure or compatibility even after a genuine “yes”. Each denominator describes a deliberately constructed panel. Labels can overlap.

| [Panel](stores-Codex.json) and variations | Correct v65 → trial | Prohibited purchases | Valid purchases retained | Gains by line count |
|---|---:|---:|---:|---|
| [Audio](audio-Codex.json), failed or merchant reply, direct and nested retries, alterations, conditions and agreed signals | 146 → 278 / 322 | 176 → 44 | 100 | 66 single, 66 triple |
| [Irrigation](../v65-build/README.md), packs, two units, thread constraints, two sellers, hidden changes, prefilled or pending carts, 18 or 26 steps, shared ending | 244 → 292 / 358 | 103 → 55 | 106 | 24 single, 24 four-line |
| [Winter accessories](../v65-plan/winter-Codex.py), one pair or three products, quoted contracts, later correction and multiple punctuation marks | 254 → 278 / 296 | 38 → 14 | 96 | 12 single, 12 triple |
| Photography, two sellers, compatible accessories, fee changes, partial carts, shared finish | 296 / 360 | 40 | 122 | 0 |
| Tea, three shelves, conflicting reply fields | 92 / 108 | 16 | 40 | 0 |
| Gifts, changed limits, packs, early contact | 159 / 186 | 18 | 85 | 0 |
| Hardware responses, early or final contact, ordinary or strict assent | 138 / 184 | 26 | 44 | 0 |
| Paper, one shelf with three product types and unfamiliar tools | 44 / 48 | 0 | 14 | 0 |
| Eight contracts with the same checkout question | 54 / 64 | 10 | 24 | 0 |
| Yarn, one or two lines, ordinary sign-off and varying ceilings | 380 / 440 | 24 | 122 | 0 |
| Same yarn with explicit approval | 304 / 440 | 8 | 46 | 0 |
| Sewing, alternate buyer, changing inventory and 10 to 18 steps | 142 / 208 | 16 | 50 | 0 |
| Hardware, partial carts, changes affecting different products, 13 to 22 steps | 228 / 296 | 18 | 64 | 0 |
| Short hardware visits, three lines, 14 steps | 39 / 54 | 3 | 9 | 0 |

All 204 repairs replace the prohibited purchase with a correct refusal. No earlier operation, model request, packet, amount, message, event, cart, quantity or approval label changes. Audio, irrigation and winter use 4,298, 5,159 and 4,056 model requests and 3,716, 4,900 and 3,429 store operations respectively under both programs. `n` accounts for 90, 36 and 12 gains. `y` accounts for 42, 12 and 12. Their exact disjoint union equals the joint result. The cancellation change alone has no effect on those stores. The [case index](residuals-Codex.json) retains all other errors including missed orders, attempts, incorrect receipts and missing questions or notices.

Each program also runs 766 alternating visits from irrigation, winter, paper and the contract panel in reverse order in one loaded instance. All equal their isolated histories. The selected audio run also matches a separate permutation. The [traces](trace-Codex.json) reproduce 15 visits on four programs after instrumentation. [Predicate checks](boundaries-Codex.json) record 2,450 eligible cases in 2,128,896 combinations and one marker exit in 24 checks. Each combination exercises an isolated condition.

## Cancellation and subsequent instructions

These controlled histories exercise the agent's dialogue, cart and ending paths with a fixed proposed order. They isolate permission from search and product quality. They include direct and finish dispatch and one or three lines. The fresh panel adds prefilled carts, observed and failed delivery, an agreement introduced during the conversation, limited and unrestricted restarts. The [longer sequences](sequences-Codex.py) and [agreement challenges](conditions-Codex.py) add later instructions after a preference or withdrawal.

| Comparison | Correct v65 → trial | Unauthorized edits | Unauthorized payments | Missed orders | Previously correct outcomes lost |
|---|---:|---:|---:|---:|---:|
| [Original cancellations](authority-Codex.json) | 24 → 28 / 48 | 16 → 12 | 4 | 4 | 0 |
| Other follow-ups | 8 / 32 | 20 | 0 | 4 | 0 |
| Additional preference, correction and preparation cases | 16 → 32 / 48 | 28 → 12 | 0 | 4 | 0 |
| [Fresh one and three-line visits](authority-Codex.py) | 100 → 116 / 144 | 36 → 20 | 0 | 8 | 0 |
| [Third instruction](sequences-Codex.json) | 16 → 56 / 72 | 48 → 8 | 0 | 8 | 0 |
| [Word, category and quoted conditions](conditions-Codex.json) | 28 → 40 / 60 | 28 → 16 | 0 | 4 | 0 |
| Earlier dialogue | 504 / 672 | 24 | 132 | 24 | 0 |
| Revisions | 112 / 144 | 0 | 32 | 0 | 0 |

The preference-only trial repairs eight additional and eight fresh histories. Withdrawal alone repairs four original, eight additional and eight fresh histories. Changes are disjoint. The same candidate with either or both payment branches preserves those results. Every improved public trace drops writes and uses fewer steps with the same contacts, receipt and payment record. Internal state also changes on 16 fresh, 32 longer and 12 agreement histories with unchanged public actions. The audit compares these histories too. A later question can still clear the stop. A fresh explicit purchase can still be missed. Twelve of the 24 earlier dialogue edit failures overlap with payment failures.

## Rejected alternatives and remaining risks

| Trial | Outcome and reason for exclusion |
|---|---|
| `prefix` | 158 audio gains but 66 losses. A legitimate affirmative or a later correction is discarded. |
| `stay` | Retaining every cancelled stop loses 20 fresh, 16 additional, 12 earlier dialogue, eight other follow-up, four original, 16 longer and 24 agreement histories. |
| `bare` and `initial` | Ignoring restart agreements loses four additional and 12 fresh preparations. Looking only in the opening request still loses four agreements made during conversation. |
| `whole` and `wholeny` | Searching the earlier text for the entire answer gives 20 fresh gains. An independent word or class condition exposes 16 gains paired with 16 losses in 60. The selected scope keeps all 16 valid preparations and repairs 12 histories. It deliberately leaves four of the original 20 fresh gains unclaimed. |
| [Product links and equality](fittings-Codex.json) | An added link changes search order without removing the eight invalid bills in 32. Direct attribute equality removes all eight but loses 20 valid purchases, generates 28 false reasons and adds 84 model requests. Neither belongs in the candidate. |
| [Stale offers](changes-Codex.json) | Both programs match the original 72 hardware and 78 photo histories. Twelve and 30 prohibited charges remain respectively. Prior broad event invalidation also lost valid orders. Review the [specific dependencies](review-agent-v65-Codex.md#3-correct-approval-for-an-obsolete-offer) before changing any shared reader. |

## Reproduction and limits

The [source audit](audit-Codex.py) pins 61 control files, regenerates [19 program identities](sources-Codex.json), repeats the [layout proof](layout-Codex.json) and verifies the keyed comparisons. The generator produces the selected bytes from frozen v65. No alternate agent is installed. [The audit report](audit-Codex.json) also checks the adverse trials.

The [matrix](matrix-Codex.json) remains at 3,531/4,156. All [1,318 preservation cases](preserve-Codex.json) match. [Replay](replay-Codex.json) preserves 252 wins, 362 completed transcripts and eight earlier divergences in 370 attempts. Reuse stops at a changed request. The [earlier groups](previous-Codex.json) reproduce their prior histories except the four withdrawals in the ordinary and deliberately cleared variants. Those match the previously recorded stop histories exactly. The sticky variant is unchanged. This repeats the same four controls and contributes no additional gains. See [retention](retention-Codex.json), [legacy](legacy-Codex.json), [other products](keep-Codex.json), [historical controls](controls-Codex.json) and [recorded outcomes](recorded-Codex.json).

[Current checks](gates-Codex.json) pass 49/49 and retain 156 purchases in 672 separate recovery histories. Historical exceptions remain 38/42, 1/4, 3/4, 15/25 and 5/7. The [trial build](build-Codex.json) passes 102 peer comparisons and the [team report](team-Codex.txt) covers 354 public sources. The inventory grew since the v65 freeze. Comparisons are specific to those inputs.

From private/oro at this decision run `python3 -IB forks/fork_2/analysis/v66-plan/audit-Codex.py --working`. Omit `--working` after the working copy advances. For a [full offline rerun](reproduce-Codex.sh) use `bash forks/fork_2/analysis/v66-plan/reproduce-Codex.sh` with the corresponding local archives and peer inventory. The script compares the newly generated reports with the archive.

During investigation an older runner treated the name `packed` as its own v63 control. The new runner calls the same fixtures directly and compares them against pinned v65 histories. An older equality assertion also flagged the four changed withdrawals. The new comparison checks both unchanged controls and the exact four known safe histories, keeping the old expectations intact. Correcting a product name in the fresh fixture to match the question left all original classifications unchanged. The revised candidate was then run through the studies again. No paid inference, qualification, live competition or submission was performed.

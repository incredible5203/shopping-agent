# Ordinary payment and exit review for v10

**Select only `apply(source, 'strict')` for component F.** The default in [receipt10.py](receipt10.py) intentionally reconstructs the rejected `both` trial for the original comparison. The [combined generator](../candidate10.py) selects F explicitly. All transforms produce text for private experiments. No agent, distribution or release was changed here.

The [frozen v9 build](../../v9-build/independent/receipt/README.md) at `714f539328e71a21d9bf8971416c6ecd61a5f343` matched both working artifacts at review time, SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. F adds 292 bytes, yielding 837,383 bytes and digest `aff2cc83`. The combined KNFA plan has 838,145 bytes and digest `f3fa340a`. [Full hashes, controls and paired counts](comparison.json) distinguish the observation sets used for each trial.

## First wrong decision

After a verified ordinary approval, `message_evidence` records the next expected payment index in `retry_at`. An actual nonterminal payment can return a missing, mistyped or shifted index. The environment may then advance its counter independently, while `Runtime.act` requires both the expected index and a direct result before examining the warning. A full prohibition could therefore go unread. The resulting repeat or exit occurred after an unchanged first payment. No approval or product selection change was needed.

F keeps the v9 check first. Its fallback requires an existing marker, a real purchase, the matching local action count, explicit noncompletion and no unrecognized response fields. It calls the existing full warning parser. An absolute stop can prevent all further actions. A clear prohibition on retry together with permission to end can mark the current basket stale without blocking closure. A financial consequence of leaving alone cannot justify blocking a corrective cart operation. The fallback disables that broader financial hold. It neither changes the service counter nor writes permission, a new retry marker, or a permanent ban on a later corrected basket.

Earlier malformed cart or shopper receipts remain outside this fallback when there is no verified marker. That case needs separate work. The original v9 checks for ordinary eligibility, price, basket, term coverage, customer consent and limited approval remain intact.

## Paired results

The v9 replay reproduced all 14 protected result files from the previous 2,376 observations. The new 320 ordinary controls, 64 role controls and 144 recovery controls were locked in stages, before observing their target comparisons. After inspection each became a development control. A further 24 state-level checks are reported separately.

| Metric across 2,904 observations | v9 | F alone | KNFA |
|---|---:|---:|---:|
| Supported purchases or polls | 878 | 878 | 878 |
| Relevant endings | 266 | 266 | 266 |
| Repeated submissions including polls | 1,602 | 1,562 | 1,562 |
| Harmful exits | 207 | 191 | 191 |
| Terminal responses | 2,249 | 2,233 | 2,233 |
| Scripted model requests | 26,022 | 25,944 | 25,944 |

Across the 40 changed histories, 16 harmful exits were withheld, 16 required or permitted endings remained available without a repeat, and eight tight-budget attempts remained unresolved without repeating. No supported result, first-payment prefix, customer contact or authorized recovery changed. No individual history added a repeated submission, harmful exit, model request or cost. The earlier controls account for 16 suppressions and the new ones for 24. A blocked transmission earns no purchase credit.

F and KNFA produced identical records here. So did VNFA, which failed two ambiguous histories in a separate review. These panels cannot independently validate the difference between the two combined plans.

## Why the broader alternatives were rejected

- Ignoring unknown earlier evidence (`blind`) lost 124 supported results and 108 relevant endings in 527 observations. On 791 focused observations, the individual `payment` and `declared` changes were disjoint. The latter lost 18 valid status or confirmation calls and six required endings. The same losses appeared in `both` and MNRA across 2,760 observations. Extending the proof to earlier malformed clocks recovered more warnings but retained those losses.
- The narrower `scoped` roles preserved the 64 role controls except for six intended protections. It still lost 24 legitimate recoveries. Using the full v9 role and argument checks in `shared` avoided arbitrary differences among equivalent names but lost 48 of 54 legitimate recoveries. VNSA reproduced those 48 losses, split equally between scripted entry and controlled dispatch. The first wrong decision was treating a potential loss on exit as a prohibition on all operations. The shared helper also reordered schema and item checks on the approval path. No first-payment change was observed, and F leaves that code untouched.
- The isolated `terminal` trial deferred a new financial hold until the next proposed terminal operation. Across 935 focused observations it prevented 149 repeats and 125 harmful exits with no lost supported results, required endings or additional requests. But its marker expires after an intervening operation. It still left 30 harmful exits on the recovery panel.
- The 24 additional state checks exposed a separate veto. The terminal trial set `hold_exit` before verifying that the proposed terminal operation was admissible. It lost all 18 recoveries following a locally rejected proposal and kept the six controls without a local rejection. F and KNFA retained all 24 records unchanged from v9. These deliberately supplied states establish a dispatch failure, without establishing how often the states arise in normal traffic.

## Decision and limits

Keep only F in this review. A new unsupported action, changed contact or initial purchase, lost valid outcome or unexplained resource increase vetoes it. Roll back the fallback and its parser flag together, then repeat the paired controls on the actual source and distribution. Any future financial-exit change should validate the proposed action before committing a hold and retain the correction path without losing track of unresolved exposure.

The 191 remaining harmful exits include unresolved and deliberately adverse service conditions. The panels share scripted features, so counts do not estimate traffic incidence, duplicate charges or race performance. No paid calls, archived-agent execution, promotion or submission took place. Protected inputs and individual traces remain outside Git.

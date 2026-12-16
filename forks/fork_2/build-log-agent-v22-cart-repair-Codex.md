# Fork 2 v22 cart repair · December 16, 2026

**Decision.** Keep this development build unfrozen. The changed checkout,
consent and review paths pass their paired offline controls. Strict replay
leaves five of the last 18 complete purchases unresolved, including the
8,259-cent KE6 order. The repair does not establish a score gain. No new
provider calls, paid jobs, candidate registration or submission took place.

The [final plan](update-plan-agent-v22-cart-evidence-2026-12-16.md) at
`d4d0ef1dc` starts from `97b8f55bf`. The [source](agent.py) and
[distribution](dist/agent.py) are byte-identical at 881,727 bytes, up
20,675 bytes from the held build. They leave room for 18,272 additional
bytes under the strict limit. SHA-256 is
`d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9`.
The [build report](analysis/v22-plan/build-gate-d5d5f377.json) passes
the entry point, size, static, identity, explanatory text and similarity
checks across 24 comparisons. The largest structural and prompt Jaccards
against unpublished artifacts were 0.072615 and 0.358996.
The static comparison covered 352 public sources and 41 current or
previously submitted team artifacts. Of 1,210 normalized functions and
202 long prompt paragraphs, 935 functions and 173 paragraphs occur in public
code. Excluding that public overlap left zero shared functions or paragraphs
with other team agents. The [comparison counts](analysis/v22-plan/cart-repair-overlap-Codex.txt)
use the repository's function and paragraph extractors with parallel file
reads. No archived winner was executed.

## What changed at the store

- **Payment.** Initial writes and retries use the same receipt checks.
  The successful cart revision, exact line quantities, transaction price
  aliases, currency, mandatory charges and amount due must agree. A charge
  of 220 plus 40 now stops at 240 and passes at an inclusive 260. A
  verified read of 220 with a 150 line under an item limit of 180 remains
  usable when the other line lacks a price. Extending the limit to that
  other line requires more evidence. A view listing only IDs and quantities keeps a matching valid receipt.
  The ordinary catalog fallback requires no quote session, payment receipt
  or required line price. It cannot settle a repricing.
- **Messages.** Totals and consent use the same converted amount and cart.
  USD 1.50 and 150 US cents keep the same valid notice. A price change,
  quantity change or substitution invalidates affected duties. The agent
  reserves steps for remaining notices, approval and the terminal action.
  A temporary wait can prompt one later confirmation after an intervening
  action on the same terms. An affirmative reply is required to release it.
  A refusal, silence or failed delivery cannot release the hold.
- **Comparisons.** Bounded discovery keeps plausible alternatives visible
  without letting unverified stock or identity force a decision. A held
  line uses its matching transaction price. Rivals use their own offers.
  Objective evidence is checked again after relevant changes, including
  a newly competitive rival, changed quantity or a restored cart. A cleared
  price conflict leaves an independent color or stock veto intact. Purchase
  guards make no review model calls.
- **Dispatch.** A refused edit stops queued writes and the purchase in that
  batch. A read may still run. The planned lines and quantities must match
  the actual cart before dispatch. No blind second purchase follows a store
  refusal. If the last action itself is refused, there is no remaining
  action for a decline. The tests distinguish this from a prior hold with
  enough time to decline explicitly.

Question selection, provider settings, the replica, the shared grader and
the five unnamed stock cases remain unchanged. The function bodies of
`ask_next`, `next_ask`, `settle`, `proven_basket`, `code_pass`, `spending_hold`,
`ask_models` and `call_model` match the starting source by AST.

## Paired offline controls

The [stage record](analysis/v22-plan/cart-repair-verification-Codex.json)
pins the intermediate hashes, test counts, first holdout log digests and
four fixed orders. The columns below repeat the same current tests on each
source. The local review column excludes the archived checkpoint.

| Source | Amount | Consent | Local review | Dispatch |
|---|---:|---:|---:|---:|
| Paid correction `dd58245f9` | 36/64 | 21/48 | 29/55 | 274/300 |
| Held `97b8f55bf` | 44/64 | 21/48 | 31/55 | 278/300 |
| First combination `2e1a0ca8` | 64/64 | 43/48 | 51/55 | 282/300 |
| Final `d5d5f377` | 64/64 | 48/48 | 55/55 | 300/300 |

The amount-only build passed 64 amount checks and stayed at 21 consent
passes. The consent-only build reached 43 consent passes and retained 44
amount passes. Discovery alone moved review from
31 to 42 passes. Rechecking reasons raised that to 55. The first combined
build lost four of those passes on held-line pricing, a newly cheaper
third rival and a two-unit shortage. The next revision reconciled later
offer changes with the current receipt. The dispatch sweep then exposed
16 failed mutation paths and two mixed batches continuing after refusal.
`c803da73` stopped those continuations. The static check also required
renaming an internal review field. The historical comparison exposed a
lost second confirmation after a temporary wait and a blocked additive
quantity repair. Both were reproduced and fixed. A later control found that a quantity-only
read could hide a matching full receipt. The repair reuses the receipt only
for the same lines when no price recheck is pending. The [quantity-view
controls](checks/v22_cart_count_views.py) moved from 7/9 to 9/9, restoring
two affordable orders.

A case-by-case check of the old approval suite showed that an unchanged
pass count hid one gain and one loss. Handling failed delivery fixed C2b,
but W9 repeated approval after two indirect questions. The final build
recognizes both forms and preserves the refusal checks. Eight supplemental
wording controls confirm that a yes to a stock, color or size question
cannot stand in for order approval. The stage record includes the exact
questions and outcomes.

| Further checks | Result |
|---|---|
| [Price and fee probes](analysis/v22-plan/audit_quote_preservation.py) | 16/16 |
| [Review probes](analysis/v22-plan/audit_review_preservation.py) | 11/11 including the 3,199 alternative to 4,800 at AE step 20 |
| [New review suite](checks/v22_cart_review_repair.py) with the archived case | 56/56 |
| [Six terminal paths](checks/v22_cart_dispatch_repair.py) | 300/300 with shared and separate tools, final steps, denials and retries |
| Existing expanded controls | 261/261 across basket 83, checkout 41, holdout 7, refusal 10, refresh 31, spending 24, review 37 and mutations 28 |
| Original seven suites from `dd58245f9` | 220/221. The old refresh test expects another read after a valid full write. The actual checkout sequence is 1,500 refused then 1,600 accepted. The acknowledgement-only control still requires a read. |
| Approval in isolation and in the suite | 10/10 with identical case outputs |
| Existing second holdout | 8/8 with only the local hash pin changed |
| [Registered combinations](analysis/v22-plan/cart-repair-holdout.md) | 23/23 on the final hash and 6/6 separate same-price cart changes. The first sealed seed also passed 23/23 and 6/6 on rerun. |
| Independent [new judge](checks/v22_cart_judge_repair.py) and existing judge | 23/23 and 7/7 |
| Replica event and multi-line variants | 14/14 and 18/18 |

The 11-item search found the exact solution. The exhaustion run stopped
at the 0.9-second limit after 33,380 expansions and preserved unknown
feasibility. At the finish reserve the search expanded zero nodes. The
50,000-node and 64 MiB limits remain in place. The three search checks
peaked at 5,256 additional traced bytes.

## Timing and side effects

The [resource comparison](analysis/v22-plan/cart-resources-Codex.json)
uses [scripted local replies](analysis/v22-plan/cart-resources-Codex.py).
All nine candidate outcomes matched expectations. Moving the first line
from 309 to 321 while keeping the total at 538 permits the order with a
321 limit. Moving one cent further blocks it. A qualifying 320 rival
with sufficient stock blocks the inferior selection. This says nothing
about whether the rival would ultimately be ordered.

| Timeline | Store calls, held → final | Model calls | Prompt bytes | Median ms |
|---|---:|---:|---:|---:|
| Unchanged | 4 → 4 | 2 → 2 | 8,557 → 8,557 | 18.69 → 27.27 |
| Equivalent display and row order change | 4 → 4 | 2 → 2 | 8,557 → 8,557 | 12.60 → 21.65 |
| Transfer to the cap | 5 → 4 | 4 → 3 | 13,552 → 10,214 | 20.57 → 22.38 |
| Transfer one cent over | 5 → 4 | 4 → 3 | 13,552 → 10,214 | 24.94 → 28.31 |

Receipt checks and local review comparisons cost time even when the cart
is unchanged. Where the active cap changed, a valid notice avoided a
second message and its model work. A review before the new cap can still
require an updated prompt. Traced Python allocations peaked at 62,457 bytes
with a largest paired increase of 3,372 bytes. These measurements exclude
fixture setup, process-wide RSS and provider latency.

## Recorded orders and limits of replay

The four [fixed-state purchases](checks/v22_recorded_quotes.py) matched
the full SKU and quantity maps with no model requests. These are two
baskets at two checkpoints each.

| Store | Quote → purchase | Charge in cents | Correct goals |
|---|---|---:|---:|
| A, original | 105 → 106 | 7,644 | 3/6 |
| A, replacement | 165 → 166 | 7,242 | 3/6 |
| B, original | 59 → 60 | 2,365 | 5/6 |
| B, reinserted | 78 → 79 | 2,361 | 5/6 |

[Strict replay](analysis/v22-plan/recorded_replay.py) first matched the
recorded source and world, then stopped at the first changed model request.
The [coverage check](analysis/v22-plan/cart_replay_coverage.py) found all
176 records across the two comparisons. Both comparisons returned status
1 because equality was incomplete. The [per-episode log](analysis/v22-plan/v22-replay-Codex.jsonl)
distinguishes an unexecuted suffix from an observed action difference.
A missing action after a changed request cannot establish a decline or loss.

| Comparison | Identical actions and ending | Stopped on request | Native mismatch | Previously complete orders reproduced |
|---|---:|---:|---:|---:|
| Initial failed v22 | 13/130 | 107 | 10 | 0/39 |
| Immediate paid correction | 21/46 | 17 | 8 | 13/18 |

- The 13 identical older runs account for 14 previously correct goals and
  four correct declines. Of the 39 prior complete orders, 38 stopped on
  a changed request and one failed native reproduction. In 106 of the
  107 stopped cases only the suffix was unavailable. The observed change
  in KE6 s0 was a `ConcludeTask` purchase attempt at step 167 in place of
  a decline. The six lines cost 5,331 cents and met the earlier individual
  caps. The shopper lowered the total to 4,264 at that attempt. The store
  refused, charged nothing and left the episode open. Both the held and
  repaired agents applied the new limit and blocked a repeat. Request 31
  has no recorded reply. The earlier correction also made this attempt.
- The 21 identical immediate runs account for 15 correct goals and both
  correct declines. Thirteen of 17 complete singles replayed exactly,
  including `t-b47de9595e`, `t-58da11237f` and `t-9bcd8e8a37`. Four others
  lost only the remaining replay suffix when the tool summary stopped
  quoting a catalog amount after a price refusal. The prior successful
  charges were 4,028, 662, 982 and 114. The verified 8,259 basket diverged
  on the original source at request 20. These five outcomes remain open.
  All 17 immediate stops have unexecuted suffixes. No completed replay
  showed a different ending.
- Recorded-prefix peak reservations were $0.188850600 and $0.155497880.
  These estimates omit unexecuted suffixes and cannot establish the cost
  or quality of a future run.

## Independent audit and remaining checks

The [independent judge](analysis/v22-plan/cart_judge_repair.py) checks
canonical mutations against displayed receipts, active limits and observed
alternative evidence. The [matrix validator](analysis/v22-plan/cart_repair_matrix.py)
checks pinned archives, candidate identity, ordered jobs, call streams,
terminal records and separate quality flags. It has no launch path.
The [baseline index](analysis/v22-plan/cart-repair-baselines.json) records
the older $46.077265020 settlement as a historical value. Any future
authorization requires a new reconciliation.

Historical verification reproduced 253/468, 182/318 and 33/126 correct
goals on the 130, 78 and 46 reference episodes. It recovered 35 and 25
false freshness holds, kept the unproved B hold at step 58 separate, and
attributed all 11 unsupported review blocks. Unclear stock scope remains
open. These are observations on older builds. No new paid matrix exists.

The [50-check comparison](analysis/v22-plan/cart-repair-legacy-Codex.txt)
against the held source has 43 identical outputs, four changed outputs and
three retired checks. No active check crashed or lost a passing case.
The approval refusal test stops asking after a firm no. The picks test
shows the revised wording for an alternative with incomplete evidence.
The old review suite reserves messages for distinct duties, retains the
one-approval case and improves from 13/25 to 14/25 because a failed
delivery no longer counts as a reply. The remaining difference in
`silent_search` is a trace time. Both runs passed 2/2.

The comparison lists every remaining shortfall, including 11/12 in
`end_path_cases`, 19/20 in `overrule_strict` and 10/11 in `selfcheck_v19`.
`lead_allocation` still prints FAILED with obsolete comparison arms
referencing `twin_pair`. The retired `review_v9_cases`, `step_wordings` and
`twin_pair` checks still raise missing-attribute errors on both sources.
Older tests for a further approval question, a changed price and negated
preferences remain open. The focused v22 results apply to the exercised
contracts and messages.

The v21 comparison stayed at 38/42 with C6, C11, C12 and P1 unmet.
The repository-wide private run stopped at the existing mixed baseline
`test_cart_recovery[agent.py-baseline-1-a]` assertion after 509 passes.
A separate shared replica run passed 31/32. The known
`test_variants_keep_the_verdicts` expectation conflicts with the first
refusal in `checkout_events`. The private suite remains incomplete.

## Reproduction

Run from the private repository root. Set `CHECKOUT` to the archived
five-run directory and `P2` to the original 19-run directory. All paths
below use local data. The [first build](build-log-agent-v22-cart-evidence.md)
documents the earlier checks and archive locations.

```bash
F=forks/fork_2
A=$F/analysis/v22-plan
C=$F/checks
V=$F/dist/agent.py
PIN=$(sha256sum "$V" | cut -d' ' -f1)
cmp "$V" "$F/agent.py"
python3 -I -B "$C/v22_cart_amount_repair.py" "$V"
python3 -I -B "$C/v22_cart_count_views.py" "$V"
python3 -I -B "$C/v22_cart_consent_repair.py" "$V"
python3 -I -B "$C/v22_cart_dispatch_repair.py" "$V"
python3 -I -B "$C/v22_cart_review_repair.py" "$V" --checkout-results "$CHECKOUT"
python3 -I -B "$C/v22_cart_combined_holdout.py" "$V" --seed-sha256 "$PIN" --extras
python3 -I -B "$C/v22_cart_judge_repair.py" -q
python3 -I -B "$A/cart_repair_matrix.py" --historical
python3 -I -B "$C/v22_review_correction.py" "$V" "$P2" --checkout-results "$CHECKOUT"
python3 -I -B "$C/v22_recorded_quotes.py" "$CHECKOUT/KE6-v22-corrected-s1" "$V"
```

For the original 11 review probes, the temporary source loader supplied
the pinned held and working bytes to the unchanged comparison functions.
The new review suite accepts an explicit path directly. The final candidate
seed is now open and should be treated as regression evidence.

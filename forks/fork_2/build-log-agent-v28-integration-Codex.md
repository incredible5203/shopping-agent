# v28 development build with the expanded checkout checks

December 17, 2026 · [Protocol](analysis/v28-integration/protocol-Codex.md) · [Reproduction](analysis/v28-integration/README.md) · [Earlier authority analysis](review-agent-v28-authority-Codex-2026-12-17.md)

**Keep this as a development build.** The two primary local suites produced 24 unauthorized payments after the change, down from 130 on the original v28. These are scripted store paths. They do not measure real charges or the expected competition score. The last freeze is v27.

## Source budget and independence

The [reconstruction](analysis/v28-integration/source-Codex.py) starts from the source and distribution in `1573798d7`. It regenerates the exact expanded experiment, `odank`, including the earlier grouped defaults and request changes. No other research variant is included. All sizes below count UTF-8 bytes.

| Stage | Bytes | Change from its control |
|---|---:|---:|
| Original v28 | 899,974 | — |
| Original after common reductions | 890,681 | −9,293 |
| Expanded experiment | 903,212 | +3,238 from original |
| Expanded experiment after checkout-only reductions | 902,894 | −318 |
| Integrated build | 893,601 | −9,611 from experiment, −6,373 from original |

There are 6,398 bytes available under the strict limit of 899,999. The 664 bytes saved by grouping assignment of defaults were already in the expanded experiment. Counting them as another saving would overstate the available space.

- [Common changes](analysis/v28-integration/base-Codex.py) keep 315 bare exits and 248 simple literal returns beside their guards, up to 76 columns. This saves 8,008 bytes. Reflowing 27 two-line statements saves 459. [Equivalent literals](analysis/v28-integration/base-literals-notes-Codex.md) save 98.
- Shortening the private observation reader to [`_obs`](agent.py#L2001) and two local names in [`value_search`](agent.py#L7763) and [`carry_out`](agent.py#L15280) saves 728. The wire key `observation`, callable parameters and classes are unchanged. The private function name and traceback locations change. No external use of the old helper was found in the fork checks.
- [Checkout changes](analysis/v28-integration/compact-authority-notes-Codex.md) save 37 bytes by splitting clauses once, 40 by sharing two neutral cases and 241 by reusing the reply and question checks. This last change retains failed-delivery, unit, strictness and prior-contact checks.
- The [first reflow](analysis/v28-integration/rejected-Codex.json) changed executable instructions in 20 code objects across 17 methods. Restoring those statement breaks cost 512 bytes. The [independent four-file comparison](analysis/v28-integration/independent-reductions-Codex.json) then matched all 2,085 original code objects after the three scoped names were restored in memory. The [five-file comparison](analysis/v28-integration/independent-Codex.json) also matched the 2,089 code objects of the compact experiment and integrated file. Both checks retain exception tables, type-sensitive constants, closure layouts, argument counts and raw instructions. File and line metadata are excluded.

The [source manifest](analysis/v28-integration/source-Codex.json) records four paths to the same bytes. In particular, replacing just the six experiment regions in the reduced baseline agrees with reapplying the original eight transformations, and reversing the two reductions gives the same answer. The only overlap is the existing observation reader call inside `note_reply`. The [independent checker](analysis/v28-integration/independent-notes-Codex.md) verifies that call and the exact bytes on both sides of every boundary. All 1,243 declarations agree after restoring the private names.

## What changes at checkout

| Owner | Effect and boundary |
|---|---|
| [`_Limits`](agent.py#L1636) | Groups adjacent numeric defaults of the same type. The original setter order is retained. |
| [`Request.request_scope`](agent.py#L3185) | Recognizes additional research-only, cart-only, approval and customer-payment instructions. A recognized inscription or price ceiling cannot on its own remove the current restriction. |
| [`Request.read_budget`](agent.py#L2480) | Stores a recognized conditional checkout ceiling separately from the ordinary spending limit. The supported order grammar requires known single units. |
| [`Request.record_spending`](agent.py#L2584) | Keeps the separate condition for a narrow list of compatible updates. Unrecognized follow-ups can still clear it. |
| [`Interview.note_reply`](agent.py#L8609) | Checks delivery, question and reply before interpreting a condition, postponement, printed text or an immediate refusal. |
| [`Ending.purchase_hold`](agent.py#L13728) | Applies the normal spending checks and then checks a recognized condition against the current payable amount in US cents. Unavailable amounts and failed strict boundaries block payment. |

The two reductions matched their respective controls in the complete [local comparisons](analysis/v28-integration/interactions-Codex.json). The checkout-only pass also matched all [7,193 focused probes and 970 broader cases](analysis/v28-integration/compact-authority-check-Codex.json). Fault controls exposed altered numeric types, arithmetic tolerance, budget order, an omitted neutral clause, ineligible approval, a lost price condition and a lost approval hold.

## Behavioral results against the original v28

| Local test | Correct before | Correct after | Remaining concern |
|---|---:|---:|---|
| Original instructions | 290 / 352 | 336 / 352 | 12 unauthorized checkouts and four resource failures |
| Revised instructions | 148 / 220 | 208 / 220 | 12 unauthorized checkouts |
| Supplement | 36 / 40 | 40 / 40 | Limited coverage |
| Conversation | 55 / 61 | 55 / 61 | Six unresolved |
| Later dialogue | 132 / 200 | 172 / 200 | 28 unresolved |
| Original and revised instructions together | 84 / 120 | 120 / 120 | Limited coverage |
| Additional initial requests | 104 / 212 | 200 / 212 | 12 unresolved |
| Extra roles and cart states | 10 / 20 | 14 / 20 | Six unresolved, including four paths with prohibited edits |
| Price boundaries | 62 / 124 | 124 / 124 | More varied changes remain problematic |
| Scripted full agent runs | 25 / 32 | 32 / 32 | Controlled model replies |
| Agent-selected interview question | 7 / 16 | 9 / 16 | Seven unresolved |

The first eight groups cover 1,225 paths. No previous success changed in these comparisons. The one different customer contact was a correction in `roles/ask/finish`. The original sent a disallowed message and then checked out for zero. The integrated version ended without purchasing. The first comparison stopped at that difference. The new assertion requires the exact recorded before and after calls from the earlier study and rejects any other contact change. The 698 prior probes, 13 fixed comparisons and dispatch behavior matched the working baseline.

Both primary suites retained all correctly purchased units, 224 and 144, and their 68 and 260 contacts. Store steps fell from 912 to 900 and from 806 to 800. The separately authored [112 targeted checks](analysis/v28-integration/independent-Codex.json) retain 40 intended purchases and remove all 48 unwanted ones in that set. [Broader endpoint checks](analysis/v28-integration/endpoints-Codex.json) improved from 520 to 872 correct out of 970 with no prior wins lost. The 98 remaining misses include 40 of 80 price-revision paths. These suites overlap and must not be added together.

## Regressions and historical records

The [reduced baseline](analysis/v28-integration/lean-gates-Codex.json) and [combined candidate](analysis/v28-integration/combined-gates-Codex.json) passed all 49 current checks, 67 duty cases, 56 hold cases, 21 page cases, nine resource scenarios and the retry and dispatch checks. The 672 recovery cases preserved all 156 orders and every call trace. Five historical suites still have their original failures. The same test names and counts are recorded in both reports and excluded from the current pass count. The comparison against 353 public agents found no matching nonpublic functions or prompt paragraphs in the team corpus.

The [paired trials](analysis/v28-integration/paired-Codex.json) matched all 792 comparisons on 36 seeds. The older five corrections relative to v27 remain intact. [Historical replay](analysis/v28-integration/replay-Codex.json) checked 296 archived runs across v24 through v27. All five files matched the frozen control. The 288 complete replays retained 201 wins, including 68 requiring multiple attempts, and 336 credited positions. Eight original failures stopped at the same prefixes as before, six from v24 and two from v25. Their unseen continuations remain unknown. No responses were reused past divergence.

The [pre-installation audit](analysis/v28-integration/staged-Codex.json) checked that both tracked copies still matched the original build before replacing them. The [ordinary build](analysis/v28-integration/build-Codex.json) and [installed audit](analysis/v28-integration/audit-Codex.json) identify the tested bytes as `47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08`. The distribution is byte-identical to the source. No submission, freeze or paid evaluation was performed.

## Runtime and outstanding risks

The [default-setting comparison](analysis/v28-integration/runtime-Codex.json) matched 180 fields, 100,172 ordered writes across 316 initializations and resets, and 720 interrupted writes. Swapping two defaults was detected in all 316 cases. The [internal call counts](analysis/v28-integration/routes-Codex.json) matched within each reduction pair. In the unchanged batch all five sources made 25,282 internal Python calls.

A batch of 12 preserved episodes used a median of 42.90 ms of process CPU in the baseline and 43.86 ms in the integrated build. On the changed initial and dialogue batches the medians rose from 37.71 to 50.80 ms and from 45.89 to 71.87 ms. The uncompressed experiment measured 51.09 and 70.11 ms. The expanded behavior led to 12 and six additional `finish` calls after the direct purchase attempts. Both batches made 24 internal `purchase_hold` checks instead of 12. Actual store steps fell or stayed level. These machine-dependent measurements do not establish end-to-end latency on a live provider.

The [residual scripts](analysis/v28-authority/audit-Codex.json) include preferences, ambiguous assent, a later denial after an apparent restart, and property answers following a hold, cancellation or cart-only instruction. A price veto can prevent payment after the cart has already been edited. The revision payment oracle alone cannot certify permission to edit. Future work must check edits and checkouts separately, preserve valid waivers and keep a price condition through unrelated replies. Automatic release remains blocked.

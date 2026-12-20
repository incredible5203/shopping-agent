# fork_4 v58 implementation and freeze evidence

December 20, 2026 · [Confirmed plan](../../update-plan-agent-v58-2026-12-20.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First comparison](out/gate.json)

[Source](../../agent.py) at `cec533d84affcd1fdb8a3b6cf1dba9c8283cac9a` implements F from `916b5f208dc093858d6399ed213b66940de7a351` against [v57](../../agent_v57.py) at `8e12af8429459ea9ae4093fd60c491d9eea31eaa`. The source and distribution match the selected candidate, 899,804 bytes, SHA-256 `b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad`. The strict limit leaves 195 usable bytes.

## Exact change and rollback

[Runtime.act](../../agent.py#L2297) reuses the sale predicate and, for a sale, the retry step within the existing receipt block. Both changes preserve the order of the receipt checks and the later evidence writer. The two reductions save 274 bytes together. The fee condition adds 186 bytes, yielding a net reduction of 88 bytes from v57.

[Delivery](../../agent.py#L2226) checks the fresh, unfinished, four-field reply, integer step, call and row counts, edit–question–purchase order, current consent, single-sale evidence and basket denomination. Recording a payment, permanent stock loss and required exit still take precedence. [CartGate.payment_warning](../../agent.py#L10497) sets `hold_exit` when only Boolean `ok=false` and a string `notice` are present and the entire notice matches `Any further operation costs 0.01 NOK.` or its supported numeric and currency forms. Amounts are positive ASCII integers or decimals with one or two fractional digits. The three uppercase letters are a syntax check. The fee can be denominated differently from the order. The [next action](../../agent.py#L2169) stops. A hold provides no proof of payment, refund, refusal or completion.

The step-number alternatives remain excluded. [28 sequence probes](out/sequence28-source.json) reproduce v57, including the attempts the alternatives lost. [162 ordinal cases](out/ordinal-source.json) still contain 45 incorrect-step requests. To isolate the fee change, restore the B variant from the plan in a disposable copy. The operational fallback remains the exact v57 archive. No version file should be overwritten.

## Payment and completion

All counts below are local simulations. Rows overlap. The previously accepted fourth payment is the reason for every lost mock completion in this table. The first three requests, replies and messages match the control in every changed case. No changed case adds a model call or sends an exit.

| Comparison | Cases | Repeated payments, v57 → v58 | Completions, v57 → v58 | Exits in both |
| --- | ---: | ---: | ---: | ---: |
| [Seller responses](out/seller-source.json) | 420 | 306 → 302 | 352 → 348 | 46 |
| [Pinned public session handler with simulated sellers](out/registry-source.json) | 48 | 40 → 32 | 46 → 38 | 6 |
| [Isolated and interleaved stores](out/interleave-source.json) | 72 | 48 → 40 | 64 → 56 | 8 |
| [New supported role sets](out/supported58-source.json) | 504 | 428 → 412 | 480 → 464 | 28 |
| [New unfamiliar role sets](out/fee58-source.json) | 504 | 432 → 432 | 480 → 480 | 24 |

The session test loads the checked-in public handler at `6b63d706dbac84f74a270eea485ab93b7ec85afc` with a simulated backend. No live session or persistent billing was involved. [Payment replies](out/payment-source.json), [warnings](out/warnings-source.json), [limits](out/limits-source.json), [mixed reply shapes](out/independent57-source.json) and [shared terminal roles](out/dual-source.json) all match v57. The 32 blocked attempts in the limit suite and zero unsafe orders in the 36 shared-role cases are preserved.

## Independent cases and limits

- Two previously unused stores sell chisels and lamps for NOK and HKD. Each naming scheme crosses two step budgets, six reply forms and 21 responses in alternating store order. All 16 changes on supported names are positive fees in the fully flagged form. The other 488 rows match v57. No change was observed for plain, mixed, replayed or extended replies, missing or conflicting fields, waived, zero or signed fees, cancellation, lost acknowledgments or ordinary payment.
- All 504 unfamiliar-name cases match v57, including the 16 remaining positive-fee retries under the same fully flagged conditions. [20 single-role controls](out/roles58-source.json) replace one name at a time. Changing just the cart, question, purchase or exit name outside [simple_tools](../../agent.py#L10442) preserves delivery step 3 but prevents [simple_sale](../../agent.py#L10412) from establishing the order. The fee branch is then unreachable. Previous blind spots also include approval expiry and the instruction to exit in the fully flagged fixtures. The agent still retries in those cases. A wider rule would need separate evidence for safe closure and renewed authority.
- [36 basket trials](out/market58-source.json) test spools, pairs of hooks and cloth by length, one to three categories, linked attributes, a repeated SKU, unchanged or replaced seller, and approval or cancellation. Accepted grouped reads take one fewer call than single reads. Rejected groups take one extra call through the 422 fallback. All three modes preserve observations, field state, lines, totals and outcomes. Each file retains 18 approved orders, 18 cancellations with no purchase and one question per trial. [Earlier baskets](out/baskets-source.json), [other units](out/bundle-source.json), [interrupted operations](out/reserve-source.json) and [paired receipts](out/twins-source.json) are unchanged. Repeated coherent false receipts remain a limitation.

## Regression and resource controls

The [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each ran 191 jobs covering 18,328 observations in 146 families, 34 inherited comparisons and 11 controls. All behavioral digests matched F. The [68 planning comparisons](out/panels-source.json) were regenerated on each file. The [570 additional cases](out/fresh-source.json) retain the v57 outcomes. [Challenge traces](out/repeat-checks.json) repeated six times per path, [one earlier variance](out/isolated-request.json) in 50 isolated trials per input, [offers](out/repeat-offers.json) and [grouped reads](out/repeat-group-3.json) remained stable.

[Integrated observation](out/integrated-source.json) reproduces all 703 v57 outcomes and action histories. The 540 single cases across 18 worlds retain 331 correct orders, 88 justified refusals, 115 missed purchases and six unfinished episodes. The other 163 grouped cases retain 48 correct orders, 109 misses and six unfinished episodes. [Direct hydration](out/history-source.json) preserves 578 traces, including its distinct 329 correct single orders. [Mixed task order](../v58-plan/out/coverage.json) covers 816 overlapping combinations of retained histories. [Archived requests](out/receipts-source.json) reproduce 65 of 74 episodes exactly and 1,146 of 1,254 requests. Reuse stops at divergence. The nine incomplete matches cannot establish later model behavior.

[Two passes per physical file](out/timing.json) show elapsed median deltas from −2.6858 to +2.9808 ms and CPU deltas from −0.1376 to +0.0494 ms against v57. The separate limit check ranges from −6.9924 to +4.1236 ms. Results stay within the 20 ms review threshold and retain their output digests. Two further comparisons of eight fixtures in rotating order, with 12 paired passes [first](out/clock-busy.json) and [again](out/clock-repeat.json), yield median CPU differences between −0.141 and +0.280 ms. These timings do not establish a production speed gain.

## Local comparison and release status

The shared comparison passed against 486 peers. The highest unpublished scores were 0.397895 for structure and 0.741399 for prompts. The public Hero reference is recorded separately in the [comparison report](out/gate.json). Two other distributions changed during verification. The [before and after comparison](out/peer-change.json) checks both v57 and v58 against the old and new copies of each. All four combinations per line remain below the local ceiling. Full reproduction of that comparison requires the two recorded peer hashes, either in the working files or in the archives. The freeze reruns the shared builder, which rechecks changed peer files.

**Keep release on hold.** The server's similarity decision remains unknown. This build has no paid evaluation, qualification, registration, submission or live score.

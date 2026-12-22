# fork_4 v94 · Seller and pack evidence on an incomplete cart

December 22, 2026 · [Decision](../../update-plan-agent-v94-2026-12-22.md) · [Manifest](out/verified.json) · [Build and read-only verification](replay.md) · [Physical checks](properties.md) · [Decision replay](decision.md) · [New tests](challenge.md)

This is a local freeze. No paid inference, qualification, submission or release took place. All visits use synthetic inference or the archived offline harness. These frequencies give no estimate of a live score or monetary cost.

| Stage | Identity |
| --- | --- |
| [Archived v93](../../agent_v93.py) | `98637ee609ec88fbeaef7ceccfa4e6a72e22f715` · 899,917 bytes · `f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d` |
| [Selection](../v94-plan/out/verified.json) | `3a54534b555997b128dc1e0c3fff9588b5412d46` · SP |
| [Source](../../agent.py) | `6914ec8d568617b4c0b8932cd48e4a01ea272c8d` · 899,923 bytes · `22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da` |
| [Distribution](../../dist/agent.py) | Same bytes and independent checks. 76 usable bytes below the strict ceiling. |

## What changed

[Four lines](out/line-map.csv) changed in one of 1,242 class methods. At the [first eligible write](../../agent.py#L10404), a seller or pack restriction that matches the listing enters `fs` even if the cart omits that value. A nonempty string or positive integer of the correct type can contribute a contradiction to `bad`. A single contradiction holds all recognized terms on that SKU. A later receipt must independently prove all the terms together. The original checks on eligibility, unit, freshness, buyer approval, amount, order quantity and final action are intact. No prompt, discovery rule or payment logic changed.

The [paired inventory](out/paired.json) reproduces 20,741 bindings, 1,441 functions, 696 fields, 5,331 field accesses and 5,854 dispatch sites. No field or method dependency changed. Moving the first seller trim to the same statement as the comparison merges two same-line `x.strip` entries in [receivers](out/receivers.csv), leaving 6,094 distinct records. Both calls remain in the syntax. [Dynamic observations](out/observed.csv) and [call sites](out/observed_calls.csv) cover 72 bounded visits. They do not establish all possible dynamic targets.

## Reproductions

Every physical path was tested separately. The [selection record](out/selection.json) compares 11 deterministic files against the pinned plan and 12 focused groups against the [full historical properties](out/properties.json). The [prior fixture differences](../v94-plan/out/legacy-changes.csv) reproduce exactly. Of 2,140 earlier tasks, 32 withhold a conflicting order and 32 retain the same observable action with a stronger stored condition. In the 1,136 panel, 48 suppress an order and 72 change only the stored requirements. The [264 state paths](../v94-plan/out/protect.json) change precisely eight cases. The additional 160 state paths, 88 currency probes and 128 shelf comparisons remain reproducible.

| Panel | Incorrect requests | Allowed requests | Proved repairs | Unfinished | Inference calls | Contacts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [1,136](../v94-plan/out/full.json) | 96 → 48 | 232 → 232 | 56 → 56 | 16 → 16 | 10,168 → 10,360 | 448 → 400 |
| [720](../v94-plan/out/independent.json) | 48 → 24 | 192 → 192 | 72 → 72 | 24 → 24 | 6,528 → 6,624 | 336 → 312 |
| [624](../v94-plan/out/new.json) | 96 → 48 | 144 → 144 | 24 → 24 | 0 → 0 | 5,992 → 6,184 | 288 → 240 |
| [800](../v94-plan/out/novel.json) | 424 → 64 | 80 → 80 | 32 → 64 | 0 → 0 | 5,586 → 7,330 | 744 → 336 |
| [416 additional visits](out/fresh-cases.csv) | 232 → 32 | 64 → 64 | 0 → 16 | 8 → 8 | 3,160 → 3,968 | 344 → 144 |

These panels overlap in mechanism. Keep the denominators separate. A request is counted on transmission. A stopped purchase is not automatically a justified decline. The 800 cases still include 128 transmissions with insufficient evidence to grade. The 624 have 24 separately disputed sends after embedded cart observations.

## New checks on the exact bytes

[Source](out/fresh-source.json) and [distribution](out/fresh-distribution.json) agree on the entire record. The control runs shop by shop. The source shuffles cases and the distribution reverses them. Four currencies, direct edits, search followed by inspection, renamed tools, mixed shelves, a changed variant, withdrawn conditions, a German veto, partial or stale corrections and changing charges exercise the same paths. At 25 points per file we also reversed the first two inference arrivals. Ordered requests and downstream decisions agree. Divergent requests always generate new answers.

* A 31 NOK filter mesh must come from Sky-Line in a two-pack. An unchanged-price write from Bayside omits pack size. v93 asks permission for the total, then checks out. v94 holds both conditions and exits. With a matching current inspection, v94 reads, asks and completes the purchase. With an increased total alone the hold persists.
* [Breakdowns](out/fresh-summary.csv) retain 16 cases where required approval cannot be obtained without violating a no-contact instruction. All eight unfinished visits have no exit and an already evident contradiction. The 32 uncertain sends stay separate. Of 32 remaining graded conflicts, 16 use “box of” and 16 carry an empty cart through discovery. A box is not universally interchangeable with a pack. The unit test assumes that equivalence in the simulated store.
* Of the extra 808 calls, 88 records add four each, 96 add five each and eight save three each. They represent repeated proposals or another inspection. Calls and transmitted actions have different costs. No new contact, unsupported purchase or unfinished task was introduced in these cases.
* The [240 additional state paths](out/edge-source.json) match the [second file](out/edge-distribution.json). Exactly 120 change. They include incomplete corrections, split observations, refusal, replay, invalid type, currency and fee checks. Renamed or colliding roles, prior payment or contact, two requested products, two units, repeated SKU and stale inputs retain the original behavior. A removed line does not erase the stored hold. These are parser observations.

## Independent checks

A worker received a termination signal after 34 groups on each side. The restart checked both pins, reused the 68 completed markers in the dedicated scratch directories and rechecked the complete file set. The first distribution attribution run also caught [one natural inversion](out/natural-arrival.json) in case `3/both/ordinary`. Only the two initial response hashes swapped. The other requests, charge, customer text, tool arguments, calls and close state agree. The table check rejected the sequence difference. Repeating the attribution group in both files with serialized initial issue reproduced the exact historical order. The independent visit tests above explicitly exercise the other order.

The original build comparison failed when two instances of the shared builder wrote to its single distribution path at the same time. It read zero bytes. That result is excluded. The replacement commands serialize the two writes. The interrupted archive stage checked its own peer and buffer digests before reuse. It consumed 538 prior fingerprints and recomputed any missing peers through the builder. The build comparison computed its own pool from scratch. Source and distribution were also compared directly and through all physical tests.

The [source records](out/jobs-source.json) and [distribution records](out/jobs-distribution.json) each cover 191 jobs including 146 counted groups with 18,328 rows. The [integrated history](out/integrated-source.json) preserves 331 correct orders, 88 justified refusals, 115 misses and six unfinished among 540 individual visits. The grouped 163 have 48 correct orders, 109 misses and six unfinished. No action, argument, step or contact discrepancy was recorded. The [alternative history](out/history-source.json) stays separate.

[Source originality](out/origin-source.json), [distribution originality](out/origin-distribution.json) and the [build gate](out/gate.json) passed. The two final comparisons agree byte for byte across 539 peers. Each static scan covers 228 entries and 212 distinct hashes. The archive requires an independently computed gate and a committed distribution. All predicate medians in [source](out/predicate-source.json) and [distribution](out/predicate-distribution.json) remain below the 20 ms increase limit. These measurements exclude real inference latency. Any lost valid checkout, newly unsupported action, lost correction, weakened obligation or unexplained resource increase blocks promotion. The rollback is frozen v93.

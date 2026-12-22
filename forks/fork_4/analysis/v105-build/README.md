# fork_4 v105 local build

22 December 2026 · [Plan](../../update-plan-agent-v105-2026-12-22.md) · [Recipe](replay.md) · [84 file digests](out/verified.json) · [General visits](out/panels.csv) · [Matched actions](out/focused.csv)

**Local archive only. Release remains on hold.** All merchant, model and user interactions were simulated. No live purchase, paid evaluation, credentials or submission. Each fixture grades a specific decision. A permitted transmission is not proof of settlement.

## Identity and sequencing

The [v104 archive](../../agent_v104.py) at `d851645967e59455b23665c4f96cf72106f21ef2` has 898,917 bytes and SHA-256 `d9e44c26fc3177e68978e7a757744213965d0408bc2d4807cded4e5c330b0760`. The plan was committed as `a804452607c6614e8b33937db32aec643c141510`. Separate indentation work at `d59ab1cd97323815fdc792cd54fdb4f0d50ba23e` reclaimed 10,162 bytes in the search through follow-up classes. AST, bytecode, constants, line mapping and exception tables match across [2,376 code objects](out/spacing.csv.xz). The 11,220 prior chronological observations and all [3,512 visits](out/spacing-panels.csv) matched before behavior changes.

The [source](../../agent_v105.py) at `06088ab461495b8ffec277efc31717236391e0e6` matches the distribution at 896,873 bytes and SHA-256 `fce49df6719f70b0e5af2e30331d1111181de45d712dae4f31a6ee48d1e9f8db`. This leaves 3,126 usable bytes under the strict ceiling. Originality checks passed for [spacing](out/origin-spacing.json), [trial](out/origin-trial.json), [source](out/origin-source.json) and [distribution](out/origin-distribution.json). The [first comparison](out/gate.json) and [fresh independent comparison](../../dist/gate-v105.json) are byte-identical with 549 comparisons each. The shared builder excludes one of the [550 prepared paths](out/first-inputs.json) by its existing public selection rule. To conserve disk, the first pass used lossless compressed peer features checked against path and payload digests. The preload process exited at its input prompt and was never counted as a gate. The second pass computed its own features without that storage. The reports prove local checks only.

## Changes and rollback boundaries

* B extends [read_request](../../agent_v105.py#L2786) after the earlier matches fail. A single quantified product with punctuation can still supply one instruction from the original text to the existing stop, cart-only or confirmation checks. Revert that matcher independently.
* K validates typed quantities and projects sets, removals, deltas and batches in [edit_plan](../../agent_v105.py#L10388) before [act](../../agent_v105.py#L2057). Preserve positions, owners, options, declared bounds, stock, reductions and existing unrelated lines. An early trial still allowed 18 cases involving another item's removal, a cover and an unrelated extra line. The final targeted rules cover those examples. They do not establish ownership for arbitrary labels, ambiguous optional schemas or complex kits.
* J checks an additional single field in attributes or specifications in [invalid_line](../../agent_v105.py#L10786), subject to parent scope. It shares the check between proposed increases and final eligibility. Missing proof and multiple fields still need separate treatment. Revert the extra source paths independently.
* R couples [attempt capture](../../agent_v105.py#L2080), [disputed responses and read verification](../../agent_v105.py#L10472), [basket publication](../../agent_v105.py#L10508), [turns](../../agent_v105.py#L12948) and [finish](../../agent_v105.py#L12399). A disputed change clears authorization, holds the next change and payment and can use one distinct fresh cart read with enough reserve. Validate the observed revision, quantities, original offers, price, currency and option scope before clearing the hold. A preliminary design published lines before checking amounts. The final version stages those values together. Roll back the entire pending-state path together. Retain the submission hold if a safety regression appears.

## Matched outcomes

| Fixture | v104 → v105 wrong sends or changes | Correct positive actions retained | Limits |
| --- | ---: | ---: | --- |
| [216 entries](out/journeys.csv.xz) | 84 → 52 orders, 54 → 22 edits | 72 orders, 126 edits | 204 graded per action. Twelve ungraded per action. |
| [150 edit projections](out/projections.csv.xz) and [48 schemas](out/schema.csv) | 84 → 0 and 15 → 0 | 24 and 27 | 30 and six ungraded respectively. |
| [300 transfer operations](out/transfer.csv.xz) | 66 → 12 | 156 | Missing facts remain. |
| [84 receipt histories](out/physical-receipts.csv.xz) | 36 → 12 | 24 | Calls fell from 429 to 270. Currency changes and new prices remain. |
| [45 later decisions](out/late.csv) and [42 fresh reads](out/repair.csv) | 12 → 6 and 15 → 0 | 15 and 12 | Three ungraded nonboolean outcomes now held. |
| [45 subsequent operations](out/follow.csv) | 6 → 0 | No positives graded | Nine graded. Six fewer ungraded sends. |
| [96 budget visits](out/limits.csv.xz) | 36 → 0 | 36 | Three orderings of 32 cases. Twelve valid goals still missed. Calls fell from 360 to 264. |

The [keyed comparison](out/ledger.csv.xz) preserves every recorded field on 3,128 main and 384 additional visits. Both versions have 1,414 supported sends, zero labeled unsupported sends, 370 ungraded sends, 1,728 holds, 5,132 edits, 23,826 simulated requests, no messages and 3,512 closures. These panels do not exercise all of the errors above. They cannot establish improvement on an unseen shop.

The [separate entry set](out/distribution-entry.csv) corrected six cross-product and six nested cases. Twelve fee and price paths ended with fewer calls. The [procedure](out/distribution-procedure.csv), [title variations](out/distribution-novel.csv.xz) and [additional histories](out/fresh.csv) passed the prior checks. On [90 new cases per version](out/distribution-holdout.csv) the v104 control missed 41 and v105 missed zero. Source and distribution match in each comparison. The [general controls](out/outcomes.json) preserve wire actions including the three specifically permitted retries in 36 histories and zero unconfirmed retries in 176 envelopes. [Detailed differences](out/controls.json) include 60 internally withheld inconsistent carts and three shorter fee histories. Overlapping suites must stay separate.

## Dependencies and resources

The [inventory](out/structure.json) covers 17,012 lines, 80 classes, 50 overrides, 1,446 function definitions, 2,395 scopes, 32,534 symbols and 113,341 sites. The [11 affected functions](out/edits.csv) include three additions. [Direct reconciliation](out/delta.json) records 20 added scopes and one removed, 239 new symbols, 11 removed and 95 with changed operations. Inspect [scopes](out/direct-scopes.csv.xz), [symbols](out/direct-symbols.csv.xz), [sites](out/direct-sites.csv.xz), [ownership](out/ownership.csv.xz), [accesses](out/access.csv.xz), [dispatch](out/dispatch.csv) and [execution](out/execution.json) together. Combined profiling observed 620 definitions. The remaining 826 have no coverage in that measurement. Static reachability, particularly the 10,538 unresolved call expressions, cannot certify all runtime dispatch.

The paired [source](out/time-source.json) and [distribution](out/time-distribution.json) checks passed six workloads across three rounds per side with the same results. Pooled median overhead was positive in every workload, at most 4.05% or 2.744 ms across the two maxima. Both are within the pre-existing 10% and 6 ms wide-case limits. Machine contention and the absence of provider latency limit extrapolation. Neither the resource result nor the successful general controls release the known safety holds.

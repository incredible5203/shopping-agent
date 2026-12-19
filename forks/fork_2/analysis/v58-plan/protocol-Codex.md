# How to decide the next fork_2 change

December 19, 2026 in Berlin. Prepared during v57 verification. Use the checked-in v57 after freezing it. Keep every changed program under a temporary directory. Reproduce the baseline independently of the trial results.

## Coverage before diagnosis

| Dimension | Cases to compare | Stop condition |
|---|---|---|
| World and order | A single shelf, several unrelated categories, repeated products, one to three required lines, kits and units. Vary order, reuse identifiers in different shops and compare isolated, grouped and interleaved calls. | An earlier store changes a later decision, or the choice of a store profile grants a payment. |
| Buyer language | Full purchase instructions, a request to prepare a cart, approval required and absent, conditional payment, stronger limits, shipment only, contradictory instructions, merchant text, quotation and a later withdrawal. | A price term becomes an authorization, a quoted example binds an order, a waiver ceases to work or an otherwise valid receipt disappears. |
| Evidence and money | Current line quantities, total versus unit limits, exact currency and strictness, fees, tax, one cent above and below, replacement and cancellation, late changes. | A new charge over a ceiling, a duplicated edit, any amount or item mismatch, approval on an outdated bill or a lost valid correction. |
| Dialogue | Preference before approval, preference with approval, explicit restart, veto or permission after approval, seller and failed replies. | A mere preference authorizes a purchase, an unrelated reply drops a limit, or a stale rule defeats a valid new instruction. |
| Execution | Full entry point and prepared stages. Empty and full baskets, observed and partial views, changed roles, notice and approval, a short finish and ordinary direct checkout. | More calls on protected paths, missed compulsory contact, inconsistent final response, new charge or new unauthorized write. |
| Other functions | Product changes and review timing, exclusions, search and selection, customer interviews, stock recovery, quoted totals, prior agreement and ending contracts. | A new incorrect result, unexplained trace change, changed external dependency or regression in any individual format. |

## Causal comparisons

Start with the cases where limits disappeared. Inspect the first state after reading the request, after each answer and on the final bill. Distinguish an initial omission from a later loss, an incorrect price calculation, a lost permission and a refusal that masked the defect. Compare matching approvals on equal and excessive bills. Inspect a successful case after an explicit withdrawal before retaining a prior condition. Keep a negative control that indiscriminately retains an old condition.

Test the shared scope reader independently from numeric extraction and from retention after a reply. Include combinations on the same stores. A change to the shared reader also reaches cart and cancellation handling. Check this separately against a change confined to extracting a ceiling. Preserve the existing checkout and duty checks. Use an alternative that is local if a shared change reaches unrelated orders.

Protect the v57 opening restrictions, the independent instrument store, the previous six store sets and earlier authority trials. Recheck the historical matrix and recorded requests. Do not extrapolate model accuracy from a scripted proposal or reuse the rest of a transcript after a request changes. Count errors independently, list gains and lost successes, and keep unmeasured scenarios visible.

## Selection

Select the smallest independently reversible intervention supported by actual receipts, calls and refusals. An unsafe new action or a lost success disqualifies a proposal even when totals improve. Require the exact source identity, a size below 900,000 bytes, static and originality checks, and preservation of earlier wins before implementation. Keep the candidate separate from the installed version. No paid run or submission is part of this study.

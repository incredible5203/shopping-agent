# Train v120 implementation and independent checks

22 December 2026 in Berlin · [Decision](update-plan-agent-v120-Codex-2026-12-22.md) · [Reproduction](analysis/v120-build/README-Codex.md) · [Validation](analysis/v120-build/validation-Codex.json)

The working and distribution files match the selected experiment from `007799d677791a027191fdbdccd54939975ee4ac`. Their 899,963 bytes have SHA-256 `57e5c6d0354ed438d08cae918ada77371659de0f7db085c4046db38aaf62d0de`. There are 36 usable bytes below the strict size limit.

## Changes

* `Interview.note_reply` keeps a prior price ceiling through supported reports, denials, arrival questions and grants. A supported conditional answer retains the tighter term, including strict equality. The tested signals for explicit waiver and replacement still work. A buyer asking to keep an order does not grant permission to charge. The rejected price-only variant created 16 new payments on 96 tests.
* A copy declaration restores the previous hold, edit pause and ceiling. An existing tag interval has precedence. This prevents a second counter from consuming the next live instruction. Reply delivery, speaker, process and order event checks remain significant.
* `_movement` normalizes only the reversed pair of remove and add values. `cart_calls`, `adding_calls`, `whole_removal`, `cart_moves` and `note_cart` use the same direction. Original case and seller schemas are retained. The change does not establish support for arbitrary operations or replacement semantics.

## Replayed results

| Offline test | v119 | v120 |
|---|---:|---:|
| Mixed seller visits | 3,632/3,880 | 3,704/3,880 |
| Unauthorized charge, unauthorized edit, missed purchase | 80, 40, 128 | 80, 40, 64 |
| Prior or subsequent edit | 436/488 | 460/488 |
| Later interruption | 88/112 | 96/112 |
| Price and permission | 144/192 | 192/192 |
| Negated cancellation | 68/96 | 96/96 |
| Additional wordings and adverse cases | 108/240 and 140/288 | 240/240 and 232/288 |
| Filters and appliances | 308/464 and 176/384 | 316/464 and 200/384 |
| Cart direction and refusal | 32/64 | 64/64 |
| Explicit consent and property/consent through entry | 128/128 and 52/104 | unchanged |
| Revision and quantity outcomes | 3,040/3,080 and 4,328/4,576 | unchanged |

The mixed comparison recovers 64 purchases and eight preparations with no lost successes or new errors. Steps rise from 23,440 to 23,500. Each of the 60 added actions is a confirmed edit in one of 40 recovered visits. Contacts, simulated inference and costs do not rise. The 39,554 historical seller outcomes and actions are unchanged. In 80 histories a veto reason changes on 168 withheld attempts, none dispatched. The 10,704-case chronology still has 24 unfinished visits. These panels overlap. Some were used to develop the changes. They cannot establish a live score or cost.

The [common report](analysis/v120-build/development-Codex.json) passes with 178 comparisons. The [independent record](analysis/v120-build/history-Codex.json) includes 196 comparisons with zero worst private overlap, 49/49 current checks, 67 duties, 56 holds, 21 page and nine resource cases. Inherited historical suites still report 3/4, 1/4, 5/7, 15/25 and 38/42. The last exits with status one. The historical comparison requires the archived baseline results and does not treat the five partial scores as complete passes.

All 23 regenerated reports and their recorded observations match the selected design. The rebuilt graph covers 38 classes, 1,291 function definitions, 2,146 compiled scopes, 619 fields and 47,080 loads. Of 20,063 named records, 20,007 match, 42 change and 14 are added. Ten of 323 tracked Loom fields are unseen in the access sample. A fixed-seed comparison localizes variable lookup counts to short-circuit evaluation in `Interview.adopt_labels`. Every replayed seller outcome is preserved. These checks support an evaluation freeze. The remaining improper actions preclude a release recommendation.

# Train v121 implementation and independent checks

22 December 2026 in Berlin · [Original decision](update-plan-agent-v121-Codex-2026-12-22.md) · [Verification](analysis/v121-build/README-Codex.md) · [Validation record](analysis/v121-build/validation-Codex.json)

The frozen v120 input is 899,963 bytes. The [generator](analysis/v121-build/implement-Codex.py) reproduced the decision at `39013e787523e87b8dce0fde2667c110fd09b448`. An additional seller test exposed an approval lifetime error. The amended source and distribution are 899,975 bytes, SHA-256 `091ab1a6429f1547193fc89ce71410ae1324acb3e44bee43b8fde90cef96a4fd`. Another 24 bytes fit below the strict ceiling.

## Buyer decisions

* `Interview.note_reply` delegates ordinary responses to `apply_instruction`. The 19 explicit inputs include the message, speaker and delivery evidence, the old pause and price term, matching helpers and the original request. The method returns `ship, ins, got, yc`. The caller retains the conditional `plain` binding, scheduled duties, failure handling and final bookkeeping. The extraction reverses to the original bytes and syntax tree before changing behavior.
* The supported third-party reports, quoted tag intervals, priced waits, hesitation and acknowledgments preserve the previous restriction. A positive tag count owns the interval. An inactive sentinel cannot conceal a second copy counter. A subsequent real stop can still cancel the order.
* A recognized whole-order stop records the cancellation and pauses edits. Explicit preparation after that stop can reopen preparation. `restart` binds the preceding message, cart write step and price limit. A qualified fresh buyer instruction can set `renewed` for this contact only. An intervening seller, delivery failure, different cart, active formal process or product requirement cannot supply that instruction. `CartGate.refusal_stands` tests this narrow exception without erasing the original cancellation.

## Independent falsification and amendment

The [Workshop experiment](analysis/v121-build/transition-Codex.py) tests 12 changes under two detail levels, two exit routes, shared or distinct ending tools and absolute or incremental quantities. It checks approvals against the actual receipt and the 344-cent ceiling. For this test a replacement after renewed approval needs fresh consent even when the broad item description and price still match. This conservative assumption matters when interpreting the eight failures.

| Program | Correct / 192 | Valid payments | Unapproved replacements |
|---|---:|---:|---:|
| v120 | 176 | 0 | 0 |
| Original v121 proposal | 184 | 16 | 8 |
| Three repeated patterns shared | 184 | 16 | 8 |
| Added stock check at checkout | 184 | 16 | 8 |
| Invalidate renewal on accepted removal | 192 | 16 | 0 |

When the approved lamp became unavailable, the seller ultimately charged for a different lamp. Checking the availability of the replacement succeeded. The original approval had survived removal of the earlier line. In [CartLines.note_cart](agent.py#L11136), the new check compares the old and accepted target keys before assigning `cart_lines`. Removing a line ends the current renewal. A refusal or uncertain response exits earlier. This does not resolve partial reductions, same-ID changes or all out-of-band edits. The [three shared literals](analysis/v121-build/stock-Codex.py) saved 127 bytes and inlined back to the same syntax tree. The new check used 106 bytes. [Records](analysis/v121-build/transition-Codex.json) retain the rejected alternatives.

## Rechecks on the amended bytes

* Across eleven interleaved local groups, the same 3,880 visits improved from 3,704 to 3,880 correct. The 176 recoveries include 72 payment-only, 32 edit-only, eight combined and 64 missed-purchase cases. No prior success was lost. The change did not increase contacts, model requests, individual steps or reads. Isolated groups and the reversed order agreed. The 248 traced visits include all 176 former failures and 72 successful peers.
* Of 20,063 earlier scoped bindings, 19,775 retained their operations, 165 moved, 53 now span scopes and 70 changed. The new [inventory](analysis/v121-build/graph-Codex.json) contains 20,128 bindings, 58,480 sites, 38 classes, 1,292 functions, 621 fields and 272 fields with multiple writers. The [crosswalk](analysis/v121-build/map-Codex.json) accounts for new names as well. The 47 conditional-load records need path evidence. The 1,222 observed visits exercised 315 fields. The two fixed hash seeds differ in short-circuit lookups in `Interview.adopt_labels` with identical expected observations.
* The shared builder passed 179 comparisons at build time. The separate comparison used 354 public sources and 197 team entries, with zero unexplained overlap. The independent panel passed 49 current checks, 67 duties, 56 holds, 21 page comparisons and nine resource scenarios. The historical diagnostics in [history](analysis/v121-build/history-Codex.json) still show failures. Rechecking the actual candidate includes all 28 planned reports, with new source-specific mappings and traces.
* The mixed panel is a local regression set. The separate 432-case challenge still has four improper payments and 68 misses. The 384-case restart and product panel still contains 168 improper edits. Neither the simulator nor the originality checks establish race performance or backend acceptance.

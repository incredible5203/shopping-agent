# fork_2 v66 implementation log

December 19, 2026 in Berlin · [Original decision](update-plan-agent-v66-Codex-2026-12-19.md) · [Independent results](analysis/v66-build/README.md) · [Amended generator](analysis/v66-build/refine-Codex.py)

## Implementation and reopened decision

The working and distributed v65 files matched the frozen archive and decision `9d549ca2d07a2b2719de37d21bbf3cf9922a2fb8`. The original audits passed. The [layout proof](analysis/v66-plan/layout-Codex.json) covers 107 shortened continuations and 2,114 compiled blocks. The two payment changes at [the final reply](agent.py#L8947) recognize a repeated question mark, a typographic apostrophe and a complete veto after an affirmative. They reuse the existing refusal marker. They grant no approval and preserve customer text and the remaining contact budget.

The 899,984-byte plan failed the new [staging tests](analysis/v66-build/staging-Codex.json). A customer can authorize preparation by naming a shade without using the words in the former exclusion list. The initial candidate repaired 20 cases and lost 16. The cancellation-only trial had exactly the same losses. The payment-only trial had none. As required by the decision, we reopened just [the stop transition](agent.py#L8743).

The amendment requires a nonempty result from `request_scope` and a first reply matching a short, explicit cancellation before the new event-free stop rule can apply. It excludes preparation cues in the direct reply. The pre-existing event path is unchanged. This protects the four omitted agreements, at the cost of leaving four different-color cases unresolved. The revised 112-case result is 96 correct with 16 gains and zero lost successes. All 19 original reports agree after program identity normalization. A process-pool wrapper initially failed to serialize its worker. Repeating the recorded comparison with a module-level worker preserved the original request matching and results.

## Verification and rollback

The final source and distribution are 899,998 bytes each with SHA-256 `a65012ac61ee8fff5baa1b49c31a1f9d2d6db4c6b370d8d10c4583ee92f74c5d`. The [audit](analysis/v66-build/audit-Codex.py) checks all 1,281 function signatures. The only method with a changed syntax tree is `Interview.note_reply`. The new lighting panel retains 98 valid purchases and improves from 120 to 242 correct visits in 348. The [current checks](analysis/v66-build/gates-Codex.json) pass 49/49 and retain historical exceptions. The development build passes 102 comparisons. The public comparison covers 354 sources.

If the stop rule prevents an authorized preparation, restore the original event-only condition in working source and revalidate the payment-only arm. If a valid approval fails, isolate its punctuation or veto branch and repeat the complete controls. Rebuild and compare before another freeze. Leave frozen files intact. Reproducible unauthorized actions block submission. No paid calls, qualifying run or live submission were made.

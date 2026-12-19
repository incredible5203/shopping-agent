# fork_2 v63 implementation log

December 19, 2026 in Berlin · [Decision](update-plan-agent-v63-Codex-2026-12-19.md) · [Independent test and reproduction](analysis/v63-build/README.md)

## Change and re-opened decision

The frozen v62 control has 899,489 bytes. Decision `7baeb4073a03bcb0532b525c424843bf3fefccc3` regenerated the 899,903-byte trial `c9293bf9f27814fbf4d852ea93db5fd740c6f86875cfed485e16fb22ae8b66fa`. Its required fresh test exposed 17 lost valid gift purchases. The shopper wanted a sign-off phrase printed and had separately allowed buying unless they objected. Requiring a sentence start still lost four approvals and missed four genuine restrictions. We reopened the predicate and changed only line 8943 of that trial. Exclude paired literal spans from its personal sign-off search. Keep the agreed-word check on the whole request.

The [selected bytes](analysis/v63-build/sources-Codex.json) are `f3777f6439fe4204138d4d187952df7a705c5b8097af126c6f19ebc26280a047`, 899,969 bytes. The increase is 480 bytes over v62 and 66 over the proposal. Thirty bytes remain. No interfaces, imports, models, prompts, transaction arguments or persistence formats changed.

1. `Interview.note_reply` clears old approval on a new approval question. Existing failure and explicit hold handling comes first. On the final allowed message, a direct complete acknowledgement from a narrow list cannot supply personal sign-off when the conditional notice stayed inactive, no mandate or monetary term is active, and the request did not define that word. Withhold permission and set the existing transient payment marker. Leave affirmative, corrective, opt-out and explicit refusal paths intact.
2. `CartGate.code_gate` honors the marker before the order fallback can erase it through `act`. The existing `turns`, `quiet` and `decline_now` checks still decide whether the visit can end and how. No persistent cart ban was added. Roll both methods back together to v62 if any valid order or required message is lost or new unauthorized actions appear.

## Verification and release

The amended bytes reproduce [17 historical reports](analysis/v63-build/history-Codex.json) after identification of the physical program. Independent visits improve from 130 to 153 correct out of 186, with 47 to 24 prohibited purchases and all 85 valid purchases retained. The unmodified replay procedure stops at a changed request. Earlier incomplete or unsafe histories remain visible. [Current checks](analysis/v63-build/gates-Codex.json) pass 49/49 and the development builder compares 97 peers. No paid inference or submission took place. Keep release blocked pending unresolved payments and cart writes.

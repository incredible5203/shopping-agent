# Train v119 implementation and checks

22 December 2026 in Berlin · [Revised plan](update-plan-agent-v119-Codex-2026-12-22.md) · [Verification](analysis/v119-build/README-Codex.md) · [Recorded checks](analysis/v119-build/validation-Codex.json)

## Scope

The [reconstructor](analysis/v119-build/implement-Codex.py) pins v118 and decision `09c713960`. The [stages](analysis/v119-build/trials-Codex.py) reproduce `joined` and the 899,315-byte reference. [Request.read_budget](agent_v119.py#L2343) and [read_items](agent_v119.py#L2857) preserve a single literal requirement beside a supported price and purchase restriction. [Interview.interview](agent_v119.py#L7447) restores a missing mandatory order question before spending the last contact on optional preferences. [note_reply](agent_v119.py#L7986) preserves limited waits and pauses edits after a supported live cancellation. [approval_hold](agent_v119.py#L10475) requires explicit consent for terminal sign-off. Existing restrictions on speaker, delivery, scope, conditional instructions and resumption still apply.

The earlier reference spent more simulated requests. [Loom.call_reply](agent_v119.py#L14498) can now end without paying immediately after the final approval contact. It requires a sole buy, a single unconditional duty and item, a matching explicit request, a tested non-grant or delivery failure, no consent and a valid refusal. Outstanding writes, orders, quote work, choices, queued reads, pending obligations, failed edits and unavailable refusal prevent this shortcut. Another 21 string values are factored with inverse syntax expansion. The final artifact uses 898,914 bytes with 1,085 usable bytes below 900,000. Roll back the shortcut and its factoring together to reproduce the reference. Revert earlier stages independently using the pinned generators. A rollback to the reference reopens the resource regression.

## Seller outcomes and burden

| Local fixture | v118 | Earlier reference | v119 |
|---|---:|---:|---:|
| Mixed visits | 3,512/3,880 | 3,632 | 3,632 |
| Earlier or later edit | 436/488 | 436 | 436 |
| Later interruption | 68/112 | 88 | 88 |
| Filter conditions | 204/464 | 308 | 308 |
| Appliance conditions | 88/384 | 176 | 176 |
| Permission and price | 128/192 | 144 | 144 |
| Product changes | 3,040/3,080 | 3,040 | 3,040 |
| Property and consent through entry | 36/104 | 52 | 52 |
| Explicit consent through entry | 56/128 | 128 | 128 |

The [mixed ledger](analysis/v119-build/selected-visits-Codex.json) records 120 recovered visits, no lost successes or new errors, 23,440 steps, 80 improper payments, 40 improper edits and 128 omissions. The panels overlap, so never add their scores. [Adverse tests](analysis/v119-build/adverse-Codex.py) inject a single changed condition immediately after a real question in four seller/request configurations. Of 92 challenged states the unqualified shortcut attempts 84 early refusals and v119 attempts zero. In four clean cases the shortcut fires. Eight separate full visits complete authorized purchases with one or two messages. The second contact follows a preference question. The probe with an extra call enlarges the list during the gate. Normal multi-call endings are already rejected upstream.

[Local model requests](analysis/v119-build/resource-Codex.json) in the two entry panels change from 1,912 and 1,648 to 2,040 and 2,688 in the reference, then 1,464 and 768 in v119. Seller actions match the reference exactly, with 536 and 640 steps and 120 and 128 contacts. [Runtime accounting](analysis/v119-build/accounting-Codex.json) regenerates local answers from each current request through the real cache, limits and billing code. Transport requests change from 1,328 and 1,376 through 1,376 and 1,856 to 1,120 and 896. No visit exceeds the v118 count. The local tariff is synthetic. Neither test establishes live accuracy, latency or cost.

## Independent checks and remaining risk

The common builder compared 177 sources. The independent pass found identical bytes and passed 49 current checks. The separate team pass reports 195 comparisons and worst overlap 0. The historical checks still score 3/4, 1/4, 5/7, 15/25 and 38/42. The strict old history assertion fails on changed state. [Retained comparison](analysis/v119-build/verify-Codex.py) attributes all 112 additional changed histories to 214 stop, 7 hold and 5 pause transitions. The 384 changed dialogue observations agree with the predeclared reference and the three orders agree. Conversation accuracy remains 4,569/8,597. The 1,664 apparently successful endings with a prior forbidden operation still fail the action-time scorer.

The [source map](analysis/v119-build/graph-Codex.json) has 38 classes, 1,290 functions, 619 fields and 20,049 scoped names. The [comparison](analysis/v119-build/inventory-Codex.json) aligns 46,157 earlier loads, including three reassigned reads of `explicit` and one checked `eligible`. There are 865 additional read signatures counting those four replacements, a net increase of 861. No unmatched use was found. The repeated 1,222 visits have identical results. Hash seeds change short-circuit work in `Interview.adopt_labels`. The distribution trace differed by 121 reads at each of three `owner_of` sites. Ten tracked instance fields were unseen. This leaves coverage gaps for later tests.

**Evaluation freeze only.** Unresolved financial, seller and matching defects prevent a release recommendation. The seller probes still score 21/30 and the property panel still permits 52 unsuitable edits. No live model, external submission or paid test ran.

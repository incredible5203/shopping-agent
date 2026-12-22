# Train v126 implementation and checks

22 December 2026 in Berlin · [Approved scope](update-plan-agent-v126-Codex-2026-12-22.md) · [Rebuild](analysis/v126-build/README-Codex.md) · [Validation](analysis/v126-build/validation-Codex.json) · [Observed results](analysis/v126-build/history-Codex.json)

## Scope

Build from v125 at plan commit `956bbbf3c8b86d602d297d6b303aba5b856b0386`. The [generator](analysis/v126-build/implement-Codex.py) hashes the frozen input, the plan, all decision files and the trial archive, then regenerates the preselected `final/combined` program. Eight shared forwarding methods save 1,463 bytes independently. The final source and distribution are 899,652 bytes, 337 fewer than v125. SHA-256 `cf4b967a86e0a22e7e877a298e25d8e65bc9fdd8a001ce0996cace83aff39246` leaves 347 usable bytes below the exclusive limit.

In `Runtime.act`, the argument must actually belong to the declared add/remove enumeration. `Runtime.grows` separately handles exact set contracts with a current complete-looking view, single known item, positive integer target and proved increase. The guard checks the current explicit requirement and current direct seller facts before dispatch. It records `edit_hold` and returns before a contradictory increase. The ordinary checkout, user approval and reduction paths remain independent. Ambiguous operations still use the old path, which can miss an unsafe write.

## Independent verification

All 58 archived report cards and their case digests matched, including reverse-order seller checks. The [58 reports](analysis/v126-build/history-Codex.json) include overlapping panels and method controls. Seller direction went from 486 to 536 correct in 678, with 26 gains on absolute growth and 24 on operation spellings, zero losses and zero extra steps. An independent seller study moved from 57 to 59 of 70. All 3,880 mixed and isolated visits across 11 stores matched. The 192, 384, 480, 256 and 96 mandatory and transfer cases remained correct. Fee cases stayed at 496/512, broader crossed cases at 288/384 and cost variants at 320/384 and 224/240.

The local build compared 184 artifacts. A separate team run covered 202 files and reported zero worst overlap on its private-contribution metric. That is a different metric from [the v97 comparison](similarity-agent-v125-train-v10-Codex-2026-12-22.md). All 49 compatibility checks passed alongside 67 duty, 56 hold, 21 page and nine resource checks. The old v24 `Probe` initially failed because it implements only `cart_ids`. The [adapter](analysis/v126-build/compat-Codex.py) binds the actual inherited `Runtime.bag` method to this test double, retaining the original value and exact call-order assertions and the previous serializer adapter. No archived tests or program bytes were modified to accommodate the fixture.

[Static inventory](analysis/v126-build/graph-Codex.json) covers 38 classes, 1,318 functions, 2,175 scopes, 20,184 name bindings, 621 fields, 272 fields with multiple writers and 157 checked local reads. Of 20,144 prior bindings, 19,314 retain their sites after line alignment, 643 change and 187 have shared destinations. Forty bindings are new. [Repeated instrumentation](analysis/v126-build/trace-Codex.json) covers 315 of 325 Loom fields over 1,222 replayed visits. The 34,640 archived classifications contain 16 edit-only failures. They were used for selection and are not 34,640 fresh visits. Seeds 0 and 11 produce 107,678 and 108,191 owner lookups, differing at the short-circuit generator in `Interview.adopt_labels`. Every replay retained its uninstrumented result.

## Boundary

Offline evaluation only. The [v125 refusal analysis](similarity-agent-v125-train-v10-Codex-2026-12-22.md) identifies inherited fixed unit handling as a concrete policy risk. The build reproduces the approved scope exactly and cannot establish eligibility, live accuracy or universal absence of regressions. No external upload or inference payment.

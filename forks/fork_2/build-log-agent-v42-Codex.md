# Fork 2 v42 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v42-Codex-2026-12-18.md) · [Verification](analysis/v42-build/README.md) · [Development gate](analysis/v42-build/development-Codex.json) · [Audit](analysis/v42-build/audit-Codex.json)

**U43 is for evaluation only.** The installed source and distribution match the `svp` candidate from `fe8b9211b5bab08fdfc89ea4ac4d9f6124bfcff8`. SHA-256 is `cb501173494ff4cd5293c4498b5718c61126d2fc5c97c58e353ad04683c5843d`. The 897,766 bytes save 1,152 from [v41](agent_v41.py) and leave 2,233 usable bytes below the strict 900,000-byte limit.

## What changed

| Stage | Bytes after stage | Behavior and limits |
| --- | ---: | --- |
| [Layout](analysis/v42-plan/sources-Codex.json) | 896,518 | Remove two spaces at each of 1,200 assignment operators on 1,166 lines. Reversal recovers v41 exactly. Tokens, syntax and all 2,095 executable blocks agree at this stage. |
| [Speaker](agent.py#L8647) | 896,841 | Before interpreting payment or approval, check the unwrapped `sender`, `role` and `speaker` on order questions or when a mandate, grant, price term or approval duty applies. Treat a merchant, store, seller or vendor reply as unusable. Clear its attributed words, retain the consumed contact and allow the ordinary bounded retry. |
| [Product preference](agent.py#L8768) | 897,614 | On a direct answer to a supported attribute question without an order event or checkout request, keep an existing hold, stop or price term. Move only an adjacent term marker. Exclude commands, conditions and payment or waiver language. |
| [Personal payment](agent.py#L8743) | 897,766 | Recognize the buyer's direct plan to pay personally on a scoped, single-item preference turn even if the question is optional. The added branch requires no order event. Preserve any stronger stop and respect an explicit ban on cart edits. |

The [installation audit](analysis/v42-build/audit-Codex.py) reconstructs these prefixes from frozen v41. All 1,278 named signatures and the syntax tree outside the body of `Interview.note_reply` agree. The change leaves tool dispatch, receipt handling, search, product matching, model selection and budget limits in place. The broader approval and choice experiments remain excluded.

## Installed distribution

The [development gate](analysis/v42-build/development-Codex.json) passed 50 comparisons. The highest unpublished structural and prompt Jaccard similarities were 0.320101 and 0.774782 against a ceiling of 0.98. Only the artifact path differs from the planning report. The [input inventory](analysis/v42-build/corpus-Codex.json) accounts for all 50 original comparisons, including the earlier fork_5 distribution preserved in its frozen v6.

The [runner](analysis/v42-build/regression-Codex.sh) compares all 25 non-builder reports byte for byte with their planning records. These panels overlap. Each row has its own denominator and success criterion.

| Offline test | v41 → v42 | What the result means |
| --- | --- | --- |
| [Combined restrictions](analysis/v42-plan/challenge-Codex.json) | 268 → 512 of 544 clean | All 252 valid orders survived. The separate fixes corrected 208 paths and their interaction corrected another 36. Of 32 remaining failures, 28 involved payment, 20 involved a write and 16 involved both. |
| [Older stores](analysis/v42-plan/historic-Codex.json) | 523 → 541 of 586 clean | All 195 correct orders survived. Unauthorized payments fell from 38 to 10 and prohibited edits from 15 to 5. All five edits overlap the ten payments. The separate 160-case sample retains 16 payments and eight edits. |
| [Choice ownership](analysis/v42-plan/owners-Codex.json) and [time limits](analysis/v42-plan/older-Codex.json) | 476 → 496 of 496 and 361 → 408 of 480 | The additional 756 cases stayed at 741 clean. The adjacent 552 cases stayed clean. The mixed 1,710 cases retain 23 prohibited payments, including one prohibited edit. |
| [Renewal at the last contact](analysis/v42-build/renewal-Codex.json) | 48 → 112 of 112 respecting current approval | After a cart change and restoration, 64 seller replies no longer cause purchases. All 32 buyer orders and 16 delivery failures retained their outcomes. The ordinary simulator score stays 32/112. The 64 extra mock model requests produced no extra contacts. |
| [Automatic retry](analysis/v42-plan/retry-Codex.json) | 24 → 60 of 60 respecting current approval | Authorized purchases rose from 18 to 28. Contacts increased from 66 to 108 on the full panel. All 30 paths with more contacts had previously paid without authorization. The three-contact ceiling held. |
| [Broad matrix](analysis/v42-plan/matrix-Codex.json) and [prior traces](analysis/v42-plan/preserve-Codex.json) | 3,519 → 3,521 of 4,156 and 1,318 protected traces preserved | All existing successful cases survived. Eight internal reply states changed without changing calls, costs, receipts or faults. The [144 quantity cases](analysis/v42-plan/transfer-Codex.json) retained their previous results. |
| [v29 replay](analysis/v42-plan/grid-Codex.json) and [v24–27 replay](analysis/v42-plan/past-Codex.json) | 74/74 and 288/296 complete | All 252 earlier wins survived on the 362 completed histories. Six v24 histories and two v25 histories remain unresolved. No live inference was used. |

The [independent checks](analysis/v42-build/gates-Codex.json) cover 49 current checks, 67 duty cases, 56 holds and 672 recovery paths. The recovery control has 156 orders and no invalid or unfinished run. Older checks keep their separate outcomes, including 38/42 on v21. The [planning evidence map](analysis/v42-plan/README.md) gives the other controls, failed alternatives and separate resource measurements.

## Release decision

**Keep submission blocked.** Untested speaker formats and conflicting roles, compound cancellation, failed delivery, hidden product choice and price-based substitution remain risks. In [one mandatory choice case](analysis/v42-plan/trace-Codex.json) the agent stopped charging on a seller's color answer but also missed the expected cart preparation. Count that case as a failure. Extra retries can consume a contact needed by another duty. The test results establish no live success rate. There was no paid evaluation, registration or submission.
